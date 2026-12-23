"""
Partner Rewards learner flow: list, claim at the milestone, own codes only, limits,
expiry, audit, staff claims list, and the flag. Flag PARTNER_REWARDS_ENABLED (default OFF).
"""
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.core.cache import cache
from django.db import IntegrityError, transaction
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from api.courses.models import Course, CourseCategory, CourseEnrollment

from .partner_rewards_models import PartnerReward, PartnerRewardAudit, PartnerVoucherCode

User = get_user_model()
LIST = "/api/v1/payments/partner-rewards/"
ADMIN = "/api/v1/payments/admin/partner-rewards/claims/"


def claim_url(pk):
    return f"/api/v1/payments/partner-rewards/{pk}/claim/"


@override_settings(PARTNER_REWARDS_ENABLED=True)
class PartnerRewardFlowTest(TestCase):
    def setUp(self):
        cache.clear()
        self.user = User.objects.create_user(email="l1@test.com", password="pw12345!")
        self.other = User.objects.create_user(email="l2@test.com", password="pw12345!")
        inst = User.objects.create_user(email="inst@test.com", password="pw12345!")
        cat = CourseCategory.objects.create(name="Cat", slug="cat")
        self.course = Course.objects.create(
            title="C", slug="c", description="d", category=cat, instructor=inst, status="published",
            duration_hours=1, pricing_type="free", price=Decimal("0"), currency="EGP",
        )
        self.api = APIClient()
        self.api.force_authenticate(user=self.user)
        PartnerVoucherCode.objects.create(partner="cilantro", code="CIL-1")
        PartnerVoucherCode.objects.create(partner="cilantro", code="CIL-2")

    def _reward(self, user=None, **kw):
        data = dict(user=user or self.user, partner="cilantro", qualifier_type="course_completed", qualifier_id=self.course.pk)
        data.update(kw)
        return PartnerReward.objects.create(**data)

    def _complete(self, user=None):
        CourseEnrollment.objects.create(user=user or self.user, course=self.course, status="completed")

    def test_claim_ok_at_milestone(self):
        self._complete()
        r = self._reward()
        resp = self.api.post(claim_url(r.pk))
        self.assertEqual(resp.status_code, 200, resp.content)
        self.assertEqual(resp.json()["voucher_code"], "CIL-1")
        r.refresh_from_db()
        self.assertEqual((r.status, r.voucher_code), ("claimed", "CIL-1"))
        self.assertIsNotNone(r.claimed_at)

    def test_refused_before_milestone(self):
        r = self._reward()
        CourseEnrollment.objects.create(user=self.user, course=self.course, status="active")
        resp = self.api.post(claim_url(r.pk))
        self.assertEqual((resp.status_code, resp.json()["code"]), (403, "milestone_not_met"))
        r.refresh_from_db()
        self.assertEqual((r.status, r.voucher_code), ("pending", ""))
        self.assertFalse(PartnerVoucherCode.objects.filter(reward__isnull=False).exists())

    def test_unknown_qualifier_never_claims(self):
        r = self._reward(qualifier_type="anything", qualifier_id=None)
        self.assertEqual(self.api.post(claim_url(r.pk)).status_code, 403)

    def test_refused_when_expired_and_marked(self):
        self._complete()
        r = self._reward(expires_at=timezone.now() - timedelta(minutes=1))
        resp = self.api.post(claim_url(r.pk))
        self.assertEqual((resp.status_code, resp.json()["code"]), (410, "expired"))
        r.refresh_from_db()
        self.assertEqual(r.status, "expired")
        self.assertTrue(PartnerRewardAudit.objects.filter(reward=r, action="expired").exists())

    def test_expired_pending_shows_expired_in_list(self):
        self._reward(expires_at=timezone.now() - timedelta(minutes=1))
        self.assertEqual(self.api.get(LIST).json()["results"][0]["status"], "expired")

    def test_double_claim_refused_and_one_code_used(self):
        self._complete()
        r = self._reward()
        self.assertEqual(self.api.post(claim_url(r.pk)).status_code, 200)
        resp = self.api.post(claim_url(r.pk))
        self.assertEqual((resp.status_code, resp.json()["code"]), (409, "already_claimed"))
        self.assertEqual(PartnerVoucherCode.objects.filter(reward__isnull=False).count(), 1)

    def test_per_user_limit(self):
        self._complete()
        a, b = self._reward(), self._reward()
        self.assertEqual(self.api.post(claim_url(a.pk)).status_code, 200)
        resp = self.api.post(claim_url(b.pk))
        self.assertEqual((resp.status_code, resp.json()["code"]), (409, "limit_reached"))
        with override_settings(PARTNER_REWARD_MAX_CLAIMS_PER_USER=2):
            self.assertEqual(self.api.post(claim_url(b.pk)).status_code, 200)

    def test_pool_empty(self):
        PartnerVoucherCode.objects.all().delete()
        self._complete()
        r = self._reward()
        resp = self.api.post(claim_url(r.pk))
        self.assertEqual((resp.status_code, resp.json()["code"]), (409, "no_codes_left"))
        r.refresh_from_db()
        self.assertEqual(r.status, "pending")

    def test_one_code_never_reaches_two_rewards(self):
        PartnerVoucherCode.objects.exclude(code="CIL-1").delete()
        self._complete()
        self._complete(self.other)
        mine, theirs = self._reward(), self._reward(self.other)
        self.assertEqual(self.api.post(claim_url(mine.pk)).status_code, 200)
        other_api = APIClient()
        other_api.force_authenticate(user=self.other)
        self.assertEqual(other_api.post(claim_url(theirs.pk)).json()["code"], "no_codes_left")
        # The database itself refuses a second link (race safety net).
        code = PartnerVoucherCode.objects.get(code="CIL-1")
        with self.assertRaises(IntegrityError), transaction.atomic():
            PartnerVoucherCode.objects.create(partner="cilantro", code="CIL-X", reward=code.reward)
        with self.assertRaises(IntegrityError), transaction.atomic():
            PartnerVoucherCode.objects.create(partner="cilantro", code="CIL-1")

    def test_lost_race_takes_next_code(self):
        """The conditional update loses when another request took the first code in between."""
        self._complete()
        mine = self._reward()
        first = PartnerVoucherCode.objects.get(code="CIL-1")
        real_first = type(PartnerVoucherCode.objects.all()).first
        calls = {"n": 0}

        def stale_first(qs):
            if qs.model is PartnerVoucherCode:
                calls["n"] += 1
            if qs.model is PartnerVoucherCode and calls["n"] == 1:
                PartnerVoucherCode.objects.filter(pk=first.pk).update(reward=self._reward(self.other))  # a rival took it
                return first  # but we saw it free
            return real_first(qs)

        from unittest import mock

        with mock.patch.object(type(PartnerVoucherCode.objects.all()), "first", stale_first):
            resp = self.api.post(claim_url(mine.pk))
        self.assertEqual(resp.status_code, 200, resp.content)
        self.assertEqual(resp.json()["voucher_code"], "CIL-2")

    def test_other_users_code_hidden(self):
        self._complete(self.other)
        theirs = self._reward(self.other)
        other_api = APIClient()
        other_api.force_authenticate(user=self.other)
        other_api.post(claim_url(theirs.pk))
        mine = self._reward(qualifier_id=None)
        rows = self.api.get(LIST).json()["results"]
        self.assertEqual([r["id"] for r in rows], [mine.pk])
        self.assertNotIn("CIL-1", self.api.get(LIST).content.decode())
        resp = self.api.post(claim_url(theirs.pk))
        self.assertEqual(resp.status_code, 404)

    def test_code_shown_only_when_claimed(self):
        r = self._reward()
        self.assertEqual(self.api.get(LIST).json()["results"][0]["voucher_code"], "")
        self._complete()
        self.api.post(claim_url(r.pk))
        self.assertEqual(self.api.get(LIST).json()["results"][0]["voucher_code"], "CIL-1")

    def test_audit_row_per_claim(self):
        self._complete()
        r = self._reward()
        self.api.post(claim_url(r.pk))
        rows = PartnerRewardAudit.objects.filter(reward=r, action="claimed")
        self.assertEqual(rows.count(), 1)
        self.assertEqual(rows.first().actor_id, self.user.pk)

    @override_settings(PARTNER_REWARD_CLAIM_THROTTLE_RATE="2/min")
    def test_claim_is_throttled(self):
        r = self._reward()  # milestone not met: each try still counts
        codes = [self.api.post(claim_url(r.pk)).status_code for _ in range(3)]
        self.assertEqual(codes, [403, 403, 429])

    def test_anonymous_gets_401_or_403(self):
        self.assertIn(APIClient().get(LIST).status_code, (401, 403))
        self.assertIn(APIClient().post(claim_url(1)).status_code, (401, 403))


class PartnerRewardFlagOffTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(email="l1@test.com", password="pw12345!")
        self.staff = User.objects.create_superuser(email="root@test.com", password="pw12345!")

    @override_settings(PARTNER_REWARDS_ENABLED=False)
    def test_every_route_is_404_when_off(self):
        api = APIClient()
        api.force_authenticate(user=self.user)
        self.assertEqual(api.get(LIST).status_code, 404)
        self.assertEqual(api.post(claim_url(1)).status_code, 404)
        api.force_authenticate(user=self.staff)
        self.assertEqual(api.get(ADMIN).status_code, 404)

    def test_flag_defaults_off(self):
        from django.conf import settings

        self.assertFalse(settings.PARTNER_REWARDS_ENABLED)


@override_settings(PARTNER_REWARDS_ENABLED=True)
class PartnerRewardAdminListTest(TestCase):
    def setUp(self):
        self.a = User.objects.create_user(email="alice@test.com", password="pw12345!")
        self.b = User.objects.create_user(email="bob@test.com", password="pw12345!")
        now = timezone.now()
        self.ra = PartnerReward.objects.create(user=self.a, partner="cilantro", status="claimed", voucher_code="A1", claimed_at=now)
        self.rb = PartnerReward.objects.create(
            user=self.b, partner="cilantro", status="claimed", voucher_code="B1", claimed_at=now - timedelta(days=10))
        PartnerReward.objects.create(user=self.b, partner="cilantro")  # pending: not a claim

    def _as(self, user):
        api = APIClient()
        api.force_authenticate(user=user)
        return api

    def test_permission(self):
        plain = User.objects.create_user(email="s@test.com", password="pw12345!", is_staff=True)
        learner = User.objects.create_user(email="n@test.com", password="pw12345!")
        self.assertEqual(self._as(learner).get(ADMIN).status_code, 403)
        self.assertEqual(self._as(plain).get(ADMIN).status_code, 403)
        self.assertEqual(APIClient().get(ADMIN).status_code in (401, 403), True)
        plain.user_permissions.add(Permission.objects.get(codename="payment_view", content_type__app_label="payments"))
        plain = User.objects.get(pk=plain.pk)
        self.assertEqual(self._as(plain).get(ADMIN).status_code, 200)

    def test_filters(self):
        root = User.objects.create_superuser(email="root@test.com", password="pw12345!")
        api = self._as(root)
        ids = lambda q: sorted(r["id"] for r in api.get(ADMIN, q).json()["results"])  # noqa: E731
        self.assertEqual(ids({}), sorted([self.ra.pk, self.rb.pk]))
        self.assertEqual(ids({"reward": self.ra.pk}), [self.ra.pk])
        self.assertEqual(ids({"user": self.b.pk}), [self.rb.pk])
        self.assertEqual(ids({"user": "alice"}), [self.ra.pk])
        day = (timezone.now() - timedelta(days=5)).date().isoformat()
        self.assertEqual(ids({"date_from": day}), [self.ra.pk])
        self.assertEqual(ids({"date_to": day}), [self.rb.pk])
        self.assertEqual(api.get(ADMIN, {"date_from": "nope"}).status_code, 400)
        self.assertEqual(api.get(ADMIN, {"reward": "x"}).status_code, 400)
