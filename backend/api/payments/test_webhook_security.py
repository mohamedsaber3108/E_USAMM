"""
T-30: the provider webhook checks the signature BEFORE any database write,
takes its dedupe id from the signed payload, and is throttled per IP.

A test-only fake gateway ("fakepay") proves the valid path. It signs with a
throwaway secret that exists only in this file. No real provider is involved.
"""
import hashlib
import hmac
import json
from decimal import Decimal
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from api.courses.models import Course, CourseCategory
from api.payments import gateways
from api.payments.models import Order, WebhookEvent

User = get_user_model()

TEST_SECRET = b"fakepay-test-only-not-a-real-secret"
URL = "/api/v1/payments/webhook/fakepay/"


class FakeGateway(gateways.PaymentGateway):
    provider_id = "fakepay"
    handled = 0

    def verify_signature(self, raw_body, headers):
        sent = headers.get("X-Fake-Signature", "")
        good = hmac.new(TEST_SECRET, raw_body, hashlib.sha256).hexdigest()
        return hmac.compare_digest(sent, good)

    def event_id_from_signed_payload(self, raw_body):
        try:
            return str(json.loads(raw_body).get("id", ""))
        except ValueError:
            return ""

    def handle_webhook(self, request):
        FakeGateway.handled += 1
        return json.loads(request.body).get("order_id")


def sign(body: bytes) -> str:
    return hmac.new(TEST_SECRET, body, hashlib.sha256).hexdigest()


@mock.patch.dict(gateways._GATEWAYS, {"fakepay": FakeGateway})
@override_settings(PAYMENTS_ENABLED=True)
class WebhookSecurityTest(TestCase):
    def setUp(self):
        cache.clear()
        FakeGateway.handled = 0
        self.api = APIClient()
        user = User.objects.create_user(
            email="wh@test.com", password="pw12345!", first_name="W", last_name="H"
        )
        instructor = User.objects.create_user(
            email="whi@test.com", password="pw12345!", first_name="I", last_name="N"
        )
        category = CourseCategory.objects.create(name="C", slug="c")
        self.course = Course.objects.create(
            title="Paid", slug="paid-wh", description="d", category=category,
            instructor=instructor, status="published", duration_hours=2,
            pricing_type="one_time", price=Decimal("100.00"), currency="EGP",
        )
        self.order = Order.objects.create(
            user=user, item_type="course", course=self.course,
            amount=Decimal("100.00"), currency="EGP", provider="fakepay",
            status="pending",
        )

    def tearDown(self):
        cache.clear()

    def _genuine(self, event_id="evt_real_1"):
        body = json.dumps({"id": event_id, "order_id": self.order.id}).encode()
        return self.api.post(
            URL, data=body, content_type="application/json",
            HTTP_X_FAKE_SIGNATURE=sign(body),
        )

    def test_junk_calls_leave_no_rows(self):
        for i in range(50):
            resp = self.api.post(
                URL, data=b'{"id": "x%d"}' % i, content_type="application/json",
                HTTP_X_EVENT_ID=f"hdr-{i}", HTTP_X_FAKE_SIGNATURE="nope",
            )
            self.assertEqual(resp.status_code, 400)
        self.assertEqual(WebhookEvent.objects.count(), 0)

    def test_junk_with_real_event_id_does_not_block_genuine_delivery(self):
        junk = self.api.post(
            URL, data=json.dumps({"id": "evt_real_1"}).encode(),
            content_type="application/json",
            HTTP_X_EVENT_ID="evt_real_1", HTTP_IDEMPOTENCY_KEY="evt_real_1",
            HTTP_X_FAKE_SIGNATURE="forged",
        )
        self.assertEqual(junk.status_code, 400)
        self.assertEqual(WebhookEvent.objects.count(), 0)

        resp = self._genuine("evt_real_1")
        self.assertEqual(resp.status_code, 200, resp.content)
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, "paid")

    def test_genuine_repeat_acknowledged_once_settles_one_order(self):
        first = self._genuine()
        second = self._genuine()
        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.status_code, 200)
        self.assertIn("Duplicate", second.json()["detail"])
        self.assertEqual(FakeGateway.handled, 1)
        self.assertEqual(WebhookEvent.objects.count(), 1)
        event = WebhookEvent.objects.get()
        self.assertTrue(event.signature_valid)
        self.assertTrue(event.processed)
        self.assertEqual(event.order_id, self.order.id)
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, "paid")

    def test_dedupe_id_ignores_headers(self):
        body = json.dumps({"id": "evt_signed", "order_id": self.order.id}).encode()
        self.api.post(
            URL, data=body, content_type="application/json",
            HTTP_X_FAKE_SIGNATURE=sign(body), HTTP_X_EVENT_ID="attacker-chosen",
        )
        self.assertEqual(list(WebhookEvent.objects.values_list("event_id", flat=True)), ["evt_signed"])

    def test_valid_signature_without_event_id_writes_nothing(self):
        body = b"{}"
        resp = self.api.post(
            URL, data=body, content_type="application/json",
            HTTP_X_FAKE_SIGNATURE=sign(body),
        )
        self.assertEqual(resp.status_code, 400)
        self.assertEqual(WebhookEvent.objects.count(), 0)

    def test_overlong_event_id_writes_nothing(self):
        body = json.dumps({"id": "e" * 500}).encode()
        resp = self.api.post(
            URL, data=body, content_type="application/json",
            HTTP_X_FAKE_SIGNATURE=sign(body),
        )
        self.assertEqual(resp.status_code, 400)
        self.assertEqual(WebhookEvent.objects.count(), 0)

    def test_unconfigured_provider_answers_501_and_writes_nothing(self):
        for name in ("stripe", "paymob", "fawry", "bank_of_alexandria"):
            resp = self.api.post(
                f"/api/v1/payments/webhook/{name}/", data=b'{"id": "a"}',
                content_type="application/json", HTTP_X_EVENT_ID="a",
            )
            self.assertEqual(resp.status_code, 501, name)
        self.assertEqual(WebhookEvent.objects.count(), 0)

    def test_oversized_body_rejected_413_and_writes_nothing(self):
        body = b"x" * (64 * 1024 + 1)
        resp = self.api.post(
            URL, data=body, content_type="application/json",
            HTTP_X_FAKE_SIGNATURE=sign(body),
        )
        self.assertEqual(resp.status_code, 413)
        self.assertEqual(WebhookEvent.objects.count(), 0)

    @override_settings(PAYMENT_WEBHOOK_THROTTLE_RATE="3/min")
    def test_throttle_returns_429(self):
        codes = [
            self.api.post(
                "/api/v1/payments/webhook/stripe/", data=b"{}",
                content_type="application/json",
            ).status_code
            for _ in range(5)
        ]
        self.assertEqual(codes, [501, 501, 501, 429, 429])
        self.assertEqual(WebhookEvent.objects.count(), 0)
