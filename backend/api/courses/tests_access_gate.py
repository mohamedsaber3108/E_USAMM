"""P13B T5-T7, S2-T07/T08: enrol and course reads call can_access_course behind entitlements.course_access."""

from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase
from rest_framework.test import APIClient

from api.admin_ai.models import FeatureFlag
from api.billing.models import EntitlementOverride, FeatureDefinition, UsageCounter, UsageEvent
from api.billing.seed_registry import seed_registry
from api.courses.models import Card, Course, CourseCategory, CourseEnrollment

User = get_user_model()
PW = "Str0ng-Test-Pass!42"
KEY = "courses.paid_access"


def flag(on):
    FeatureFlag.objects.update_or_create(key="entitlements.course_access", defaults={"enabled": on})


class GateBase(TestCase):
    def setUp(self):
        cache.clear()
        seed_registry()
        self.cat = CourseCategory.objects.create(name="Cat", slug="cat")
        self.teacher = User.objects.create_user(email="teach@t.com", password=PW)
        self.learner = User.objects.create_user(email="l@t.com", password=PW)
        self.staff = User.objects.create_user(email="s@t.com", password=PW, is_staff=True)
        self.n = 0
        self.client = APIClient()
        self.client.force_authenticate(self.learner)

    def course(self, pricing_type, price, instructor=None):
        self.n += 1
        c = Course.objects.create(
            title=f"C{self.n}", slug=f"c{self.n}", description="d", category=self.cat,
            instructor=instructor or self.teacher, status="published", duration_hours=1,
            pricing_type=pricing_type, price=Decimal(price), currency="EGP", learning_mode="browse",
        )
        Card.objects.create(course=c, card_id="k", card_type="knowledge", title="K", content="c", order=1,
                            details={"explanation": "e"})
        return c

    def enroll(self, c, **kw):
        self.client.force_authenticate(kw.pop("as_user", self.learner))
        return self.client.post(f"/api/v1/courses/{c.slug}/enroll/")

    def content(self, c, user=None):
        self.client.force_authenticate(user or self.learner)
        return self.client.get(f"/api/v1/courses/{c.slug}/content/")


class FlagOffUnchangedTests(GateBase):
    def test_flag_default_is_off(self):
        from api.admin_ai.flags import DEFAULTS, is_enabled

        self.assertIs(DEFAULTS["entitlements.course_access"], False)
        self.assertFalse(is_enabled("entitlements.course_access", self.learner))

    def test_enrol_statuses_as_today(self):
        self.assertEqual(self.enroll(self.course("free", "0")).status_code, 201)
        self.assertEqual(self.enroll(self.course("one_time", "50")).status_code, 402)
        self.assertEqual(self.enroll(self.course("subscription", "0")).status_code, 201)  # today's rule
        self.assertEqual(self.enroll(self.course("subscription", "30")).status_code, 402)
        owned = self.course("free", "0")
        self.assertEqual(self.enroll(owned).status_code, 201)
        self.assertEqual(self.enroll(owned).status_code, 409)

    def test_content_statuses_as_today(self):
        paid = self.course("one_time", "50")
        self.assertEqual(self.content(paid).status_code, 403)  # not enrolled
        CourseEnrollment.objects.create(user=self.learner, course=paid)
        self.assertEqual(self.content(paid).status_code, 200)  # enrolled, no payment check today
        sub = self.course("subscription", "0")
        CourseEnrollment.objects.create(user=self.learner, course=sub, status="dropped")
        self.assertEqual(self.content(sub).status_code, 200)

    def test_card_action_as_today(self):
        sub = self.course("subscription", "0")
        CourseEnrollment.objects.create(user=self.learner, course=sub, status="dropped")
        card = sub.cards.first()
        r = self.client.post(f"/api/v1/cards/{card.id}/reveal/")
        self.assertEqual(r.status_code, 200)  # flag off: no gate; the flag-on test gets 403


class FlagOnTests(GateBase):
    def setUp(self):
        super().setUp()
        flag(True)

    def test_free_and_owned_pass(self):
        free = self.course("free", "0")
        self.assertEqual(self.enroll(free).status_code, 201)
        self.assertEqual(self.content(free).status_code, 200)
        paid = self.course("one_time", "50")
        CourseEnrollment.objects.create(user=self.learner, course=paid)
        self.assertEqual(self.content(paid).status_code, 200)

    def test_purchasable_course_still_402_on_enrol(self):
        self.assertEqual(self.enroll(self.course("one_time", "50")).status_code, 402)

    def test_staff_and_instructor_pass(self):
        sub = self.course("subscription", "0")
        self.assertEqual(self.content(sub, self.staff).status_code, 200)
        self.assertEqual(self.content(sub, self.teacher).status_code, 403)  # not enrolled: today's rule
        CourseEnrollment.objects.create(user=self.teacher, course=sub)
        CourseEnrollment.objects.create(user=self.staff, course=sub)
        self.assertEqual(self.content(sub, self.teacher).status_code, 200)
        self.assertEqual(self.content(sub, self.staff).status_code, 200)
        self.assertEqual(self.enroll(self.course("subscription", "0"), as_user=self.teacher).status_code, 201)

    def test_no_access_403_with_en_and_ar_text(self):
        sub = self.course("subscription", "0")
        r = self.enroll(sub)
        self.assertEqual(r.status_code, 403)
        body = r.json()
        self.assertEqual(body["code"], "course_access_locked")
        self.assertEqual(body["upsell_key"], "course.package_upgrade")
        self.assertTrue(body["detail_en"] and body["detail_ar"])
        self.assertEqual(body["detail"], body["detail_en"])
        self.assertIsInstance(body["upsell"], list)
        self.assertFalse(CourseEnrollment.objects.filter(user=self.learner, course=sub).exists())
        self.client.force_authenticate(self.learner)
        ar = self.client.post(f"/api/v1/courses/{sub.slug}/enroll/", HTTP_ACCEPT_LANGUAGE="ar")
        self.assertEqual(ar.json()["detail"], ar.json()["detail_ar"])

    def test_content_blocked_for_enrolled_without_access(self):
        sub = self.course("subscription", "0")
        CourseEnrollment.objects.create(user=self.learner, course=sub, status="dropped")
        r = self.content(sub)
        self.assertEqual(r.status_code, 403)
        self.assertEqual(r.json()["code"], "course_access_locked")

    def test_package_grant_opens_subscription_course(self):
        sub = self.course("subscription", "0")
        EntitlementOverride.objects.create(
            user=self.learner, feature=FeatureDefinition.objects.get(key=KEY), value=True
        )
        self.assertEqual(self.enroll(sub).status_code, 201)
        self.assertEqual(self.content(sub).status_code, 200)
        priced = self.course("both", "40")
        self.assertEqual(self.enroll(priced).status_code, 201)

    def test_card_action_blocked_without_access(self):
        sub = self.course("subscription", "0")
        CourseEnrollment.objects.create(user=self.learner, course=sub, status="dropped")
        card = sub.cards.first()
        r = self.client.post(f"/api/v1/cards/{card.id}/reveal/")
        self.assertEqual(r.status_code, 403)
        self.assertEqual(r.json()["code"], "course_access_locked")

    def test_reads_consume_nothing(self):
        sub = self.course("subscription", "0")
        EntitlementOverride.objects.create(
            user=self.learner, feature=FeatureDefinition.objects.get(key=KEY), value=True
        )
        self.enroll(sub)
        self.content(sub)
        self.assertEqual((UsageEvent.objects.count(), UsageCounter.objects.count()), (0, 0))
