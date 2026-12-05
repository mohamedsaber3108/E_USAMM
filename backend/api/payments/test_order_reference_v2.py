"""Order reference v2 E-YYYY-XXXXXXXX (ADR-P07-002)."""
from decimal import Decimal
from unittest import mock

from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import TestCase, override_settings
from django.utils import timezone

from api.courses.models import Course, CourseCategory
from api.payments.models import Order
from api.payments.references import V2_RE, new_order_reference

User = get_user_model()


class OrderReferenceV2Test(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="ref@test.com", password="pw12345!", first_name="R", last_name="F")
        cat = CourseCategory.objects.create(name="R", slug="r")
        self.course = Course.objects.create(
            title="R", slug="ref-c", description="d", category=cat,
            instructor=self.user, status="published", duration_hours=1,
            currency="EGP", pricing_type="one_time", price=Decimal("10.00"))

    def _order(self):
        return Order.objects.create(
            user=self.user, item_type="course", course=self.course,
            amount=Decimal("10.00"), currency="EGP", provider="manual", status="pending")

    def test_default_flag_off_keeps_old_format(self):
        self.assertFalse(settings.ORDER_REF_V2)
        o = self._order()
        self.assertEqual(o.reference, f"E-PAY-{o.pk:08d}")

    @override_settings(ORDER_REF_V2=True)
    def test_flag_on_new_format(self):
        o = self._order()
        o.refresh_from_db()
        self.assertRegex(o.reference, V2_RE)
        self.assertTrue(o.reference.startswith(f"E-{timezone.now().year}-"))
        self.assertEqual(len(o.reference), 15)

    @override_settings(ORDER_REF_V2=True)
    def test_unique_in_many_orders(self):
        refs = {self._order().reference for _ in range(300)}
        self.assertEqual(len(refs), 300)

    @override_settings(ORDER_REF_V2=True)
    def test_old_reference_unchanged_after_flag_on(self):
        with override_settings(ORDER_REF_V2=False):
            old = self._order()
        old_ref = old.reference
        old.status = "failed"
        old.save()
        old.refresh_from_db()
        self.assertEqual(old.reference, old_ref)
        self.assertTrue(old_ref.startswith("E-PAY-"))

    @override_settings(ORDER_REF_V2=True)
    def test_collision_retries_then_fails(self):
        first = self._order()
        with mock.patch("api.payments.references.secrets.choice", return_value="0"):
            # body is all zeros: first call free, then every retry clashes
            a = new_order_reference("E", exists=lambda r: False)
            self.assertTrue(a.endswith("00000000"))
            with self.assertRaises(RuntimeError):
                new_order_reference("E", exists=lambda r: True)
        self.assertTrue(first.reference)

    def test_db_refuses_duplicate_reference(self):
        a = self._order()
        b = self._order()
        with self.assertRaises(IntegrityError), transaction.atomic():
            Order.objects.filter(pk=b.pk).update(reference=a.reference)

    def test_blank_references_may_repeat(self):
        a, b = self._order(), self._order()
        Order.objects.filter(pk__in=[a.pk, b.pk]).update(reference="")
        self.assertEqual(Order.objects.filter(reference="").count(), 2)
