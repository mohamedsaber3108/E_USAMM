"""P07 T10 (ADR-P07-003): orders for bundles.Bundle. Manual gateway only, no real provider."""
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from api.bundles.models import Bundle
from api.courses.models import Course, CourseBundle, CourseCategory, CourseEnrollment
from api.payments.models import Order

User = get_user_model()
URL = "/api/v1/payments/checkout/"


class OrderBundleV2Test(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(
            email="b2admin@test.com", password="pw12345!", first_name="A", last_name="D")
        self.buyer = User.objects.create_user(
            email="b2buyer@test.com", password="pw12345!", first_name="B", last_name="Y")
        cat = CourseCategory.objects.create(name="B2", slug="b2")
        common = dict(description="d", category=cat, instructor=self.admin,
                      status="published", duration_hours=1, currency="EGP",
                      pricing_type="one_time", price=Decimal("200.00"))
        self.c1 = Course.objects.create(title="C1", slug="b2-c1", **common)
        self.c2 = Course.objects.create(title="C2", slug="b2-c2", **common)
        self.bundle = self._bundle([self.c1, self.c2], price=Decimal("300.00"))
        self.api = APIClient()
        self.api.force_authenticate(user=self.buyer)
        self.staff = APIClient()
        self.staff.force_authenticate(user=self.admin)

    def _bundle(self, courses, **kw):
        n = Bundle.objects.count() + 1
        kw.setdefault("name", f"B{n}")
        kw.setdefault("slug", f"b2-{n}")
        kw.setdefault("description", "d")
        # Bundle.save() fails before the first insert (existing bug), so bulk_create.
        b = Bundle.objects.bulk_create([Bundle(**kw)])[0]
        b.courses.set(courses)
        return b

    def _checkout(self, item_type, item_id):
        return self.api.post(
            URL, {"item_type": item_type, "item_id": item_id, "provider": "manual"},
            format="json")

    def _pay(self, order_id):
        return self.staff.post(f"/api/v1/payments/orders/{order_id}/confirm/", {}, format="json")

    def test_create_pay_and_enrol(self):
        resp = self._checkout("bundle_v2", self.bundle.pk)
        self.assertEqual(resp.status_code, 201, resp.content)
        order = Order.objects.get()
        self.assertEqual(order.item_type, "bundle_v2")
        self.assertEqual(order.bundle_v2_id, self.bundle.pk)
        self.assertIsNone(order.bundle_id)
        self.assertEqual(order.status, "processing")
        self.assertFalse(CourseEnrollment.objects.filter(user=self.buyer).exists())
        self.assertEqual(self._pay(order.pk).status_code, 200)
        order.refresh_from_db()
        self.assertEqual(order.status, "paid")
        self.assertTrue(order.entitlement_granted)
        self.assertEqual(
            set(CourseEnrollment.objects.filter(user=self.buyer).values_list("course_id", flat=True)),
            {self.c1.pk, self.c2.pk})

    def test_price_comes_from_adapter_minor_units(self):
        self._checkout("bundle_v2", self.bundle.pk)
        order = Order.objects.get()
        self.assertEqual(order.amount, Decimal("300.00"))
        self.assertEqual(order.amount_minor, 30000)
        self.assertEqual(order.currency, "EGP")

    def test_inactive_bundle_refused(self):
        Bundle.objects.filter(pk=self.bundle.pk).update(is_active=False)
        resp = self._checkout("bundle_v2", self.bundle.pk)
        self.assertEqual(resp.status_code, 400, resp.content)
        self.assertEqual(Order.objects.count(), 0)

    def test_unpublished_course_and_empty_bundle_refused(self):
        empty = self._bundle([], price=Decimal("10.00"))
        self.assertEqual(self._checkout("bundle_v2", empty.pk).status_code, 400)
        self.c2.status = "draft"
        self.c2.save()
        self.assertEqual(self._checkout("bundle_v2", self.bundle.pk).status_code, 400)
        self.assertEqual(Order.objects.count(), 0)

    def test_unknown_bundle_404(self):
        self.assertEqual(self._checkout("bundle_v2", 99999).status_code, 404)

    def test_already_owned_is_409(self):
        for c in (self.c1, self.c2):
            CourseEnrollment.objects.create(user=self.buyer, course=c, status="active")
        self.assertEqual(self._checkout("bundle_v2", self.bundle.pk).status_code, 409)

    def test_no_duplicate_enrolment(self):
        CourseEnrollment.objects.create(user=self.buyer, course=self.c1, status="active")
        self._checkout("bundle_v2", self.bundle.pk)
        order = Order.objects.get()
        self._pay(order.pk)
        order.refresh_from_db()
        order.entitlement_granted = False
        order.save(update_fields=["entitlement_granted"])
        order.grant_entitlement()  # run the grant a second time
        self.assertEqual(CourseEnrollment.objects.filter(user=self.buyer, course=self.c1).count(), 1)
        self.assertEqual(CourseEnrollment.objects.filter(user=self.buyer).count(), 2)

    def test_old_course_bundle_order_unchanged(self):
        cb = CourseBundle.objects.create(
            title="Old", is_official=True, pricing_type="one_time", price=Decimal("150.00"), currency="EGP")
        cb.courses.set([self.c1, self.c2])
        resp = self._checkout("bundle", cb.pk)
        self.assertEqual(resp.status_code, 201, resp.content)
        order = Order.objects.get()
        self.assertEqual((order.item_type, order.bundle_id, order.bundle_v2_id),
                         ("bundle", cb.pk, None))
        self.assertEqual(order.amount, Decimal("150.00"))
        self._pay(order.pk)
        self.assertEqual(CourseEnrollment.objects.filter(user=self.buyer).count(), 2)
