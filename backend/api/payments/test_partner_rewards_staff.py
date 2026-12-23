"""
Partner Rewards staff page API: offer a reward, cancel it, load voucher codes, pool counts.
Flag PARTNER_REWARDS_ENABLED (default OFF). Writes need pricing_edit, reads need payment_view.
"""
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from api.courses.models import Course, CourseCategory, CourseEnrollment

from .partner_rewards_models import PartnerReward, PartnerRewardAudit, PartnerVoucherCode

User = get_user_model()
OFFERS = "/api/v1/payments/admin/partner-rewards/offers/"
CODES = "/api/v1/payments/admin/partner-rewards/codes/"


def cancel_url(pk):
    return f"/api/v1/payments/admin/partner-rewards/offers/{pk}/cancel/"


def _perm(user, codename):
    user.user_permissions.add(Permission.objects.get(codename=codename, content_type__app_label="payments"))
    return User.objects.get(pk=user.pk)


@override_settings(PARTNER_REWARDS_ENABLED=True)
class PartnerRewardStaffTest(TestCase):
    def setUp(self):
        cache.clear()
        self.learner = User.objects.create_user(email="learner@test.com", password="pw12345!")
        inst = User.objects.create_user(email="inst@test.com", password="pw12345!")
        cat = CourseCategory.objects.create(name="Cat", slug="cat")
        self.course = Course.objects.create(
            title="C", slug="c", description="d", category=cat, instructor=inst, status="published",
            duration_hours=1, pricing_type="free", price=Decimal("0"), currency="EGP",
        )
        self.root = User.objects.create_superuser(email="root@test.com", password="pw12345!")
        self.api = APIClient()
        self.api.force_authenticate(user=self.root)

    def _offer(self, **kw):
        body = {"user": "learner@test.com", "partner": "cilantro", "qualifier_type": "course_completed", "qualifier_id": self.course.pk}
        body.update(kw)
        return self.api.post(OFFERS, body, format="json")

    def test_offer_creates_reward_and_audit(self):
        resp = self._offer()
        self.assertEqual(resp.status_code, 201, resp.content)
        r = PartnerReward.objects.get(pk=resp.json()["id"])
        self.assertEqual((r.user_id, r.status, r.qualifier_id), (self.learner.pk, "pending", self.course.pk))
        a = PartnerRewardAudit.objects.get(reward=r)
        self.assertEqual((a.action, a.actor_id), ("created", self.root.pk))

    def test_offer_by_user_id_and_expiry(self):
        when = (timezone.now() + timedelta(days=3)).isoformat()
        resp = self._offer(user=self.learner.pk, expires_at=when)
        self.assertEqual(resp.status_code, 201, resp.content)
        self.assertIsNotNone(PartnerReward.objects.get(pk=resp.json()["id"]).expires_at)

    def test_offer_refuses_bad_input(self):
        past = (timezone.now() - timedelta(days=1)).isoformat()
        cases = [
            ({"partner": "nope"}, "bad_partner"),
            ({"qualifier_type": "first_purchase"}, "bad_qualifier_type"),
            ({"qualifier_id": "x"}, "bad_qualifier_id"),
            ({"qualifier_id": True}, "bad_qualifier_id"),
            ({"qualifier_id": 999999}, "course_not_found"),
            ({"user": "ghost@test.com"}, "user_not_found"),
            ({"user": ""}, "user_not_found"),
            ({"expires_at": "soon"}, "bad_expires_at"),
            ({"expires_at": past}, "bad_expires_at"),
        ]
        for extra, code in cases:
            resp = self._offer(**extra)
            self.assertEqual((resp.status_code, resp.json()["code"]), (400, code), extra)
        self.assertEqual(PartnerReward.objects.count(), 0)

    def test_duplicate_offer_refused_until_cancelled(self):
        first = self._offer().json()["id"]
        self.assertEqual(self._offer().status_code, 409)
        self.assertEqual(self.api.post(cancel_url(first)).status_code, 200)
        self.assertEqual(self._offer().status_code, 201)

    def test_cancel_only_pending(self):
        r = PartnerReward.objects.create(user=self.learner, partner="cilantro", qualifier_type="certificate", qualifier_id=self.course.pk)
        resp = self.api.post(cancel_url(r.pk))
        self.assertEqual((resp.status_code, resp.json()["status"]), (200, "cancelled"))
        self.assertTrue(PartnerRewardAudit.objects.filter(reward=r, action="cancelled", actor=self.root).exists())
        self.assertEqual(self.api.post(cancel_url(r.pk)).status_code, 409)
        done = PartnerReward.objects.create(user=self.learner, partner="cilantro", status="claimed", voucher_code="X")
        self.assertEqual(self.api.post(cancel_url(done.pk)).status_code, 409)
        done.refresh_from_db()
        self.assertEqual(done.status, "claimed")
        self.assertEqual(self.api.post(cancel_url(99999)).status_code, 404)

    def test_cancelled_reward_cannot_be_claimed(self):
        PartnerVoucherCode.objects.create(partner="cilantro", code="CIL-1")
        CourseEnrollment.objects.create(user=self.learner, course=self.course, status="completed")
        rid = self._offer().json()["id"]
        self.api.post(cancel_url(rid))
        me = APIClient()
        me.force_authenticate(user=self.learner)
        resp = me.post(f"/api/v1/payments/partner-rewards/{rid}/claim/")
        self.assertEqual((resp.status_code, resp.json()["code"]), (409, "not_available"))

    def test_list_offers_with_filters_and_no_code(self):
        PartnerReward.objects.create(user=self.learner, partner="cilantro", status="claimed", voucher_code="SECRET-1")
        PartnerReward.objects.create(user=self.learner, partner="cilantro")
        rows = self.api.get(OFFERS).json()["results"]
        self.assertEqual(len(rows), 2)
        self.assertNotIn("SECRET-1", str(rows))
        self.assertEqual(len(self.api.get(OFFERS, {"status": "claimed"}).json()["results"]), 1)
        self.assertEqual(len(self.api.get(OFFERS, {"user": "learner"}).json()["results"]), 2)
        self.assertEqual(len(self.api.get(OFFERS, {"user": "nobody"}).json()["results"]), 0)

    def test_load_codes_skips_repeats_and_counts(self):
        resp = self.api.post(CODES, {"partner": "cilantro", "codes": [" A1 ", "A2", "A1"]}, format="json")
        self.assertEqual((resp.status_code, resp.json()), (201, {"added": 2, "skipped": 1}))
        resp = self.api.post(CODES, {"partner": "cilantro", "codes": ["A2", "A3"]}, format="json")
        self.assertEqual(resp.json(), {"added": 1, "skipped": 1})
        self.assertEqual(PartnerVoucherCode.objects.filter(partner="cilantro").count(), 3)
        stats = self.api.get(CODES).json()["results"]
        self.assertEqual(stats, [{"partner": "cilantro", "free": 3, "used": 0}])
        self.assertNotIn("A1", str(stats))

    def test_load_codes_refuses_bad_input(self):
        bad = [
            {"partner": "nope", "codes": ["A"]},
            {"partner": "cilantro", "codes": []},
            {"partner": "cilantro", "codes": "A"},
            {"partner": "cilantro", "codes": ["A", ""]},
            {"partner": "cilantro", "codes": [5]},
            {"partner": "cilantro", "codes": ["x" * 101]},
            {"partner": "cilantro", "codes": [f"c{i}" for i in range(1001)]},
        ]
        for body in bad:
            self.assertEqual(self.api.post(CODES, body, format="json").status_code, 400, body)
        self.assertEqual(PartnerVoucherCode.objects.count(), 0)

    def test_loaded_code_is_handed_out_on_claim(self):
        self.api.post(CODES, {"partner": "cilantro", "codes": ["CIL-9"]}, format="json")
        CourseEnrollment.objects.create(user=self.learner, course=self.course, status="completed")
        rid = self._offer().json()["id"]
        me = APIClient()
        me.force_authenticate(user=self.learner)
        resp = me.post(f"/api/v1/payments/partner-rewards/{rid}/claim/")
        self.assertEqual((resp.status_code, resp.json()["voucher_code"]), (200, "CIL-9"))
        self.assertEqual(self.api.get(CODES).json()["results"][0]["used"], 1)

    def test_permissions(self):
        learner = APIClient()
        learner.force_authenticate(user=self.learner)
        staff = User.objects.create_user(email="staff@test.com", password="pw12345!", is_staff=True)
        plain = APIClient()
        plain.force_authenticate(user=staff)
        for api in (learner, plain, APIClient()):
            self.assertIn(api.get(OFFERS).status_code, (401, 403))
            self.assertIn(api.post(CODES, {}, format="json").status_code, (401, 403))
        viewer = _perm(staff, "payment_view")
        api = APIClient()
        api.force_authenticate(user=viewer)
        self.assertEqual(api.get(OFFERS).status_code, 200)
        self.assertEqual(api.get(CODES).status_code, 200)
        self.assertEqual(api.post(OFFERS, {}, format="json").status_code, 403)
        self.assertEqual(api.post(CODES, {"partner": "cilantro", "codes": ["Z"]}, format="json").status_code, 403)
        self.assertEqual(api.post(cancel_url(1)).status_code, 403)
        editor = _perm(staff, "pricing_edit")
        api.force_authenticate(user=editor)
        self.assertEqual(api.post(CODES, {"partner": "cilantro", "codes": ["Z"]}, format="json").status_code, 201)

    def test_flag_off_answers_404(self):
        with self.settings(PARTNER_REWARDS_ENABLED=False):
            self.assertEqual(self.api.get(OFFERS).status_code, 404)
            self.assertEqual(self._offer().status_code, 404)
            self.assertEqual(self.api.get(CODES).status_code, 404)
            self.assertEqual(self.api.post(CODES, {"partner": "cilantro", "codes": ["Z"]}, format="json").status_code, 404)
            self.assertEqual(self.api.post(cancel_url(1)).status_code, 404)
        self.assertEqual(PartnerReward.objects.count(), 0)
