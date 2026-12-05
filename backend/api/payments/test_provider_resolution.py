"""
Provider-resolution safety tests — no silent fallback, fail-safe on unknown /
unconfigured providers. These are provider-INDEPENDENT (they do not depend on
any real Bank of Alexandria behavior); they assert the gateway abstraction's
contract only.
"""
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from api.courses.models import Course, CourseCategory, CourseEnrollment
from api.payments.models import Order
from api.payments.gateways import (
    get_gateway, UnknownProviderError, ManualGateway,
    BankOfAlexandriaGateway, available_providers,
)

User = get_user_model()


class GetGatewayResolutionTest(TestCase):
    """Unit-level: get_gateway() resolution rules."""

    def test_explicit_unknown_provider_raises(self):
        # An explicitly requested, unregistered provider must raise — NOT fall
        # back to manual.
        with self.assertRaises(UnknownProviderError):
            get_gateway("definitely_not_a_provider")

    def test_explicit_known_provider_returns_that_provider(self):
        self.assertIsInstance(get_gateway("manual"), ManualGateway)
        self.assertIsInstance(
            get_gateway("bank_of_alexandria"), BankOfAlexandriaGateway
        )

    def test_none_uses_default_manual_out_of_the_box(self):
        # No explicit provider + default 'manual' -> manual.
        self.assertIsInstance(get_gateway(None), ManualGateway)

    @override_settings(PAYMENTS_DEFAULT_PROVIDER="bank_of_alexandria")
    def test_none_uses_configured_default(self):
        self.assertIsInstance(get_gateway(None), BankOfAlexandriaGateway)

    @override_settings(PAYMENTS_DEFAULT_PROVIDER="garbage_default")
    def test_unknown_default_falls_back_to_manual_not_raise(self):
        # A misconfigured DEFAULT must not break checkout; it degrades to the
        # always-available manual path (and logs a warning). This is NOT a
        # cross-provider silent fallback — it's the documented default behavior.
        self.assertIsInstance(get_gateway(None), ManualGateway)

    def test_boa_disabled_until_merchant_id_set(self):
        # Without BANK_OF_ALEXANDRIA_MERCHANT_ID, BoA is NOT in the usable list.
        self.assertNotIn("bank_of_alexandria", available_providers())

    @override_settings(BANK_OF_ALEXANDRIA_MERCHANT_ID="sandbox-merchant-id")
    def test_boa_listed_when_merchant_id_set(self):
        # Setting the id makes it "available" (listed). Note: being listed does
        # NOT mean it can transact — the adapter still raises NotImplementedError
        # until the real implementation lands. This is the enable *gate*, not the
        # implementation.
        self.assertIn("bank_of_alexandria", available_providers())

    def test_boa_methods_fail_safe_not_implemented(self):
        gw = get_gateway("bank_of_alexandria")
        order = object()  # not used before the guard raises
        with self.assertRaises(NotImplementedError):
            gw.create_checkout(order)
        with self.assertRaises(NotImplementedError):
            gw.handle_webhook(None)
        with self.assertRaises(NotImplementedError):
            gw.refund(order, 100, "x")


class CheckoutProviderSafetyTest(TestCase):
    """API-level: CheckoutView never 500s or silently falls back."""

    def setUp(self):
        self.user = User.objects.create_user(
            email="chk@test.com", password="pw12345!", first_name="C", last_name="K"
        )
        self.instructor = User.objects.create_user(
            email="chkinst@test.com", password="pw12345!", first_name="I", last_name="N"
        )
        self.category = CourseCategory.objects.create(name="C", slug="c")
        self.paid_course = Course.objects.create(
            title="Paid", slug="paid-x", description="d", category=self.category,
            instructor=self.instructor, status="published", duration_hours=2,
            pricing_type="one_time", price=Decimal("100.00"), currency="EGP",
        )
        self.api = APIClient()
        self.api.force_authenticate(user=self.user)

    def test_unknown_explicit_provider_returns_400_no_order(self):
        before = Order.objects.count()
        resp = self.api.post(
            "/api/v1/payments/checkout/",
            data={"item_type": "course", "item_id": self.paid_course.id,
                  "provider": "not_a_real_provider"},
            format="json",
        )
        self.assertEqual(resp.status_code, 400, resp.content)
        body = resp.json()
        self.assertIn("available_providers", body)
        self.assertIn("manual", body["available_providers"])
        # Crucially: no dangling order row was created for the bad request.
        self.assertEqual(Order.objects.count(), before)
        # And it did NOT silently create a manual order.
        self.assertFalse(
            Order.objects.filter(user=self.user, course=self.paid_course).exists()
        )

    def test_manual_provider_still_works(self):
        resp = self.api.post(
            "/api/v1/payments/checkout/",
            data={"item_type": "course", "item_id": self.paid_course.id,
                  "provider": "manual"},
            format="json",
        )
        self.assertEqual(resp.status_code, 201, resp.content)
        order_id = resp.json()["order"]["id"]
        self.assertEqual(Order.objects.get(pk=order_id).provider, "manual")

    @override_settings(BANK_OF_ALEXANDRIA_MERCHANT_ID="sandbox-merchant-id",
                       PAYMENTS_ENABLED=True)
    def test_boa_requested_but_unimplemented_returns_501_not_500(self):
        # BoA is "enabled" (merchant id set) but the adapter is not implemented.
        # Checkout must surface a controlled 501 (not configured / not
        # implemented), NOT a 500, and NOT a silent manual settlement.
        resp = self.api.post(
            "/api/v1/payments/checkout/",
            data={"item_type": "course", "item_id": self.paid_course.id,
                  "provider": "bank_of_alexandria"},
            format="json",
        )
        self.assertEqual(resp.status_code, 501, resp.content)
        order = Order.objects.filter(user=self.user, course=self.paid_course).first()
        self.assertIsNotNone(order)
        # The order is recorded against BoA and left pending — it is NOT paid
        # and entitlement was NOT granted via a silent fallback.
        self.assertEqual(order.provider, "bank_of_alexandria")
        self.assertEqual(order.status, "pending")
        self.assertFalse(order.entitlement_granted)
        self.assertFalse(
            CourseEnrollment.objects.filter(user=self.user, course=self.paid_course).exists()
        )


class WebhookProviderSafetyTest(TestCase):
    def setUp(self):
        self.api = APIClient()

    def test_unknown_provider_webhook_returns_404_not_500(self):
        resp = self.api.post(
            "/api/v1/payments/webhook/not_a_real_provider/",
            data={"anything": True}, format="json",
        )
        self.assertEqual(resp.status_code, 404, resp.content)
