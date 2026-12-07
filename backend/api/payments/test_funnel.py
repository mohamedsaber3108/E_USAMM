"""P07-S2-T14: payment funnel events, kill switch ON and OFF, report, permissions."""
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from api.courses.models import Course, CourseCategory
from api.payments.models import Order, PaymentFunnelEvent

User = get_user_model()
EVENT = "/api/v1/payments/funnel/"
REPORT = "/api/v1/payments/admin/finance/funnel/"
CHECKOUT = "/api/v1/payments/checkout/"


class _Base(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="f@t.com", password="pw12345!", first_name="F", last_name="T")
        self.root = User.objects.create_superuser(
            email="froot@t.com", password="pw12345!", first_name="R", last_name="T")
        cat, _ = CourseCategory.objects.get_or_create(name="F", slug="f")
        self.course = Course.objects.create(
            title="F", slug="fn-1", description="d", category=cat, instructor=self.root,
            status="published", duration_hours=1, currency="EGP", pricing_type="one_time",
            price=Decimal("100.00"))
        self.api = APIClient()
        self.api.force_authenticate(self.user)

    def order(self):
        return Order.objects.create(
            user=self.user, item_type="course", course=self.course, amount=Decimal("100.00"),
            currency="EGP", provider="manual", status="pending")

    def stages(self):
        return list(PaymentFunnelEvent.objects.order_by("id").values_list("stage", flat=True))


@override_settings(PAYMENT_FUNNEL_ENABLED=True, RECEIPTS_ENABLED=True)
class FunnelOnTest(_Base):
    def test_checkout_paid_and_receipt_write_one_event_each(self):
        res = self.api.post(CHECKOUT, {"item_type": "course", "item_id": self.course.pk, "provider": "manual"}, format="json")
        self.assertEqual(res.status_code, 201, res.content)
        order = Order.objects.get(user=self.user)
        order.mark_paid(provider_reference="x")
        order.mark_paid(provider_reference="x")  # a repeated delivery adds nothing
        self.assertEqual(self.stages(), ["checkout_started", "order_paid", "receipt_issued"])
        paid = PaymentFunnelEvent.objects.get(stage="order_paid")
        self.assertEqual((paid.amount_minor, paid.currency, paid.item_type), (10000, "EGP", "course"))

    def test_pricing_viewed_is_deduped_for_an_hour(self):
        body = {"stage": "pricing_viewed", "item_type": "course", "item_id": self.course.pk}
        self.assertEqual(self.api.post(EVENT, body, format="json").status_code, 204)
        self.assertEqual(self.api.post(EVENT, body, format="json").status_code, 204)
        self.assertEqual(self.stages(), ["pricing_viewed"])

    def test_client_cannot_report_server_stages(self):
        for stage in ("order_paid", "receipt_issued", "checkout_started"):
            res = self.api.post(EVENT, {"stage": stage, "item_type": "course", "item_id": 1}, format="json")
            self.assertEqual(res.status_code, 400)
        self.assertEqual(PaymentFunnelEvent.objects.count(), 0)

    def test_anonymous_is_refused(self):
        self.api.force_authenticate(None)
        res = self.api.post(EVENT, {"stage": "pricing_viewed", "item_type": "course", "item_id": 1}, format="json")
        self.assertIn(res.status_code, (401, 403))

    def test_a_failure_never_blocks_payment(self):
        from unittest import mock
        order = self.order()
        with mock.patch("api.payments.funnel.PaymentFunnelEvent.objects.create", side_effect=RuntimeError("db")):
            order.mark_paid(provider_reference="y")
        order.refresh_from_db()
        self.assertEqual(order.status, "paid")

    def test_events_cannot_be_edited(self):
        order = self.order()
        order.mark_paid(provider_reference="z")
        ev = PaymentFunnelEvent.objects.first()
        ev.amount_minor = 1
        with self.assertRaises(ValueError):
            ev.save()

    def test_report_counts_people_and_share_of_previous_step(self):
        other = User.objects.create_user(email="g@t.com", password="pw12345!", first_name="G", last_name="T")
        for u in (self.user, other):
            PaymentFunnelEvent.objects.create(stage="pricing_viewed", user=u, item_type="course", item_id="1")
        PaymentFunnelEvent.objects.create(stage="checkout_started", user=self.user, item_type="course", item_id="1")
        self.api.force_authenticate(self.root)
        body = self.api.get(REPORT).json()
        by = {s["stage"]: s for s in body["stages"]}
        self.assertEqual(by["pricing_viewed"]["people"], 2)
        self.assertEqual(by["pricing_viewed"]["of_previous_pct"], None)
        self.assertEqual(by["checkout_started"]["of_previous_pct"], 50.0)
        self.assertEqual(by["order_paid"]["of_previous_pct"], 0.0)
        self.assertEqual(by["promo_applied"]["of_previous_pct"], None)

    def test_report_needs_the_finance_permission(self):
        self.assertEqual(self.api.get(REPORT).status_code, 403)


@override_settings(PAYMENT_FUNNEL_ENABLED=False, RECEIPTS_ENABLED=True)
class FunnelOffTest(_Base):
    def test_nothing_is_recorded_and_routes_are_404(self):
        order = self.order()
        order.mark_paid(provider_reference="o")
        self.assertEqual(PaymentFunnelEvent.objects.count(), 0)
        body = {"stage": "pricing_viewed", "item_type": "course", "item_id": self.course.pk}
        self.assertEqual(self.api.post(EVENT, body, format="json").status_code, 404)
        self.api.force_authenticate(self.root)
        self.assertEqual(self.api.get(REPORT).status_code, 404)
