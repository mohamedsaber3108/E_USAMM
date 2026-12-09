"""P13B-S2-T04 and T06: practice v2 attempt and certificate issue call the one entitlement check.

Flag entitlements.enforce off = today's behaviour. On = 402 contract. Free defaults stay open.
"""

from decimal import Decimal
from io import StringIO

from django.core.management import call_command

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from api.admin_ai.models import FeatureFlag
from api.billing.errors import EntitlementDenied
from api.billing.models import EntitlementOverride, FeatureDefinition, PendingCertificate
from api.billing.seed_registry import seed_registry
from api.courses.models import Card, Certificate, Course, CourseCategory, CourseEnrollment
from api.practice.models import ItemInstance
from api.practice.tests_helpers import create_published
from api.practice.tests_views_v2 import BASE, TEMPLATES, right_answer
from services.certificate_service import CertificateService

User = get_user_model()


def flag(on):
    FeatureFlag.objects.update_or_create(key="entitlements.enforce", defaults={"enabled": on})


def override(user, key, value):
    EntitlementOverride.objects.create(user=user, feature=FeatureDefinition.objects.get(key=key), value=value)


@override_settings(PRACTICE_V2_ENABLED=True)
class PracticeV2WireTests(TestCase):
    def setUp(self):
        cache.clear()
        seed_registry()
        self.user = User.objects.create_user(email="wb1@example.com", password="pw-not-real-123")
        for family in ("mcq_param", "numeric_calc"):
            create_published(code="t-" + family.replace("_", "-"), family=family, **TEMPLATES[family])
        self.c = APIClient()
        self.c.force_authenticate(self.user)

    def start(self, family):
        r = self.c.post(BASE + "next/", {"template": "t-" + family.replace("_", "-")}, format="json")
        self.assertIn(r.status_code, (200, 201), r.content)
        return r.json()["id"]

    def attempt(self, iid, key):
        inst = ItemInstance.objects.get(pk=iid)
        return self.c.post(
            BASE + "instances/%s/attempt/" % iid, {"submission": right_answer(inst)}, format="json",
            HTTP_IDEMPOTENCY_KEY=key,
        )

    def test_flag_off_limit_is_ignored(self):
        override(self.user, "practice.items_per_day", 1)
        flag(False)
        self.assertEqual(self.attempt(self.start("mcq_param"), "k-off-1").status_code, 201)
        self.assertEqual(self.attempt(self.start("numeric_calc"), "k-off-2").status_code, 201)

    def test_flag_on_second_item_is_402_and_same_item_still_works(self):
        override(self.user, "practice.items_per_day", 1)
        flag(True)
        first = self.start("mcq_param")
        second = self.start("numeric_calc")
        self.assertEqual(self.attempt(first, "k-on-1").status_code, 201)
        r = self.attempt(second, "k-on-2")
        self.assertEqual(r.status_code, 402)
        self.assertEqual(r.json()["code"], "entitlement_exceeded")
        self.assertEqual(self.attempt(first, "k-on-3").status_code, 201)  # same item, not counted again

    def test_flag_on_default_registry_stays_open(self):
        flag(True)
        self.assertEqual(self.attempt(self.start("mcq_param"), "k-def-1").status_code, 201)
        self.assertEqual(self.attempt(self.start("numeric_calc"), "k-def-2").status_code, 201)


class CertificateWireTests(TestCase):
    def setUp(self):
        seed_registry()
        self.user = User.objects.create_user(email="wb2@example.com", password="pw-not-real-123")
        cat = CourseCategory.objects.create(name="Cat", slug="cat")
        self.course = Course.objects.create(
            title="C", slug="c", description="d", category=cat, instructor=self.user,
            status="published", duration_hours=1, pricing_type="free", price=Decimal("0"), currency="EGP",
        )

    def issue(self):
        return CertificateService().generate_certificate(self.user, self.course)

    def test_flag_off_issues_without_grant(self):
        override(self.user, "cert.completion", False)
        flag(False)
        self.assertIsNotNone(self.issue())
        self.assertEqual(Certificate.objects.count(), 1)

    def test_flag_on_without_grant_is_402_and_nothing_created(self):
        override(self.user, "cert.completion", False)
        flag(True)
        with self.assertRaises(EntitlementDenied) as ctx:
            self.issue()
        self.assertEqual(ctx.exception.body["code"], "feature_locked")
        self.assertEqual(Certificate.objects.count(), 0)

    def test_flag_on_default_grant_issues(self):
        flag(True)
        self.assertIsNotNone(self.issue())
        self.assertEqual(Certificate.objects.count(), 1)

    def test_denial_is_recorded_once_per_learner_and_course(self):
        override(self.user, "cert.completion", False)
        flag(True)
        for _ in range(2):
            with self.assertRaises(EntitlementDenied):
                self.issue()
        rows = PendingCertificate.objects.filter(user=self.user, course=self.course)
        self.assertEqual(rows.count(), 1)
        self.assertEqual(rows[0].reason, "feature_locked")
        self.assertIsNone(rows[0].resolved_at)

    def test_flag_off_records_nothing(self):
        flag(False)
        self.issue()
        self.assertEqual(PendingCertificate.objects.count(), 0)

    def test_later_grant_issues_the_certificate_and_resolves_the_row(self):
        override(self.user, "cert.completion", False)
        flag(True)
        with self.assertRaises(EntitlementDenied):
            self.issue()
        with self.captureOnCommitCallbacks(execute=True):
            override(self.user, "cert.completion", True)  # newest override wins
        self.assertEqual(Certificate.objects.filter(user=self.user, course=self.course).count(), 1)
        row = PendingCertificate.objects.get(user=self.user, course=self.course)
        self.assertIsNotNone(row.resolved_at)
        self.assertEqual(row.certificate.user_id, self.user.pk)

    def test_unrelated_grant_keeps_it_pending(self):
        override(self.user, "cert.completion", False)
        flag(True)
        with self.assertRaises(EntitlementDenied):
            self.issue()
        with self.captureOnCommitCallbacks(execute=True):
            override(self.user, "practice.items_per_day", 5)
        self.assertEqual(Certificate.objects.count(), 0)
        self.assertIsNone(PendingCertificate.objects.get().resolved_at)

    def test_command_issues_pending_when_no_grant_hook_fired(self):
        override(self.user, "cert.completion", False)
        flag(True)
        with self.assertRaises(EntitlementDenied):
            self.issue()
        flag(False)  # entitlement now open without any per-user save
        call_command("issue_pending_certificates", stdout=StringIO())
        self.assertEqual(Certificate.objects.count(), 1)
        self.assertIsNotNone(PendingCertificate.objects.get().resolved_at)

    def test_fix_certificates_goes_through_the_check_and_records(self):
        override(self.user, "cert.completion", False)
        flag(True)
        CourseEnrollment.objects.create(user=self.user, course=self.course, status="completed")
        call_command("fix_certificates", fix=True, stdout=StringIO())
        self.assertEqual(Certificate.objects.count(), 0)
        self.assertEqual(PendingCertificate.objects.filter(user=self.user, course=self.course).count(), 1)

    def test_completion_response_says_waiting_for_plan_in_en_and_ar(self):
        Card.objects.create(
            course=self.course, card_id="k1", card_type="knowledge", title="K", content="c", order=1,
            details={"explanation": "e"},
        )
        card = Card.objects.get(card_id="k1")
        CourseEnrollment.objects.create(user=self.user, course=self.course)
        override(self.user, "cert.completion", False)
        flag(True)
        c = APIClient()
        c.force_authenticate(self.user)
        c.post(f"/api/v1/cards/{card.id}/reveal/")
        r = c.post(f"/api/v1/cards/{card.id}/complete/", {"user_answer": "done"}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        cert = r.json()["certificate"]
        self.assertTrue(r.json()["course_completed"])
        self.assertFalse(cert["generated"])
        self.assertTrue(cert["pending_plan"])
        self.assertIn("waiting for your plan", cert["message_en"])
        self.assertIn("شهادتك", cert["message_ar"])

    def test_flag_on_existing_certificate_is_not_blocked(self):
        flag(False)
        self.issue()
        override(self.user, "cert.completion", False)
        flag(True)
        self.assertIsNotNone(self.issue())
        self.assertEqual(Certificate.objects.count(), 1)
