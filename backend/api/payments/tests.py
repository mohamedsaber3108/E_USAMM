"""
Payments flow tests — verify order lifecycle + entitlement granting without
depending on any external provider (uses the manual gateway).
"""
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from api.courses.models import Course, CourseCategory, CourseEnrollment
from api.payments.models import Order

User = get_user_model()


class PaymentsFlowTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="buyer@test.com", password="pw12345!", first_name="Buy", last_name="Er"
        )
        self.instructor = User.objects.create_user(
            email="inst@test.com", password="pw12345!", first_name="In", last_name="St"
        )
        self.category = CourseCategory.objects.create(name="Cat", slug="cat")
        # DRF client with JWT-cookie auth bypassed via force_authenticate.
        self.api = APIClient()
        self.api.force_authenticate(user=self.user)

    def _course(self, slug, price, pricing_type):
        return Course.objects.create(
            title=f"Course {slug}",
            slug=slug,
            description="desc",
            category=self.category,
            instructor=self.instructor,
            status="published",
            duration_hours=5,
            pricing_type=pricing_type,
            price=Decimal(price),
            currency="EGP",
        )

    def test_paid_course_order_grants_enrollment_on_mark_paid(self):
        course = self._course("paid-1", "99.00", "one_time")
        order = Order.objects.create(
            user=self.user, item_type="course", course=course,
            amount=Decimal("99.00"), currency="EGP", provider="manual", status="pending",
        )
        self.assertFalse(
            CourseEnrollment.objects.filter(user=self.user, course=course).exists()
        )

        order.mark_paid(provider_reference="manual-test")

        order.refresh_from_db()
        self.assertEqual(order.status, "paid")
        self.assertTrue(order.entitlement_granted)
        self.assertIsNotNone(order.paid_at)
        self.assertTrue(
            CourseEnrollment.objects.filter(user=self.user, course=course).exists()
        )

    def test_mark_paid_is_idempotent(self):
        course = self._course("paid-2", "50.00", "one_time")
        order = Order.objects.create(
            user=self.user, item_type="course", course=course,
            amount=Decimal("50.00"), currency="EGP", provider="manual", status="pending",
        )
        order.mark_paid()
        order.mark_paid()  # second call must not create a second enrollment
        self.assertEqual(
            CourseEnrollment.objects.filter(user=self.user, course=course).count(), 1
        )

    def test_free_course_checkout_grants_immediately(self):
        course = self._course("free-1", "0.00", "free")
        resp = self.api.post(
            "/api/v1/payments/checkout/",
            data={"item_type": "course", "item_id": course.id},
            format="json",
        )
        self.assertEqual(resp.status_code, 201, resp.content)
        self.assertTrue(resp.json()["checkout"].get("free"))
        self.assertTrue(
            CourseEnrollment.objects.filter(user=self.user, course=course).exists()
        )

    def test_paid_checkout_manual_creates_processing_order(self):
        course = self._course("paid-3", "120.00", "one_time")
        resp = self.api.post(
            "/api/v1/payments/checkout/",
            data={"item_type": "course", "item_id": course.id, "provider": "manual"},
            format="json",
        )
        self.assertEqual(resp.status_code, 201, resp.content)
        order_id = resp.json()["order"]["id"]
        order = Order.objects.get(pk=order_id)
        # Manual gateway returns a provider_reference -> order moves to processing.
        self.assertIn(order.status, ("processing", "pending"))
        # Not yet entitled until confirmed.
        self.assertFalse(
            CourseEnrollment.objects.filter(user=self.user, course=course).exists()
        )

    def test_duplicate_purchase_blocked(self):
        course = self._course("paid-4", "80.00", "one_time")
        CourseEnrollment.objects.create(user=self.user, course=course, status="active")
        resp = self.api.post(
            "/api/v1/payments/checkout/",
            data={"item_type": "course", "item_id": course.id},
            format="json",
        )
        self.assertEqual(resp.status_code, 409, resp.content)
