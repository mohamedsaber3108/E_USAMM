"""
T-31: promotion apply only validates; one atomic redemption per paid order.

Concurrency note: the test database is SQLite, which serialises writers, so a
true parallel race cannot be shown here. What these tests prove on SQLite:
  - many orders created BEFORE any is paid (so every in-memory view is stale)
    still give exactly max_uses counted uses (the conditional UPDATE decides,
    not a value read earlier);
  - the order row lock + the unique (user, promotion) key reject a repeat.
A real parallel run needs PostgreSQL (staging).
"""
from datetime import timedelta
from decimal import Decimal
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from api.bundles.models import BundlePromotion, PromotionRedemption
from api.bundles.redemption import PromotionRefused
from api.bundles.throttles import PromotionApplyThrottle
from api.courses.models import Course, CourseCategory, CourseEnrollment
from api.payments.models import Order, Refund

User = get_user_model()


@mock.patch("api.payments.pricing.enforce_price_points", new=lambda: True)
class PromoRedemptionTests(TestCase):
    def setUp(self):
        cache.clear()
        self.instructor = User.objects.create_user(
            email="inst@test.com", password="pw12345!", first_name="In", last_name="St"
        )
        self.category = CourseCategory.objects.create(name="Cat", slug="cat")
        self.course = Course.objects.create(
            title="C", slug="c", description="d", category=self.category,
            instructor=self.instructor, status="published", duration_hours=5,
            pricing_type="one_time", price=Decimal("1000.00"), currency="EGP",
        )
        now = timezone.now()
        self.promo = BundlePromotion.objects.create(
            name="Ten", promotion_type="percentage", discount_value=Decimal("10"),
            start_date=now - timedelta(days=1), end_date=now + timedelta(days=1),
            max_uses=1, code="TEN",
        )

    def _user(self, n):
        return User.objects.create_user(
            email=f"u{n}@test.com", password="pw12345!", first_name="U", last_name=str(n)
        )

    def _order(self, user, promo=None, amount="900.00"):
        meta = {"promotion_id": promo.pk} if promo else {}
        return Order.objects.create(
            user=user, item_type="course", course=self.course, amount=Decimal(amount),
            currency="EGP", provider="manual", status="pending", metadata=meta,
        )

    def _uses(self):
        self.promo.refresh_from_db()
        return self.promo.uses_count

    # 1. apply never counts
    def test_50_anonymous_apply_calls_leave_count_zero(self):
        api = APIClient()
        for _ in range(50):
            api.post(f"/api/v1/bundles/promotions/{self.promo.pk}/apply/")
        self.assertEqual(self._uses(), 0)

    def test_apply_answer_is_the_same_for_unknown_expired_and_used_up(self):
        now = timezone.now()
        expired = BundlePromotion.objects.create(
            name="Old", start_date=now - timedelta(days=3), end_date=now - timedelta(days=1),
            code="OLD",
        )
        used_up = BundlePromotion.objects.create(
            name="Full", start_date=now - timedelta(days=1), end_date=now + timedelta(days=1),
            max_uses=1, uses_count=1, code="FULL",
        )
        api = APIClient()
        answers = []
        for pk in (999999, expired.pk, used_up.pk):
            r = api.post(f"/api/v1/bundles/promotions/{pk}/apply/")
            answers.append((r.status_code, r.json()))
        self.assertEqual(len({str(a) for a in answers}), 1)
        self.assertEqual(answers[0][0], 400)

    def test_apply_has_its_own_throttle(self):
        api = APIClient()
        with mock.patch.object(PromotionApplyThrottle, "THROTTLE_RATES", {"promo_apply": "3/hour"}):
            codes = [
                api.post(f"/api/v1/bundles/promotions/{self.promo.pk}/apply/").status_code
                for _ in range(5)
            ]
        self.assertEqual(codes[3:], [429, 429])
        self.assertEqual(self._uses(), 0)

    # 2. unpaid / failed orders count 0
    def test_unpaid_and_failed_order_count_zero(self):
        user = self._user(1)
        order = self._order(user, self.promo)
        order.status = "failed"
        order.save()
        self.assertEqual(self._uses(), 0)
        self.assertFalse(PromotionRedemption.objects.exists())

    # 3. max_uses=1 with many orders created first (stale views), all paid
    def test_many_orders_against_max_uses_one_count_once(self):
        orders = [self._order(self._user(i), self.promo) for i in range(50)]
        paid, refused = 0, 0
        for order in orders:
            try:
                order.mark_paid()
                paid += 1
            except PromotionRefused as e:
                refused += 1
                self.assertIn("used up", str(e))
        self.assertEqual((paid, refused), (1, 49))
        self.assertEqual(self._uses(), 1)
        self.assertEqual(PromotionRedemption.objects.count(), 1)
        # Refused orders are failed, not paid, and grant nothing.
        self.assertEqual(Order.objects.filter(status="failed").count(), 49)
        self.assertEqual(Order.objects.filter(status="failed", entitlement_granted=True).count(), 0)

    def test_mark_paid_twice_counts_once(self):
        order = self._order(self._user(1), self.promo)
        order.mark_paid()
        order.mark_paid()
        self.assertEqual(self._uses(), 1)

    # 4. refund reverses
    def test_full_refund_reverses_count_and_marks_redemption(self):
        order = self._order(self._user(1), self.promo)
        order.mark_paid()
        self.assertEqual(self._uses(), 1)
        refund = Refund.objects.create(order=order, amount_minor=order.amount_minor, status="approved")
        refund.mark_completed()
        self.assertEqual(self._uses(), 0)
        redemption = PromotionRedemption.objects.get(order=order)
        self.assertTrue(redemption.reversed)
        self.assertIsNotNone(redemption.reversed_at)
        # Reversing twice does not go below zero.
        refund.mark_completed()
        self.assertEqual(self._uses(), 0)

    def test_partial_refund_keeps_the_count(self):
        order = self._order(self._user(1), self.promo)
        order.mark_paid()
        Refund.objects.create(order=order, amount_minor=100, status="approved").mark_completed()
        self.assertEqual(self._uses(), 1)

    # 5. same user, same code, second order refused
    def test_second_order_by_same_user_with_same_code_is_refused(self):
        self.promo.max_uses = 10
        self.promo.save()
        user = self._user(1)
        self._order(user, self.promo).mark_paid()
        second = self._order(user, self.promo)
        with self.assertRaises(PromotionRefused):
            second.mark_paid()
        second.refresh_from_db()
        self.assertEqual(second.status, "failed")
        self.assertEqual(self._uses(), 1)

    def test_checkout_refuses_a_code_the_user_already_used(self):
        self.promo.max_uses = 10
        self.promo.save()
        user = self._user(1)
        self._order(user, self.promo).mark_paid()
        # Paying enrolled the user; remove it so checkout reaches the promo check.
        CourseEnrollment.objects.filter(user=user).delete()
        api = APIClient()
        api.force_authenticate(user=user)
        r = api.post("/api/v1/payments/checkout/", {
            "item_type": "course", "item_id": self.course.pk, "promo_code": "TEN",
        }, format="json")
        self.assertEqual(r.status_code, 400)

    # order path: price, floor, no count at checkout
    def test_checkout_prices_with_code_but_does_not_count(self):
        user = self._user(1)
        api = APIClient()
        api.force_authenticate(user=user)
        r = api.post("/api/v1/payments/checkout/", {
            "item_type": "course", "item_id": self.course.pk, "promo_code": "TEN",
        }, format="json")
        self.assertIn(r.status_code, (201, 501), r.content)
        order = Order.objects.get(user=user)
        self.assertEqual(order.amount, Decimal("900"))
        self.assertEqual(order.metadata["promotion_id"], self.promo.pk)
        self.assertEqual(self._uses(), 0)

    def test_unknown_code_at_checkout_is_refused(self):
        api = APIClient()
        api.force_authenticate(user=self._user(1))
        r = api.post("/api/v1/payments/checkout/", {
            "item_type": "course", "item_id": self.course.pk, "promo_code": "NOPE",
        }, format="json")
        self.assertEqual(r.status_code, 400)
        self.assertFalse(Order.objects.exists())

    def test_cost_floor_holds_for_a_big_discount(self):
        from api.bundles.redemption import quote
        self.promo.discount_value = Decimal("100")
        self.promo.save()
        _, price = quote(self._user(1), "TEN", Decimal("1000"), "EGP")
        self.assertGreater(price, 0)

    def test_confirm_returns_409_when_code_used_up(self):
        staff = User.objects.create_user(
            email="staff@test.com", password="pw12345!", first_name="S", last_name="T",
            is_staff=True,
        )
        first = self._order(self._user(1), self.promo)
        second = self._order(self._user(2), self.promo)
        first.mark_paid()
        api = APIClient()
        api.force_authenticate(user=staff)
        r = api.post(f"/api/v1/payments/orders/{second.pk}/confirm/", {"reason": "test confirm"}, format="json")
        self.assertEqual(r.status_code, 409)
        second.refresh_from_db()
        self.assertEqual(second.status, "failed")
        # F3: no succeeded Transaction is left for the refused order.
        self.assertFalse(second.transactions.filter(status="succeeded").exists())
        self.assertEqual(second.transactions.filter(status="failed").count(), 1)
        # F1: one pending Refund for the full amount.
        refunds = Refund.objects.filter(order=second)
        self.assertEqual(refunds.count(), 1)
        self.assertEqual(refunds[0].status, "requested")
        self.assertEqual(refunds[0].amount_minor, second.amount_minor)

    def test_webhook_refused_order_gets_one_pending_full_refund(self):
        from api.payments.models import Transaction
        first = self._order(self._user(1), self.promo)
        second = self._order(self._user(2), self.promo)
        first.mark_paid()
        Transaction.objects.create(
            order=second, provider="stripe", provider_txn_id="t1", status="succeeded",
            amount=second.amount, currency="EGP",
        )
        with self.assertLogs("api.payments.models", level="ERROR"):
            with self.assertRaises(PromotionRefused):
                second.mark_paid()
        with self.assertRaises(PromotionRefused):  # repeated delivery
            second.mark_paid()
        refunds = Refund.objects.filter(order=second)
        self.assertEqual(refunds.count(), 1)
        self.assertEqual(refunds[0].status, "requested")
        self.assertEqual(refunds[0].amount_minor, 90000)
        self.assertFalse(second.transactions.filter(status="succeeded").exists())

    def test_refund_create_failure_rolls_back_refusal_state(self):
        from api.payments.models import Transaction
        first = self._order(self._user(1), self.promo)
        second = self._order(self._user(2), self.promo)
        first.mark_paid()
        Transaction.objects.create(
            order=second, provider="stripe", provider_txn_id="t2", status="succeeded",
            amount=second.amount, currency="EGP",
        )
        with mock.patch.object(Refund.objects, "get_or_create", side_effect=RuntimeError("db down")):
            with self.assertRaises(RuntimeError):
                second.mark_paid()
        # Neither half was saved: order and transaction are unchanged, no Refund.
        second.refresh_from_db()
        self.assertEqual(second.status, "pending")
        self.assertNotIn("refused_reason", second.metadata)
        self.assertTrue(second.transactions.filter(status="succeeded").exists())
        self.assertFalse(Refund.objects.filter(order=second).exists())

    def test_existing_refund_is_reused_no_second_refund(self):
        first = self._order(self._user(1), self.promo)
        second = self._order(self._user(2), self.promo)
        first.mark_paid()
        existing = Refund.objects.create(
            order=second, reason="promotion_refused", amount_minor=90000, status="approved",
        )
        with self.assertRaises(PromotionRefused):
            second.mark_paid()
        refunds = Refund.objects.filter(order=second, reason="promotion_refused")
        self.assertEqual(refunds.count(), 1)
        self.assertEqual(refunds[0].pk, existing.pk)
        self.assertEqual(refunds[0].status, "approved")  # not reset to requested

    def test_refused_order_refund_is_eligible_and_balances_ledger(self):
        from api.payments.ledger import LedgerService
        first = self._order(self._user(1), self.promo)
        second = self._order(self._user(2), self.promo)
        first.mark_paid()
        with self.assertRaises(PromotionRefused):
            second.mark_paid()
        refund = Refund.objects.get(order=second)
        self.assertEqual(refund.is_eligible(), (True, ""))
        # Same order, any other reason: still not refundable while failed.
        other = Refund(order=second, reason="other", amount_minor=100)
        self.assertFalse(other.is_eligible()[0])
        cash_before = LedgerService.balance("cash")
        refund.mark_completed()
        # Payment posted then refunded: cash for this order nets to zero.
        self.assertEqual(LedgerService.balance("cash"), cash_before)
        refund.mark_completed()  # second call changes nothing
        self.assertEqual(LedgerService.balance("cash"), cash_before)
        second.refresh_from_db()
        self.assertEqual(second.status, "refunded")

    def test_admin_confirm_action_shows_error_and_does_not_crash(self):
        from django.contrib.admin.sites import site
        from django.contrib.messages.storage.fallback import FallbackStorage
        from django.test import RequestFactory
        first = self._order(self._user(1), self.promo)
        second = self._order(self._user(2), self.promo)
        first.mark_paid()
        request = RequestFactory().post("/django-admin/")
        request.session = {}
        request._messages = FallbackStorage(request)
        model_admin = site._registry[Order]
        model_admin.confirm_payment(request, Order.objects.filter(pk=second.pk))
        msgs = [(m.level_tag, str(m)) for m in request._messages]
        self.assertTrue(any(tag == "error" for tag, _ in msgs), msgs)
        second.refresh_from_db()
        self.assertEqual(second.status, "failed")
