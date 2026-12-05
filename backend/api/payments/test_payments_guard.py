"""PAYMENTS_ENABLED kill switch and .env.example name checks (ADR-P07-004)."""
from decimal import Decimal
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from api.courses.models import Course, CourseCategory
from api.payments.models import Order

User = get_user_model()
URL = "/api/v1/payments/checkout/"


class PaymentsGuardTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="guard@test.com", password="pw12345!", first_name="G", last_name="D"
        )
        inst = User.objects.create_user(
            email="guardi@test.com", password="pw12345!", first_name="I", last_name="N"
        )
        cat = CourseCategory.objects.create(name="G", slug="g")
        common = dict(description="d", category=cat, instructor=inst,
                      status="published", duration_hours=1, currency="EGP")
        self.paid = Course.objects.create(
            title="Paid", slug="guard-paid", pricing_type="one_time",
            price=Decimal("100.00"), **common)
        self.free = Course.objects.create(
            title="Free", slug="guard-free", pricing_type="free",
            price=Decimal("0.00"), **common)
        self.api = APIClient()
        self.api.force_authenticate(user=self.user)

    def test_default_is_off(self):
        self.assertFalse(settings.PAYMENTS_ENABLED)

    def test_off_refuses_non_manual_with_503_and_no_order(self):
        resp = self.api.post(URL, {"item_type": "course", "item_id": self.paid.id,
                                   "provider": "stripe"}, format="json")
        self.assertEqual(resp.status_code, 503, resp.content)
        self.assertEqual(resp.json()["code"], "payments_disabled")
        self.assertEqual(Order.objects.count(), 0)

    @override_settings(PAYMENTS_DEFAULT_PROVIDER="stripe")
    def test_off_refuses_non_manual_default_provider(self):
        resp = self.api.post(URL, {"item_type": "course", "item_id": self.paid.id},
                             format="json")
        self.assertEqual(resp.status_code, 503, resp.content)
        self.assertEqual(resp.json()["code"], "payments_disabled")

    def test_off_free_order_still_works(self):
        resp = self.api.post(URL, {"item_type": "course", "item_id": self.free.id,
                                   "provider": "stripe"}, format="json")
        self.assertEqual(resp.status_code, 201, resp.content)
        self.assertTrue(resp.json()["checkout"]["free"])

    def test_off_manual_still_works(self):
        resp = self.api.post(URL, {"item_type": "course", "item_id": self.paid.id,
                                   "provider": "manual"}, format="json")
        self.assertEqual(resp.status_code, 201, resp.content)

    @override_settings(PAYMENTS_ENABLED=True)
    def test_on_unimplemented_provider_is_501_as_before(self):
        resp = self.api.post(URL, {"item_type": "course", "item_id": self.paid.id,
                                   "provider": "stripe"}, format="json")
        self.assertEqual(resp.status_code, 501, resp.content)


class EnvExampleTest(TestCase):
    def _values(self):
        path = Path(settings.BASE_DIR) / ".env.example"
        out = {}
        for line in path.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                out[k.strip()] = v.strip()
        return out

    def test_mpgs_names_present_and_empty(self):
        vals = self._values()
        mpgs = [k for k in vals if k.startswith("MPGS_")]
        self.assertGreaterEqual(len(mpgs), 10)
        self.assertIn("PAYMENT_GATEWAY_MODE", vals)
        for k in mpgs + ["PAYMENT_GATEWAY_MODE"]:
            self.assertEqual(vals[k], "", k)

    def test_payments_enabled_example_is_false(self):
        self.assertEqual(self._values()["PAYMENTS_ENABLED"], "false")
