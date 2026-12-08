"""P13B-S2-T04 and T06: practice v2 attempt and certificate issue call the one entitlement check.

Flag entitlements.enforce off = today's behaviour. On = 402 contract. Free defaults stay open.
"""

from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from api.admin_ai.models import FeatureFlag
from api.billing.errors import EntitlementDenied
from api.billing.models import EntitlementOverride, FeatureDefinition
from api.billing.seed_registry import seed_registry
from api.courses.models import Certificate, Course, CourseCategory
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

    def test_flag_on_existing_certificate_is_not_blocked(self):
        flag(False)
        self.issue()
        override(self.user, "cert.completion", False)
        flag(True)
        self.assertIsNotNone(self.issue())
        self.assertEqual(Certificate.objects.count(), 1)
