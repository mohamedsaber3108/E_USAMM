"""P20-A1 T5: staff-only Learner 360 read API, flag off by default."""

from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from api.admin_ai.models import FeatureGrant, UserNote
from api.analytics.models import LearnerDailyPresence
from api.billing.models import Package, UserPackage
from api.courses.models import Course, CourseCategory, CourseEnrollment
from api.payments.models import Order

User = get_user_model()


def url(uid):
    return f"/api/v1/admin/users/{uid}/360/"


class Learner360Tests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.staff = User.objects.create_user(email="l360-staff@example.test", password="pw-not-secret-1",
                                             is_staff=True)
        cls.other = User.objects.create_user(email="l360-learner@example.test", password="pw-not-secret-1")
        cls.target = User.objects.create_user(email="l360-target@example.test", password="pw-not-secret-1",
                                              first_name="Tar", last_name="Get")
        cat = CourseCategory.objects.create(name="C", slug="c")
        course = Course.objects.create(title="Intro", slug="intro", category=cat, instructor=cls.staff,
                                       status="published", duration_hours=1)
        CourseEnrollment.objects.create(user=cls.target, course=course, progress_percentage=40)
        Order.objects.create(user=cls.target, item_type="course", course=course, amount=Decimal("100.00"),
                             currency="EGP", provider="manual", status="paid",
                             provider_reference="SECRET-PROVIDER-REF")
        pkg = Package.objects.create(code="pro", name="Pro")
        UserPackage.objects.create(user=cls.target, package=pkg)
        UserNote.objects.create(user=cls.target, author=cls.staff, text="called them")
        FeatureGrant.objects.create(user=cls.target, key="courses", reason="trial",
                                    expires_at=timezone.now() + timedelta(days=3), granted_by=cls.staff)
        now = timezone.now()
        LearnerDailyPresence.objects.create(user=cls.target, date=now.date(), minutes=5,
                                            first_seen=now, last_seen=now)

    def get(self, who, uid=None):
        c = APIClient()
        if who:
            c.force_authenticate(who)
        return c.get(url(uid or self.target.pk))

    def test_anonymous_and_learner_are_refused_even_with_flag_off(self):
        self.assertIn(self.get(None).status_code, (401, 403))
        self.assertEqual(self.get(self.other).status_code, 403)
        with override_settings(LEARNER_360_ENABLED=True):
            self.assertIn(self.get(None).status_code, (401, 403))
            self.assertEqual(self.get(self.other).status_code, 403)

    def test_flag_off_is_404_for_staff(self):
        self.assertFalse(settings.LEARNER_360_ENABLED)
        self.assertEqual(self.get(self.staff).status_code, 404)

    @override_settings(LEARNER_360_ENABLED=True)
    def test_staff_sees_all_sections(self):
        res = self.get(self.staff)
        self.assertEqual(res.status_code, 200)
        d = res.json()
        self.assertEqual(d["profile"]["email"], "l360-target@example.test")
        self.assertEqual([p["package"] for p in d["packages"]], ["Pro"])
        self.assertEqual(d["purchases"][0]["amount"], "100.00")
        self.assertEqual(d["enrolments"][0]["course"], "Intro")
        self.assertEqual(d["enrolments"][0]["progress_percentage"], "40.00")
        self.assertEqual(set(d["streak"]), {"current", "longest", "last_activity_date"})
        self.assertEqual(d["mastery"]["concepts_tracked"], 0)
        self.assertEqual(d["presence_last_days"][0]["minutes"], 5)
        self.assertEqual(d["notes"][0]["text"], "called them")
        self.assertEqual(d["grants"][0]["key"], "courses")
        self.assertEqual(d["timeline"][0]["at"] >= d["timeline"][-1]["at"], True)
        kinds = {e["kind"] for e in d["timeline"]}
        self.assertTrue({"joined", "enrolled", "order"} <= kinds)

    @override_settings(LEARNER_360_ENABLED=True)
    def test_no_secrets_in_the_answer(self):
        body = self.get(self.staff).content.decode()
        for banned in ("SECRET-PROVIDER-REF", "password", "provider_reference"):
            self.assertNotIn(banned, body)

    @override_settings(LEARNER_360_ENABLED=True)
    def test_unknown_user_is_404(self):
        self.assertEqual(self.get(self.staff, 999999).status_code, 404)

    @override_settings(LEARNER_360_ENABLED=True)
    def test_query_count_is_bounded(self):
        with self.assertNumQueries(13):
            self.assertEqual(self.get(self.staff).status_code, 200)
