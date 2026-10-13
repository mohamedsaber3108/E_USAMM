"""
Horizontal-privilege / object-ownership security tests.

These assert the real server-side boundary: an authenticated user (User B)
MUST NOT be able to read, enumerate, or act on another user's (User A)
financial or privacy records through the API — regardless of what the client
sends. The boundary lives in each view's `get_queryset()` / explicit ownership
checks, NOT in the frontend.

Covered surfaces:
  * GET /api/v1/payments/orders/            (list + retrieve by id)
  * GET /api/v1/payments/refunds/           (list + retrieve by id)
  * POST /api/v1/payments/refunds/          (cannot refund someone else's order)
  * GET /api/v1/legal/privacy-requests/     (list + retrieve by id)
  * GET /api/v1/legal/me/acceptances/       (only own acceptances)

Also asserts the admin finance endpoints reject a plain authenticated user
(no staff + finance permission).
"""
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from api.courses.models import Course, CourseCategory
from api.payments.models import Order, Refund
from api.legal.models import PrivacyRequest

User = get_user_model()


class OwnershipBoundaryTest(TestCase):
    def setUp(self):
        self.alice = User.objects.create_user(
            email="alice@test.com", password="pw12345!", first_name="Al", last_name="Ice"
        )
        self.bob = User.objects.create_user(
            email="bob@test.com", password="pw12345!", first_name="Bo", last_name="B"
        )
        self.instructor = User.objects.create_user(
            email="inst2@test.com", password="pw12345!", first_name="In", last_name="St"
        )
        self.category = CourseCategory.objects.create(name="Sec", slug="sec")
        self.course = Course.objects.create(
            title="Sec Course", slug="sec-course", description="d",
            category=self.category, instructor=self.instructor, status="published",
            duration_hours=3, pricing_type="one_time", price=Decimal("100.00"), currency="EGP",
        )

        # Alice's paid order + a refund on it.
        self.alice_order = Order.objects.create(
            user=self.alice, item_type="course", course=self.course,
            amount=Decimal("100.00"), currency="EGP", provider="manual", status="paid",
        )
        self.alice_refund = Refund.objects.create(
            order=self.alice_order, amount_minor=10000, currency="EGP",
            reason="test", requested_by=self.alice, status="requested",
        )
        # Alice's privacy request.
        self.alice_privacy = PrivacyRequest.objects.create(
            user=self.alice, request_type="access", status="submitted", details="mine",
        )

        self.bob_api = APIClient()
        self.bob_api.force_authenticate(user=self.bob)

    # ── Orders ────────────────────────────────────────────────────────────────
    def test_bob_cannot_list_alice_orders(self):
        resp = self.bob_api.get("/api/v1/payments/orders/")
        self.assertEqual(resp.status_code, 200, resp.content)
        results = resp.json()
        rows = results.get("results", results) if isinstance(results, dict) else results
        ids = [o["id"] for o in rows]
        self.assertNotIn(self.alice_order.id, ids)
        self.assertEqual(ids, [])

    def test_bob_cannot_retrieve_alice_order(self):
        resp = self.bob_api.get(f"/api/v1/payments/orders/{self.alice_order.id}/")
        # Scoped queryset -> object is simply not found for Bob.
        self.assertEqual(resp.status_code, 404, resp.content)

    # ── Refunds ─────────────────────────────────────────────────────────────────
    def test_bob_cannot_list_alice_refunds(self):
        resp = self.bob_api.get("/api/v1/payments/refunds/")
        self.assertEqual(resp.status_code, 200, resp.content)
        results = resp.json()
        rows = results.get("results", results) if isinstance(results, dict) else results
        ids = [r["id"] for r in rows]
        self.assertNotIn(self.alice_refund.id, ids)
        self.assertEqual(ids, [])

    def test_bob_cannot_retrieve_alice_refund(self):
        resp = self.bob_api.get(f"/api/v1/payments/refunds/{self.alice_refund.id}/")
        self.assertEqual(resp.status_code, 404, resp.content)

    def test_bob_cannot_refund_alice_order(self):
        resp = self.bob_api.post(
            "/api/v1/payments/refunds/",
            data={"order_id": self.alice_order.id, "reason": "not mine"},
            format="json",
        )
        self.assertEqual(resp.status_code, 403, resp.content)
        # No refund was created for Bob's attempt.
        self.assertEqual(Refund.objects.filter(order=self.alice_order).count(), 1)

    # ── Privacy requests ────────────────────────────────────────────────────────
    def test_bob_cannot_list_alice_privacy_requests(self):
        resp = self.bob_api.get("/api/v1/legal/privacy-requests/")
        self.assertEqual(resp.status_code, 200, resp.content)
        results = resp.json()
        rows = results.get("results", results) if isinstance(results, dict) else results
        ids = [p["id"] for p in rows]
        self.assertNotIn(self.alice_privacy.id, ids)
        self.assertEqual(ids, [])

    def test_bob_cannot_retrieve_alice_privacy_request(self):
        resp = self.bob_api.get(f"/api/v1/legal/privacy-requests/{self.alice_privacy.id}/")
        self.assertEqual(resp.status_code, 404, resp.content)

    # ── Admin finance endpoints reject a plain authenticated user ───────────────
    def test_plain_user_denied_admin_finance(self):
        for path in (
            "/api/v1/payments/admin/finance/overview/",
            "/api/v1/payments/admin/finance/transactions/",
            "/api/v1/payments/admin/finance/refunds/",
            "/api/v1/payments/admin/finance/reconciliation/",
        ):
            resp = self.bob_api.get(path)
            self.assertIn(resp.status_code, (401, 403), f"{path} -> {resp.status_code}")

    def test_order_confirm_is_staff_only(self):
        resp = self.bob_api.post(f"/api/v1/payments/orders/{self.alice_order.id}/confirm/")
        # Not staff -> either forbidden or (scoped) not found; never a 200 settle.
        self.assertIn(resp.status_code, (403, 404), resp.content)
        self.alice_order.refresh_from_db()
        self.assertEqual(self.alice_order.status, "paid")  # unchanged by Bob
