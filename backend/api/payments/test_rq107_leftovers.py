"""RQ-107: P07 T1 (audit trail), T3 (timeline + filters), T5 (sandbox_fake). No real gateway calls."""
import json
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from api.core.models import AdminAuditLog
from api.courses.models import Course, CourseCategory
from api.payments.gateways import SandboxFakeGateway, UnknownProviderError, available_providers, get_gateway
from api.payments.models import Order, Refund, Transaction, WebhookEvent

User = get_user_model()


class Base(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(
            email="rq@test.com", password="pw12345!", first_name="A", last_name="D")
        self.buyer = User.objects.create_user(
            email="rqb@test.com", password="pw12345!", first_name="B", last_name="Y")
        cat = CourseCategory.objects.create(name="R", slug="r")
        self.course = Course.objects.create(
            title="RQ", slug="rq-paid", description="d", category=cat,
            instructor=self.admin, status="published", duration_hours=1,
            currency="EGP", pricing_type="one_time", price=Decimal("100.00"))
        self.api = APIClient()
        self.api.force_authenticate(user=self.admin)

    def order(self, provider="manual"):
        return Order.objects.create(
            user=self.buyer, item_type="course", course=self.course,
            amount=Decimal("100.00"), currency="EGP", provider=provider, status="pending")


class AuditTrailTest(Base):
    def test_confirm_without_reason_is_400_and_unchanged(self):
        o = self.order()
        r = self.api.post(f"/api/v1/payments/orders/{o.id}/confirm/", {}, format="json")
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.json()["code"], "reason_required")
        o.refresh_from_db()
        self.assertEqual(o.status, "pending")
        self.assertEqual(AdminAuditLog.objects.filter(action="order_confirm").count(), 0)

    def test_confirm_writes_one_audit_row(self):
        o = self.order()
        r = self.api.post(f"/api/v1/payments/orders/{o.id}/confirm/", {"reason": "cash received"}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        row = AdminAuditLog.objects.get(action="order_confirm")
        self.assertEqual(row.user_id, self.admin.id)
        self.assertEqual(row.object_id, str(o.id))
        self.assertEqual(row.reason, "cash received")

    def test_refund_reject_needs_reason_then_audits(self):
        o = self.order()
        ref = Refund.objects.create(order=o, amount_minor=o.amount_minor, currency="EGP",
                                    requested_by=self.buyer, status="requested")
        url = f"/api/v1/payments/refunds/{ref.id}/reject/"
        self.assertEqual(self.api.post(url, {}, format="json").status_code, 400)
        self.assertEqual(self.api.post(url, {"notes": "duplicate"}, format="json").status_code, 200)
        self.assertEqual(AdminAuditLog.objects.filter(action="refund_reject", reason="duplicate").count(), 1)

    def test_refund_approve_without_reason_is_400(self):
        o = self.order()
        ref = Refund.objects.create(order=o, amount_minor=o.amount_minor, currency="EGP",
                                    requested_by=self.buyer, status="requested")
        r = self.api.post(f"/api/v1/payments/refunds/{ref.id}/approve/", {}, format="json")
        self.assertEqual(r.status_code, 400)
        ref.refresh_from_db()
        self.assertEqual(ref.status, "requested")

    def test_audit_failure_rolls_back_confirm(self):
        from unittest import mock
        o = self.order()
        client = APIClient(raise_request_exception=False)
        client.force_authenticate(user=self.admin)
        with mock.patch("api.payments.views.record_finance_action", side_effect=RuntimeError("audit down")):
            r = client.post(f"/api/v1/payments/orders/{o.id}/confirm/", {"reason": "x"}, format="json")
        self.assertEqual(r.status_code, 500)
        o.refresh_from_db()
        self.assertEqual(o.status, "pending")
        self.assertEqual(Transaction.objects.filter(order=o).count(), 0)

    def test_audit_failure_rolls_back_reject(self):
        from unittest import mock
        o = self.order()
        ref = Refund.objects.create(order=o, amount_minor=o.amount_minor, currency="EGP",
                                    requested_by=self.buyer, status="requested")
        client = APIClient(raise_request_exception=False)
        client.force_authenticate(user=self.admin)
        with mock.patch("api.payments.views.record_finance_action", side_effect=RuntimeError("audit down")):
            r = client.post(f"/api/v1/payments/refunds/{ref.id}/reject/", {"reason": "x"}, format="json")
        self.assertEqual(r.status_code, 500)
        ref.refresh_from_db()
        self.assertEqual(ref.status, "requested")

    def test_audit_row_exists_only_after_status_saved(self):
        o = self.order()
        self.api.post(f"/api/v1/payments/orders/{o.id}/confirm/", {"reason": "ok"}, format="json")
        o.refresh_from_db()
        self.assertEqual(o.status, "paid")
        self.assertEqual(AdminAuditLog.objects.filter(action="order_confirm").count(), 1)

    def test_non_digit_ids_are_404_not_500(self):
        client = APIClient(raise_request_exception=False)
        client.force_authenticate(user=self.admin)
        for url in ("/api/v1/payments/orders/abc/confirm/",
                    "/api/v1/payments/refunds/abc/approve/",
                    "/api/v1/payments/refunds/abc/reject/",
                    "/api/v1/payments/admin/finance/orders/abc/timeline/"):
            r = client.post(url, {"reason": "x"}, format="json") if "timeline" not in url else client.get(url)
            self.assertIn(r.status_code, (400, 404), url)

    def test_audit_ip_uses_client_ip_helper(self):
        o = self.order()
        self.api.post(f"/api/v1/payments/orders/{o.id}/confirm/", {"reason": "ip"}, format="json",
                      REMOTE_ADDR="127.0.0.1", HTTP_X_REAL_IP="203.0.113.9")
        self.assertEqual(AdminAuditLog.objects.get(action="order_confirm").ip_address, "203.0.113.9")

    def test_reconciliation_view_is_audited(self):
        r = self.api.get("/api/v1/payments/admin/finance/reconciliation/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(AdminAuditLog.objects.filter(action="reconciliation_view").count(), 1)


class TimelineTest(Base):
    def test_timeline_has_four_ids_and_no_payload(self):
        o = self.order()
        o.provider_reference = "gw-1"
        o.save()
        Transaction.objects.create(order=o, provider="manual", provider_txn_id="tx-1", status="succeeded",
                                   amount=o.amount, currency="EGP")
        WebhookEvent.objects.create(provider="stripe", event_id="evt-1", signature_valid=True, order=o)
        r = self.api.get(f"/api/v1/payments/admin/finance/orders/{o.id}/timeline/")
        self.assertEqual(r.status_code, 200, r.content)
        body = r.json()
        self.assertEqual(body["order"]["gateway_reference"], "gw-1")
        self.assertEqual(body["order"]["transaction_ids"], ["tx-1"])
        self.assertEqual(body["webhooks"][0]["event_id"], "evt-1")
        self.assertNotIn("payload", body["webhooks"][0])
        kinds = [e["kind"] for e in body["timeline"]]
        self.assertEqual(kinds[0], "order_created")
        self.assertIn("transaction", kinds)

    def test_timeline_denies_normal_user_and_404(self):
        o = self.order()
        c = APIClient()
        c.force_authenticate(user=self.buyer)
        self.assertIn(c.get(f"/api/v1/payments/admin/finance/orders/{o.id}/timeline/").status_code, (401, 403))
        self.assertEqual(self.api.get("/api/v1/payments/admin/finance/orders/999999/timeline/").status_code, 404)

    def test_filters(self):
        a = self.order()
        a.provider_reference = "gw-abc"
        a.save()
        b = self.order()
        Transaction.objects.create(order=b, provider="manual", provider_txn_id="tx-zzz", status="succeeded",
                                   amount=b.amount, currency="EGP")
        url = "/api/v1/payments/admin/finance/transactions/"

        def ids(q):
            res = self.api.get(url + q).json()
            res = res["results"] if isinstance(res, dict) else res
            return {x["id"] for x in res}

        self.assertEqual(ids("?gateway_ref=abc"), {a.id})
        self.assertEqual(ids("?transaction_id=tx-zzz"), {b.id})
        self.assertEqual(ids(f"?course={self.course.id}"), {a.id, b.id})
        self.assertEqual(ids("?course=x"), set())
        self.assertEqual(ids("?date_from=not-a-date"), {a.id, b.id})

    def test_timeline_query_count_is_flat(self):
        o = self.order()
        for i in range(5):
            Transaction.objects.create(order=o, provider="manual", provider_txn_id=f"t{i}", status="succeeded",
                                       amount=o.amount, currency="EGP")
        with self.assertNumQueries(6):
            self.api.get(f"/api/v1/payments/admin/finance/orders/{o.id}/timeline/")


@override_settings(DEBUG=True, PAYMENTS_ENABLED=True, PAYMENTS_ENV="sandbox")
class SandboxFakeTest(Base):
    def _post(self, payload, signature=None):
        raw = json.dumps(payload).encode()
        sig = SandboxFakeGateway.sign(raw) if signature is None else signature
        return APIClient().post("/api/v1/payments/webhook/sandbox_fake/", raw,
                                content_type="application/json", HTTP_X_SANDBOX_SIGNATURE=sig)

    def test_happy_path_and_duplicate(self):
        o = self.order("sandbox_fake")
        r = self._post({"event_id": "e1", "order_id": o.id})
        self.assertEqual(r.status_code, 200, r.content)
        o.refresh_from_db()
        self.assertEqual(o.status, "paid")
        r2 = self._post({"event_id": "e1", "order_id": o.id})
        self.assertEqual(r2.status_code, 200)
        self.assertIn("Duplicate", r2.json()["detail"])
        self.assertEqual(Transaction.objects.filter(order=o).count(), 1)

    def test_bad_signature_is_400_and_writes_nothing(self):
        o = self.order("sandbox_fake")
        r = self._post({"event_id": "e2", "order_id": o.id}, signature="bad")
        self.assertEqual(r.status_code, 400)
        self.assertEqual(WebhookEvent.objects.count(), 0)

    def test_refused_when_debug_off(self):
        with override_settings(DEBUG=False):
            self.assertNotIn("sandbox_fake", available_providers())
            with self.assertRaises(UnknownProviderError):
                get_gateway("sandbox_fake")

    def test_refused_when_env_empty_even_with_debug(self):
        with override_settings(PAYMENTS_ENV=""):
            self.assertNotIn("sandbox_fake", available_providers())
            with self.assertRaises(UnknownProviderError):
                get_gateway("sandbox_fake")

    def test_refused_when_production_env(self):
        with override_settings(PAYMENTS_ENV="production"):
            with self.assertRaises(UnknownProviderError):
                get_gateway("sandbox_fake")

    @override_settings(PAYMENTS_ENABLED=False)
    def test_still_blocked_while_payments_off(self):
        r = self._post({"event_id": "e3", "order_id": 1})
        self.assertEqual(r.status_code, 503)
