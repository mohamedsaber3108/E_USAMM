"""PAYMENTS_ENABLED kill switch and .env.example name checks (ADR-P07-004)."""
from decimal import Decimal
from pathlib import Path
from unittest import mock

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

    def test_late_check_refuses_when_early_check_is_bypassed(self):
        """First get_gateway call (early check) says manual; the later one says stripe."""
        from api.payments.gateways import get_gateway as real_get
        calls = {"n": 0}

        def fake(provider=None):
            calls["n"] += 1
            return real_get("manual" if calls["n"] == 1 else "stripe")

        with mock.patch("api.payments.views.get_gateway", side_effect=fake), \
                mock.patch("api.payments.gateways.StripeGateway.create_checkout") as cc:
            resp = self.api.post(URL, {"item_type": "course", "item_id": self.paid.id,
                                       "provider": "stripe"}, format="json")
        self.assertEqual(resp.status_code, 503, resp.content)
        self.assertEqual(resp.json()["code"], "payments_disabled")
        cc.assert_not_called()
        self.assertEqual(Order.objects.count(), 0)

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


class KillSwitchEverywhereTest(TestCase):
    """Webhook, staff confirm and refund approve are also off (PR 141 round 2)."""

    def setUp(self):
        self.admin = User.objects.create_superuser(
            email="ksadmin@test.com", password="pw12345!", first_name="A", last_name="D")
        self.buyer = User.objects.create_user(
            email="ksbuyer@test.com", password="pw12345!", first_name="B", last_name="Y")
        cat = CourseCategory.objects.create(name="K", slug="k")
        self.course = Course.objects.create(
            title="KS", slug="ks-paid", description="d", category=cat,
            instructor=self.admin, status="published", duration_hours=1,
            currency="EGP", pricing_type="one_time", price=Decimal("100.00"))
        self.api = APIClient()
        self.api.force_authenticate(user=self.admin)

    def _order(self, provider):
        return Order.objects.create(
            user=self.buyer, item_type="course", course=self.course,
            amount=Decimal("100.00"), currency="EGP", provider=provider, status="pending")

    def test_webhook_503_and_no_write(self):
        from api.payments.models import WebhookEvent
        resp = APIClient().post("/api/v1/payments/webhook/stripe/", {"id": "evt_1"},
                                format="json")
        self.assertEqual(resp.status_code, 503, resp.content)
        self.assertEqual(resp.json()["code"], "payments_disabled")
        self.assertEqual(WebhookEvent.objects.count(), 0)

    def test_staff_confirm_non_manual_503_and_order_unchanged(self):
        order = self._order("stripe")
        resp = self.api.post(f"/api/v1/payments/orders/{order.id}/confirm/", {}, format="json")
        self.assertEqual(resp.status_code, 503, resp.content)
        self.assertEqual(resp.json()["code"], "payments_disabled")
        order.refresh_from_db()
        self.assertEqual(order.status, "pending")

    def test_staff_confirm_manual_still_works(self):
        order = self._order("manual")
        resp = self.api.post(f"/api/v1/payments/orders/{order.id}/confirm/", {"reason": "bank transfer seen"}, format="json")
        self.assertEqual(resp.status_code, 200, resp.content)
        order.refresh_from_db()
        self.assertEqual(order.status, "paid")

    def test_refund_approve_non_manual_503_and_unchanged(self):
        from api.payments.models import Refund
        order = self._order("stripe")
        refund = Refund.objects.create(
            order=order, amount_minor=order.amount_minor, currency="EGP",
            requested_by=self.buyer, status="requested")
        resp = self.api.post(f"/api/v1/payments/refunds/{refund.id}/approve/", {}, format="json")
        self.assertEqual(resp.status_code, 503, resp.content)
        self.assertEqual(resp.json()["code"], "payments_disabled")
        refund.refresh_from_db()
        self.assertEqual(refund.status, "requested")

    def test_refused_checkout_skips_idempotency_lookup(self):
        Order.objects.create(
            user=self.admin, item_type="course", course=self.course,
            amount=Decimal("100.00"), currency="EGP", provider="stripe",
            status="pending", idempotency_key="k1")
        resp = self.api.post(URL, {"item_type": "course", "item_id": self.course.id,
                                   "provider": "stripe", "idempotency_key": "k1"},
                             format="json")
        self.assertEqual(resp.status_code, 503, resp.content)


class PaymentsEnabledParseTest(TestCase):
    def test_unknown_value_means_off(self):
        import os
        from unittest import mock
        import importlib
        from config.settings import base
        for value, expected in (("maybe", False), ("", False), ("true", True), ("1", True)):
            with mock.patch.dict(os.environ, {"PAYMENTS_ENABLED": value}):
                importlib.reload(base)
                self.assertIs(base.PAYMENTS_ENABLED, expected, value)
        importlib.reload(base)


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
