"""P07 T11: pending order expiry job, price lock, re-quote, and the metadata-order low."""
from datetime import datetime, timedelta, timezone as dt_tz
from decimal import Decimal
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from api.bundles.models import Bundle
from api.courses.models import Course, CourseCategory
from api.payments import jobs
from api.payments.jobs import expire_pending_orders, requote
from api.payments.models import Order
from api.payments.promo import PromoQuote

User = get_user_model()
URL = "/api/v1/payments/checkout/"
T0 = datetime(2026, 1, 1, 12, 0, 0, tzinfo=dt_tz.utc)  # frozen "now"


def _at(minutes_ago):
    return T0 - timedelta(minutes=minutes_ago)


@override_settings(ORDER_EXPIRY_ENABLED=True, ORDER_EXPIRY_MINUTES=30)
class ExpiryJobTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="exp@test.com", password="pw12345!", first_name="E", last_name="X")
        self.admin = User.objects.create_superuser(
            email="expadmin@test.com", password="pw12345!", first_name="A", last_name="D")
        cat = CourseCategory.objects.create(name="Exp", slug="exp")
        self.course = Course.objects.create(
            title="C", slug="exp-c", description="d", category=cat, instructor=self.admin,
            status="published", duration_hours=1, currency="EGP",
            pricing_type="one_time", price=Decimal("200.00"))

    def _order(self, minutes_ago, status="pending", locked=None):
        o = Order.objects.create(
            user=self.user, item_type="course", course=self.course,
            amount=Decimal("200.00"), currency="EGP", provider="manual",
            status=status, price_locked_until=locked)
        Order.objects.filter(pk=o.pk).update(created_at=_at(minutes_ago))
        return o

    def _status(self, o):
        o.refresh_from_db()
        return o.status

    def test_pending_order_expires_after_n_minutes(self):
        old = self._order(31)
        self.assertEqual(expire_pending_orders(now=T0), 1)
        self.assertEqual(self._status(old), "expired")

    def test_boundary_and_fresh_orders(self):
        exact = self._order(30)      # exactly N minutes: expires
        just = self._order(29)       # one minute short: stays
        fresh = self._order(0)
        expire_pending_orders(now=T0)
        self.assertEqual(self._status(exact), "expired")
        self.assertEqual(self._status(just), "pending")
        self.assertEqual(self._status(fresh), "pending")

    def test_price_lock_wins_over_created_at(self):
        # Old order, but its lock is still open: not expired. Lock over: expired.
        open_lock = self._order(120, locked=T0 + timedelta(minutes=1))
        shut_lock = self._order(1, locked=T0 - timedelta(seconds=1))
        expire_pending_orders(now=T0)
        self.assertEqual(self._status(open_lock), "pending")
        self.assertEqual(self._status(shut_lock), "expired")

    def test_other_statuses_never_touched(self):
        others = {s: self._order(500, status=s) for s in (
            "paid", "failed", "refunded", "partially_refunded", "cancelled",
            "processing", "created", "authorized", "disputed")}
        self.assertEqual(expire_pending_orders(now=T0), 0)
        for s, o in others.items():
            self.assertEqual(self._status(o), s)

    def test_second_run_is_idempotent(self):
        o = self._order(60)
        self.assertEqual(expire_pending_orders(now=T0), 1)
        o.refresh_from_db()
        stamp = o.updated_at
        self.assertEqual(expire_pending_orders(now=T0), 0)
        o.refresh_from_db()
        self.assertEqual(o.status, "expired")
        self.assertEqual(o.updated_at, stamp)

    def test_order_paid_after_query_is_not_expired(self):
        o = self._order(60)
        real = Order.objects.select_for_update

        def pay_then_lock():
            Order.objects.filter(pk=o.pk).update(status="paid")
            return real()

        with mock.patch.object(type(Order.objects), "select_for_update", side_effect=pay_then_lock):
            self.assertEqual(expire_pending_orders(now=T0), 0)
        self.assertEqual(self._status(o), "paid")

    def test_uses_frozen_clock_when_now_not_given(self):
        o = self._order(31)
        with mock.patch.object(jobs.timezone, "now", return_value=T0):
            self.assertEqual(expire_pending_orders(), 1)
        self.assertEqual(self._status(o), "expired")

    @override_settings(ORDER_EXPIRY_ENABLED=False)
    def test_flag_off_is_a_noop(self):
        o = self._order(500)
        self.assertEqual(expire_pending_orders(now=T0), 0)
        self.assertEqual(self._status(o), "pending")
        self.assertIsNone(jobs.lock_until(T0))

    def test_lock_until_uses_setting(self):
        self.assertEqual(jobs.lock_until(T0), T0 + timedelta(minutes=30))
        with override_settings(ORDER_EXPIRY_MINUTES=5):
            self.assertEqual(jobs.lock_until(T0), T0 + timedelta(minutes=5))

    def test_requote_uses_current_price(self):
        o = self._order(60)
        self.assertEqual(requote(o), Decimal("200.00"))
        Course.objects.filter(pk=self.course.pk).update(price=Decimal("250.00"))
        o.refresh_from_db()
        self.assertEqual(requote(o), Decimal("250.00"))
        # An unpublished course is no longer for sale.
        Course.objects.filter(pk=self.course.pk).update(status="draft")
        o = Order.objects.get(pk=o.pk)
        self.assertIsNone(requote(o))

    def test_requote_rounds_with_money_helper(self):
        Course.objects.filter(pk=self.course.pk).update(price=Decimal("199.995"))
        o = Order.objects.get(pk=self._order(60).pk)
        self.assertEqual(requote(o), Decimal("200.00"))  # HALF_UP to 2 places

    def test_payment_on_expired_order_grants_nothing_and_queues_refund(self):
        from api.core.models import AdminAuditLog
        from api.payments.models import Refund
        o = self._order(60, status="expired")
        o.mark_paid(provider_reference="prov-1")
        o.refresh_from_db()
        self.assertEqual(o.status, "expired")
        self.assertFalse(o.entitlement_granted)
        self.assertIn("paid_after_expiry", o.metadata)
        refund = Refund.objects.get(order=o)
        self.assertEqual(refund.reason, "paid_after_expiry")
        self.assertEqual(refund.status, "requested")
        self.assertEqual(refund.amount_minor, o.amount_minor)
        self.assertEqual(AdminAuditLog.objects.filter(
            action="paid_after_expiry", object_id=str(o.pk)).count(), 1)
        # Second delivery: nothing new.
        o.mark_paid(provider_reference="prov-1")
        self.assertEqual(Refund.objects.filter(order=o).count(), 1)
        self.assertEqual(AdminAuditLog.objects.filter(action="paid_after_expiry").count(), 1)

    def test_expired_status_is_a_model_choice(self):
        from api.payments.models import ORDER_STATUS_CHOICES
        self.assertIn("expired", dict(ORDER_STATUS_CHOICES))

    def test_requote_item_gone(self):
        o = self._order(60)
        Order.objects.filter(pk=o.pk).update(course=None)
        self.assertIsNone(requote(Order.objects.get(pk=o.pk)))

    def test_checkout_sets_lock_and_replay_requotes_after_expiry(self):
        api = APIClient()
        api.force_authenticate(user=self.user)
        body = {"item_type": "course", "item_id": self.course.pk, "provider": "manual"}
        first = api.post(URL, body, format="json", HTTP_IDEMPOTENCY_KEY="k1")
        self.assertEqual(first.status_code, 201, first.content)
        order = Order.objects.get()
        self.assertIsNotNone(order.price_locked_until)
        # Same key before expiry: replay of the same order.
        again = api.post(URL, body, format="json", HTTP_IDEMPOTENCY_KEY="k1")
        self.assertTrue(again.json().get("idempotent_replay"))
        # Expire it, change the price, same key: a NEW order at the new price.
        Order.objects.filter(pk=order.pk).update(status="expired")
        Course.objects.filter(pk=self.course.pk).update(price=Decimal("250.00"))
        third = api.post(URL, body, format="json", HTTP_IDEMPOTENCY_KEY="k1")
        self.assertEqual(third.status_code, 201, third.content)
        self.assertEqual(Order.objects.count(), 2)
        new = Order.objects.exclude(pk=order.pk).get()
        self.assertEqual(new.amount, Decimal("250.00"))

    @override_settings(ORDER_EXPIRY_ENABLED=False)
    def test_checkout_flag_off_sets_no_lock(self):
        api = APIClient()
        api.force_authenticate(user=self.user)
        resp = api.post(URL, {"item_type": "course", "item_id": self.course.pk,
                              "provider": "manual"}, format="json")
        self.assertEqual(resp.status_code, 201, resp.content)
        self.assertIsNone(Order.objects.get().price_locked_until)


@override_settings(ORDER_BUNDLE_V2_ENABLED=True, PROMO_ENGINE_V2=True)
class MetadataSnapshotLastTest(TestCase):
    """PR 199 low: a promo metadata key must never overwrite bundle_v2_course_ids."""

    def test_promo_cannot_overwrite_snapshot(self):
        admin = User.objects.create_superuser(
            email="mdadmin@test.com", password="pw12345!", first_name="A", last_name="D")
        buyer = User.objects.create_user(
            email="mdbuyer@test.com", password="pw12345!", first_name="B", last_name="Y")
        cat = CourseCategory.objects.create(name="MD", slug="md")
        c1 = Course.objects.create(
            title="M1", slug="md-c1", description="d", category=cat, instructor=admin,
            status="published", duration_hours=1, currency="EGP",
            pricing_type="one_time", price=Decimal("200.00"))
        bundle = Bundle.objects.bulk_create([Bundle(
            name="MB", slug="md-b", description="d", price=Decimal("300.00"))])[0]
        bundle.courses.set([c1])
        evil = PromoQuote(engine="v2", price=Decimal("100.00"), metadata={
            "bundle_v2_course_ids": [999999], "promo_code_id": 7})
        api = APIClient()
        api.force_authenticate(user=buyer)
        with mock.patch("api.payments.promo.quote", return_value=evil):
            resp = api.post(URL, {"item_type": "bundle_v2", "item_id": bundle.pk,
                                  "provider": "manual", "promo_code": "X"}, format="json")
        self.assertEqual(resp.status_code, 201, resp.content)
        order = Order.objects.get()
        self.assertEqual(order.metadata["bundle_v2_course_ids"], [c1.pk])
        self.assertEqual(order.metadata["promo_code_id"], 7)
