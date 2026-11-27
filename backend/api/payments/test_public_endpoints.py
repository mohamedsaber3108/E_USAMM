"""T-08: anonymous access to every payments route that is public or was changed."""
from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from api.payments.models import WebhookEvent

User = get_user_model()


class PaymentsPublicRoutesTest(TestCase):
    def setUp(self):
        self.anon = APIClient()

    # Public by design: display-only currency data.
    def test_fx_routes_are_public(self):
        for url in (
            "/api/v1/payments/fx/currencies/",
            "/api/v1/payments/fx/rates/",
            "/api/v1/payments/fx/convert/?base_amount_minor=1000&display_currency=EGP",
        ):
            self.assertEqual(self.anon.get(url).status_code, 200, url)

    # Changed: was public, now needs login.
    def test_providers_needs_login(self):
        self.assertEqual(self.anon.get("/api/v1/payments/providers/").status_code, 401)
        user = User.objects.create_user(email="p@test.com", password="pw12345!")
        logged_in = APIClient()
        logged_in.force_authenticate(user=user)
        resp = logged_in.get("/api/v1/payments/providers/")
        self.assertEqual(resp.status_code, 200)
        self.assertIn("manual", resp.json()["providers"])

    # Changed: manual gateway has no webhook, so nothing is written.
    def test_manual_webhook_is_404_and_writes_nothing(self):
        resp = self.anon.post("/api/v1/payments/webhook/manual/", data={"a": 1}, format="json")
        self.assertEqual(resp.status_code, 404)
        self.assertEqual(WebhookEvent.objects.count(), 0)

    # Unchanged: webhook stays public, unknown provider is 404.
    def test_unknown_webhook_provider_is_404(self):
        resp = self.anon.post("/api/v1/payments/webhook/nope/", data={}, format="json")
        self.assertEqual(resp.status_code, 404)

    # Unchanged: login-only routes still refuse anonymous callers.
    def test_checkout_and_orders_need_login(self):
        self.assertEqual(self.anon.post("/api/v1/payments/checkout/", data={}, format="json").status_code, 401)
        self.assertEqual(self.anon.get("/api/v1/payments/orders/").status_code, 401)
