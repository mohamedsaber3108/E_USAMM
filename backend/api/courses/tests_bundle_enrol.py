"""T-28: bundle enrol must not skip payment."""
from decimal import Decimal
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from .models import Course, CourseBundle, CourseCategory, CourseEnrollment

User = get_user_model()


class BundleEnrolPaymentTest(TestCase):
    def setUp(self):
        # No Redis in tests: Course post_save signals enqueue jobs via django_rq.
        patcher = patch("django_rq.get_queue")
        patcher.start()
        self.addCleanup(patcher.stop)
        self.instructor = User.objects.create_user(email="i@t.com", password="pw12345!")
        self.student = User.objects.create_user(email="s@t.com", password="pw12345!")
        self.cat = CourseCategory.objects.create(name="Tech", slug="tech")
        self.client = APIClient()

    def course(self, slug, ptype, price):
        return Course.objects.create(
            title=f"Course {slug}", slug=slug, description="d", category=self.cat,
            instructor=self.instructor, status="published", duration_hours=2,
            pricing_type=ptype, price=Decimal(price), currency="EGP",
        )

    def bundle(self, courses, price="0"):
        b = CourseBundle.objects.create(title="B", is_active=True, price=Decimal(price))
        b.courses.set(courses)
        return b

    def url(self, b):
        return f"/api/v1/bundles/{b.pk}/enroll/"

    def test_paid_course_in_bundle_returns_402_and_enrols_nothing(self):
        b = self.bundle([self.course("f1", "free", "0"), self.course("p1", "one_time", "250")])
        self.client.force_authenticate(self.student)
        with self.assertLogs("api.courses.views_bundle", level="INFO") as logs:
            r = self.client.post(self.url(b))
        self.assertEqual(r.status_code, 402)
        self.assertEqual(r.data["detail"], "This bundle requires purchase.")
        self.assertIn(f"event=bundle_enrol_payment_required bundle_id={b.pk}", logs.output[0])
        self.assertEqual(CourseEnrollment.objects.count(), 0)

    def test_paid_bundle_price_returns_402(self):
        b = self.bundle([self.course("f1", "free", "0")], price="300")
        self.client.force_authenticate(self.student)
        r = self.client.post(self.url(b))
        self.assertEqual(r.status_code, 402)
        self.assertEqual(CourseEnrollment.objects.count(), 0)

    def test_detail_reports_paid_flags(self):
        b = self.bundle([self.course("f1", "free", "0"), self.course("p1", "one_time", "250")])
        self.client.force_authenticate(self.student)
        r = self.client.get(f"/api/v1/bundles/{b.pk}/")
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.data["is_paid"])
        self.assertEqual({c["slug"]: c["is_paid"] for c in r.data["courses"]}, {"f1": False, "p1": True})

    def test_free_bundle_enrols(self):
        b = self.bundle([self.course("f1", "free", "0"), self.course("f2", "free", "0")])
        self.client.force_authenticate(self.student)
        r = self.client.post(self.url(b))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(CourseEnrollment.objects.filter(user=self.student).count(), 2)

    def test_anonymous_gets_401(self):
        b = self.bundle([self.course("f1", "free", "0")])
        r = self.client.post(self.url(b))
        self.assertEqual(r.status_code, 401)
        self.assertEqual(CourseEnrollment.objects.count(), 0)
