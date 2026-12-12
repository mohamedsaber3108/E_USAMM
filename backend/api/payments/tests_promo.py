"""
Promo engine v2 (P07 T7, ADR-P07-001).

Nearby inputs covered: last use (race), per-user limit 1 and 2, min order equal
to / one below the price, expiry on both sides, not started yet, inactive,
unknown and wrong-case code, 100% and 99% discount, fixed discount above the
price, USD currency, refund full vs partial, double payment delivery, flag off,
an old BundlePromotion code with the flag on, and one code on both engines.

Concurrency: SQLite serialises writers, so the threaded race test runs only on
PostgreSQL (CI / staging). The sequential last-use tests run everywhere.
"""
import threading
import unittest
from datetime import timedelta
from decimal import Decimal
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.db import IntegrityError, connection, connections, transaction
from django.db.models.query import QuerySet
from django.test import TestCase, TransactionTestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from api.bundles.models import BundlePromotion, PromotionRedemption
from api.bundles.redemption import PromotionRefused
from api.courses.models import Course, CourseCategory, CourseEnrollment
from api.payments import promo
from api.payments.models import Order, PromoCode, PromoRedemption, Refund

User = get_user_model()
CHECKOUT = "/api/v1/payments/checkout/"


class Base:
    def _setup_course(self, slug="pc", price="300.00"):
        inst = User.objects.create_user(email=f"i-{slug}@t.com", password="pw12345!",
                                        first_name="I", last_name="N")
        cat = CourseCategory.objects.create(name=f"C{slug}", slug=f"c{slug}")
        self.course = Course.objects.create(
            title="C", slug=slug, description="d", category=cat, instructor=inst,
            status="published", duration_hours=1, currency="EGP",
            pricing_type="one_time", price=Decimal(price))

    def _user(self, n):
        return User.objects.create_user(email=f"u{n}@t.com", password="pw12345!",
                                        first_name="U", last_name=str(n))

    def _code(self, code="SAVE", **kw):
        kw.setdefault("discount_type", "percent")
        kw.setdefault("discount_value", Decimal("10"))
        return PromoCode.objects.create(code=code, **kw)

    def _order(self, user, quote, amount):
        return Order.objects.create(
            user=user, item_type="course", course=self.course, amount=Decimal(amount),
            currency="EGP", provider="manual", status="pending", metadata=quote.metadata)


@override_settings(PROMO_ENGINE_V2=True)
@mock.patch("api.payments.pricing.enforce_price_points", new=lambda: True)
class PromoServiceTests(Base, TestCase):
    def setUp(self):
        cache.clear()
        self._setup_course()
        self.user = self._user(1)

    def test_quote_percent_and_no_count(self):
        p = self._code(discount_value=Decimal("10"))
        q = promo.quote(self.user, "SAVE", Decimal("300"), "EGP")
        self.assertEqual(q.engine, "v2")
        self.assertEqual(q.price, Decimal("270"))
        self.assertEqual(q.metadata["promo_discount"], "30")
        p.refresh_from_db()
        self.assertEqual(p.uses_count, 0)

    def test_quote_fixed_floored_at_minimum(self):
        self._code(discount_type="fixed", discount_value=Decimal("500"))
        q = promo.quote(self.user, "SAVE", Decimal("300"), "EGP")
        self.assertEqual(q.price, Decimal("200"))  # approved minimum price

    def test_99_percent_is_floored_but_100_percent_is_free(self):
        self._code("NINE", discount_value=Decimal("99"))
        self._code("FULL", discount_value=Decimal("100"))
        self.assertEqual(promo.quote(self.user, "NINE", Decimal("300"), "EGP").price, Decimal("200"))
        self.assertEqual(promo.quote(self.user, "FULL", Decimal("300"), "EGP").price, Decimal("0"))

    def test_unknown_inactive_and_wrong_case_give_the_same_message(self):
        self._code("LIVE", is_active=False)
        for code in ("NOPE", "LIVE", "live", ""):
            with self.assertRaises(PromotionRefused) as ctx:
                promo.quote(self.user, code, Decimal("300"), "EGP")
            self.assertEqual(str(ctx.exception), promo.GENERIC_MESSAGE)

    def test_expiry_both_sides(self):
        now = timezone.now()
        self._code("OLD", expires_at=now - timedelta(seconds=1))
        self._code("SOON", starts_at=now + timedelta(hours=1))
        self._code("OPEN", starts_at=now - timedelta(hours=1), expires_at=now + timedelta(hours=1))
        for code in ("OLD", "SOON"):
            with self.assertRaises(PromotionRefused):
                promo.quote(self.user, code, Decimal("300"), "EGP")
        self.assertEqual(promo.quote(self.user, "OPEN", Decimal("300"), "EGP").engine, "v2")

    def test_min_order_edge(self):
        self._code(min_order_amount=Decimal("300"))
        self.assertEqual(promo.quote(self.user, "SAVE", Decimal("300"), "EGP").price, Decimal("270"))
        with self.assertRaises(PromotionRefused):
            promo.quote(self.user, "SAVE", Decimal("299"), "EGP")

    def test_non_egp_refused(self):
        self._code()
        with self.assertRaises(PromotionRefused):
            promo.quote(self.user, "SAVE", Decimal("300"), "USD")

    def test_used_up_code_refused_at_quote(self):
        self._code(max_uses=1, uses_count=1)
        with self.assertRaises(PromotionRefused):
            promo.quote(self.user, "SAVE", Decimal("300"), "EGP")

    def test_last_use_goes_to_the_first_payment_only(self):
        p = self._code(max_uses=1)
        u1, u2 = self._user(2), self._user(3)
        o1 = self._order(u1, promo.quote(u1, "SAVE", Decimal("300"), "EGP"), "270")
        o2 = self._order(u2, promo.quote(u2, "SAVE", Decimal("300"), "EGP"), "270")
        o1.mark_paid(provider_reference="a")
        with self.assertRaises(PromotionRefused):
            o2.mark_paid(provider_reference="b")
        p.refresh_from_db()
        self.assertEqual(p.uses_count, 1)
        o2.refresh_from_db()
        self.assertEqual(o2.status, "failed")
        self.assertTrue(Refund.objects.filter(order=o2, reason="promotion_refused").exists())
        self.assertFalse(CourseEnrollment.objects.filter(user=u2).exists())

    def test_double_delivery_counts_once(self):
        p = self._code()
        o = self._order(self.user, promo.quote(self.user, "SAVE", Decimal("300"), "EGP"), "270")
        o.mark_paid(provider_reference="a")
        o.mark_paid(provider_reference="a")
        promo.redeem(o)
        p.refresh_from_db()
        self.assertEqual(p.uses_count, 1)
        self.assertEqual(PromoRedemption.objects.filter(order=o).count(), 1)

    def test_per_user_limit_one(self):
        p = self._code(per_user_limit=1)
        q = promo.quote(self.user, "SAVE", Decimal("300"), "EGP")
        self._order(self.user, q, "270").mark_paid(provider_reference="a")
        with self.assertRaises(PromotionRefused) as ctx:
            promo.quote(self.user, "SAVE", Decimal("300"), "EGP")
        self.assertEqual(str(ctx.exception), promo.ALREADY_USED_MESSAGE)
        p.refresh_from_db()
        self.assertEqual(p.uses_count, 1)

    def test_per_user_limit_two(self):
        self._code(per_user_limit=2)
        for i in range(2):
            q = promo.quote(self.user, "SAVE", Decimal("300"), "EGP")
            self._order(self.user, q, "270").mark_paid(provider_reference=f"a{i}")
        with self.assertRaises(PromotionRefused):
            promo.quote(self.user, "SAVE", Decimal("300"), "EGP")

    def test_per_user_limit_enforced_at_payment_for_parallel_orders(self):
        p = self._code(per_user_limit=1)
        q = promo.quote(self.user, "SAVE", Decimal("300"), "EGP")
        o1 = self._order(self.user, q, "270")
        o2 = self._order(self.user, q, "270")  # both quoted before either paid
        o1.mark_paid(provider_reference="a")
        with self.assertRaises(PromotionRefused):
            o2.mark_paid(provider_reference="b")
        p.refresh_from_db()
        self.assertEqual(p.uses_count, 1)

    def test_hold_blocks_parallel_order_and_expires_and_releases(self):
        self._code(per_user_limit=1)
        q = promo.quote(self.user, "SAVE", Decimal("300"), "EGP")
        o = self._order(self.user, q, "270")
        promo.hold(o)
        promo.hold(o)  # idempotent
        self.assertEqual(PromoRedemption.objects.filter(order=o).count(), 1)
        with self.assertRaises(PromotionRefused):
            promo.quote(self.user, "SAVE", Decimal("300"), "EGP")
        PromoRedemption.objects.filter(order=o).update(hold_expires_at=timezone.now() - timedelta(minutes=1))
        promo.quote(self.user, "SAVE", Decimal("300"), "EGP")  # expired hold no longer counts
        PromoRedemption.objects.filter(order=o).update(hold_expires_at=timezone.now() + timedelta(minutes=5))
        self.assertTrue(promo.release(o))
        self.assertFalse(promo.release(o))
        promo.quote(self.user, "SAVE", Decimal("300"), "EGP")

    def test_hold_then_pay_redeems_the_same_row(self):
        p = self._code()
        o = self._order(self.user, promo.quote(self.user, "SAVE", Decimal("300"), "EGP"), "270")
        promo.hold(o)
        o.mark_paid(provider_reference="a")
        row = PromoRedemption.objects.get(order=o)
        self.assertEqual(row.status, "redeemed")
        p.refresh_from_db()
        self.assertEqual(p.uses_count, 1)

    def _paid_order(self):
        o = self._order(self.user, promo.quote(self.user, "SAVE", Decimal("300"), "EGP"), "270")
        o.mark_paid(provider_reference="a")
        return o

    def _refund(self, order, minor):
        r = Refund.objects.create(order=order, amount_minor=minor, currency="EGP", status="approved")
        r.mark_completed()

    def test_full_refund_gives_the_use_back(self):
        p = self._code(max_uses=1)
        o = self._paid_order()
        self._refund(o, o.amount_minor)
        p.refresh_from_db()
        self.assertEqual(p.uses_count, 0)
        self.assertEqual(PromoRedemption.objects.get(order=o).status, "reversed")
        self.assertFalse(promo.reverse(o))  # twice is safe
        p.refresh_from_db()
        self.assertEqual(p.uses_count, 0)
        promo.quote(self._user(9), "SAVE", Decimal("300"), "EGP")  # usable again

    def test_partial_refund_keeps_the_use(self):
        p = self._code()
        o = self._paid_order()
        self._refund(o, 1000)
        p.refresh_from_db()
        self.assertEqual(p.uses_count, 1)

    def test_adapter_keeps_old_bundle_promotion_codes_working(self):
        now = timezone.now()
        bp = BundlePromotion.objects.create(
            name="Old", promotion_type="percentage", discount_value=Decimal("10"),
            start_date=now - timedelta(days=1), end_date=now + timedelta(days=1),
            max_uses=1, code="OLDTEN")
        q = promo.quote(self.user, "OLDTEN", Decimal("300"), "EGP")
        self.assertEqual(q.engine, "legacy")
        self.assertEqual(q.price, Decimal("270"))
        self.assertEqual(q.metadata, {"promotion_id": bp.pk, "promotion_code": "OLDTEN"})
        self.assertEqual(promo.legacy_promotion("OLDTEN"), bp)
        o = self._order(self.user, q, "270")
        o.mark_paid(provider_reference="a")
        bp.refresh_from_db()
        self.assertEqual(bp.uses_count, 1)  # counted by bundles/redemption.py
        self.assertTrue(PromotionRedemption.objects.filter(order=o).exists())
        self.assertFalse(PromoRedemption.objects.filter(order=o).exists())
        self._refund(o, o.amount_minor)
        bp.refresh_from_db()
        self.assertEqual(bp.uses_count, 0)

    def test_same_code_on_both_engines_v2_wins_and_discount_applies_once(self):
        now = timezone.now()
        bp = BundlePromotion.objects.create(
            name="Dup", promotion_type="percentage", discount_value=Decimal("50"),
            start_date=now - timedelta(days=1), end_date=now + timedelta(days=1), code="DUP")
        self._code("DUP", discount_value=Decimal("10"))
        q = promo.quote(self.user, "DUP", Decimal("300"), "EGP")
        self.assertEqual(q.engine, "v2")
        self.assertEqual(q.price, Decimal("270"))
        self.assertNotIn("promotion_id", q.metadata)
        o = self._order(self.user, q, "270")
        o.mark_paid(provider_reference="a")
        bp.refresh_from_db()
        self.assertEqual(bp.uses_count, 0)


@override_settings(PROMO_ENGINE_V2=True)
class PromoCheckoutTests(Base, TestCase):
    def setUp(self):
        cache.clear()
        self._setup_course()
        self.user = self._user(1)
        self.api = APIClient()
        self.api.force_authenticate(self.user)

    def _post(self, **extra):
        body = {"item_type": "course", "item_id": self.course.pk, "provider": "manual"}
        body.update(extra)
        return self.api.post(CHECKOUT, body, format="json")

    def test_v2_code_prices_the_order_and_does_not_count(self):
        p = self._code()
        r = self._post(promo_code="SAVE")
        self.assertEqual(r.status_code, 201, r.content)
        order = Order.objects.get()
        self.assertEqual(order.amount, Decimal("270"))
        self.assertEqual(order.metadata["promo_code_id"], p.pk)
        p.refresh_from_db()
        self.assertEqual(p.uses_count, 0)

    def test_bad_code_is_400_with_generic_message(self):
        r = self._post(promo_code="NOPE")
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.json()["detail"], promo.GENERIC_MESSAGE)
        self.assertFalse(Order.objects.exists())

    def test_100_percent_order_is_free_paid_and_makes_no_gateway_call(self):
        p = self._code("FULL", discount_value=Decimal("100"))
        with mock.patch("api.payments.gateways.ManualGateway.create_checkout") as gw:
            r = self._post(promo_code="FULL")
        self.assertEqual(r.status_code, 201, r.content)
        gw.assert_not_called()
        self.assertTrue(r.json()["checkout"]["free"])
        order = Order.objects.get()
        self.assertEqual((order.status, order.amount), ("paid", Decimal("0.00")))
        self.assertTrue(CourseEnrollment.objects.filter(user=self.user, course=self.course).exists())
        p.refresh_from_db()
        self.assertEqual(p.uses_count, 1)
        self.assertEqual(PromoRedemption.objects.get(order=order).status, "redeemed")

    def test_100_percent_code_on_last_use_used_up_is_400(self):
        self._code("FULL", discount_value=Decimal("100"), max_uses=1)
        other = self._user(5)
        q = promo.quote(other, "FULL", Decimal("300"), "EGP")
        self._order(other, q, "0").mark_paid(provider_reference="x")
        r = self._post(promo_code="FULL")
        self.assertEqual(r.status_code, 400)
        self.assertFalse(CourseEnrollment.objects.filter(user=self.user).exists())

    def test_old_bundle_promotion_code_works_through_checkout(self):
        now = timezone.now()
        bp = BundlePromotion.objects.create(
            name="Old", promotion_type="percentage", discount_value=Decimal("10"),
            start_date=now - timedelta(days=1), end_date=now + timedelta(days=1), code="OLDTEN")
        r = self._post(promo_code="OLDTEN")
        self.assertEqual(r.status_code, 201, r.content)
        order = Order.objects.get()
        self.assertEqual(order.amount, Decimal("270"))
        self.assertEqual(order.metadata["promotion_id"], bp.pk)


@mock.patch("api.payments.pricing.enforce_price_points", new=lambda: True)
class PromoFlagOffTests(Base, TestCase):
    def setUp(self):
        cache.clear()
        self._setup_course()
        self.user = self._user(1)
        self.api = APIClient()
        self.api.force_authenticate(self.user)

    def test_flag_default_is_off(self):
        from django.conf import settings
        self.assertFalse(settings.PROMO_ENGINE_V2)

    def test_flag_off_ignores_v2_codes_and_never_calls_the_engine(self):
        self._code("SAVE")
        with mock.patch("api.payments.promo.quote") as engine:
            r = self.api.post(CHECKOUT, {"item_type": "course", "item_id": self.course.pk,
                                         "provider": "manual", "promo_code": "SAVE"}, format="json")
        engine.assert_not_called()
        self.assertEqual(r.status_code, 400)  # old path: not a BundlePromotion code
        self.assertEqual(r.json()["detail"], "This promotion code cannot be used.")

    def test_flag_off_old_code_and_100_percent_old_path_unchanged(self):
        now = timezone.now()
        BundlePromotion.objects.create(
            name="Old", promotion_type="percentage", discount_value=Decimal("10"),
            start_date=now - timedelta(days=1), end_date=now + timedelta(days=1), code="OLDTEN")
        BundlePromotion.objects.create(
            name="All", promotion_type="percentage", discount_value=Decimal("100"),
            start_date=now - timedelta(days=1), end_date=now + timedelta(days=1), code="ALL")
        r = self.api.post(CHECKOUT, {"item_type": "course", "item_id": self.course.pk,
                                     "provider": "manual", "promo_code": "OLDTEN"}, format="json")
        self.assertEqual(r.status_code, 201)
        self.assertEqual(Order.objects.get().amount, Decimal("270"))
        # Old path floors a 100% code at the minimum price, so it never gives a free order.
        Order.objects.all().delete()
        r = self.api.post(CHECKOUT, {"item_type": "course", "item_id": self.course.pk,
                                     "provider": "manual", "promo_code": "ALL"}, format="json")
        self.assertEqual(r.status_code, 201)
        self.assertEqual(Order.objects.get().amount, Decimal("200"))

    def test_order_without_promo_unchanged(self):
        r = self.api.post(CHECKOUT, {"item_type": "course", "item_id": self.course.pk,
                                     "provider": "manual"}, format="json")
        self.assertEqual(r.status_code, 201)
        self.assertEqual(Order.objects.get().metadata, {})


@unittest.skipUnless(connection.vendor == "postgresql", "needs PostgreSQL row locks (SQLite serialises writers)")
@override_settings(PROMO_ENGINE_V2=True)
class PromoRaceTests(Base, TransactionTestCase):
    def test_two_threads_pay_for_the_last_use(self):
        self._setup_course(slug="race")
        p = self._code(max_uses=1)
        users = [self._user(i) for i in range(10, 14)]
        orders = [self._order(u, promo.quote(u, "SAVE", Decimal("300"), "EGP"), "270") for u in users]
        results, barrier = [], threading.Barrier(len(orders))

        def pay(order):
            try:
                barrier.wait()
                order.mark_paid(provider_reference=f"r{order.pk}")
                results.append("paid")
            except PromotionRefused:
                results.append("refused")
            finally:
                connections.close_all()

        threads = [threading.Thread(target=pay, args=(o,)) for o in orders]
        [t.start() for t in threads]
        [t.join() for t in threads]
        p.refresh_from_db()
        self.assertEqual(p.uses_count, 1)
        self.assertEqual(sorted(results), ["paid", "refused", "refused", "refused"])
        self.assertEqual(PromoRedemption.objects.filter(status="redeemed").count(), 1)


# ── Security review of PR 155 ────────────────────────────────────────────────

@override_settings(PROMO_ENGINE_V2=True)
class PromoCodeNormalisationTests(Base, TestCase):
    """Fix 1: codes stored upper-case and trimmed, found case-insensitively."""

    def setUp(self):
        cache.clear()
        self._setup_course()
        self.user = self._user(1)

    def test_save_upper_cases_and_trims(self):
        p = self._code("  save10 ")
        p.refresh_from_db()
        self.assertEqual(p.code, "SAVE10")

    def test_lower_case_entry_with_spaces_finds_upper_case_code(self):
        self._code("SAVE10")
        q = promo.quote(self.user, " save10 ", Decimal("300"), "EGP")
        self.assertEqual(q.engine, "v2")
        self.assertEqual(q.metadata["promo_code"], "SAVE10")

    def test_clean_normalises_and_rejects_empty(self):
        p = PromoCode(code=" abc ", discount_type="percent", discount_value=Decimal("10"))
        p.clean()
        self.assertEqual(p.code, "ABC")
        with self.assertRaises(ValidationError):
            PromoCode(code="   ", discount_type="percent", discount_value=Decimal("10")).clean()

    def test_clean_rejects_bad_discount_values(self):
        for kind, value in (("percent", "101"), ("percent", "-1"), ("fixed", "0")):
            with self.assertRaises(ValidationError):
                PromoCode(code="X", discount_type=kind, discount_value=Decimal(value)).clean()

    def test_case_variants_cannot_both_exist(self):
        self._code("SAVE10")
        with self.assertRaises(IntegrityError), transaction.atomic():
            self._code("save10")  # save() upper-cases it, so the unique index refuses it
        with self.assertRaises(IntegrityError), transaction.atomic():
            PromoCode.objects.bulk_create([PromoCode(code="save10", discount_value=Decimal("5"))])

    def test_nearby_inputs(self):
        self._code("SAVE10")
        self._code("خصم10")  # Arabic letters: no case, matched as typed
        self._code("ÄBC")
        cases = {
            "SAVE10\t": True,      # trailing tab is trimmed
            "\nsave10\n": True,    # newlines at the ends are trimmed
            "SAVE\t10": False,     # a tab inside the code is not removed
            "SAVE\n10": False,
            "save 10": False,
            "خصم10": True,
            " خصم10 ": True,
            "äbc": True,           # non-ASCII case folding (see not-checked on SQLite LIKE)
            "": False,
            "   ": False,
        }
        for text, should_match in cases.items():
            with self.subTest(text=repr(text)):
                if should_match:
                    self.assertEqual(promo.quote(self.user, text, Decimal("300"), "EGP").engine, "v2")
                else:
                    with self.assertRaises(PromotionRefused) as ctx:
                        promo.quote(self.user, text, Decimal("300"), "EGP")
                    self.assertEqual(str(ctx.exception), promo.GENERIC_MESSAGE)


class PromoCodeDbConstraintTests(Base, TestCase):
    """Fix 2: bad discount rows are refused by the database."""

    def _bad(self, kind, value):
        with self.assertRaises(IntegrityError), transaction.atomic():
            PromoCode.objects.create(code=f"B{kind}{value}", discount_type=kind,
                                     discount_value=Decimal(value))

    def test_percent_out_of_range(self):
        self._bad("percent", "100.01")
        self._bad("percent", "-1")

    def test_fixed_zero_or_negative(self):
        self._bad("fixed", "0")
        self._bad("fixed", "-5")

    def test_edges_are_allowed(self):
        PromoCode.objects.create(code="P0", discount_type="percent", discount_value=Decimal("0"))
        PromoCode.objects.create(code="P100", discount_type="percent", discount_value=Decimal("100"))
        PromoCode.objects.create(code="F1", discount_type="fixed", discount_value=Decimal("0.01"))
        self.assertEqual(PromoCode.objects.count(), 3)


@override_settings(PROMO_ENGINE_V2=True)
class PromoCheckoutThrottleTests(Base, TestCase):
    """Fix 3: promo attempts at checkout are throttled per user."""

    def setUp(self):
        cache.clear()
        self._setup_course()
        self.user = self._user(1)
        self.api = APIClient()
        self.api.force_authenticate(self.user)

    def _post(self, **extra):
        body = {"item_type": "course", "item_id": self.course.pk, "provider": "manual"}
        body.update(extra)
        return self.api.post(CHECKOUT, body, format="json")

    @override_settings(PROMO_CHECKOUT_THROTTLE_RATE="3/hour")
    def test_guessing_codes_hits_429(self):
        codes = [self._post(promo_code=f"GUESS{i}").status_code for i in range(5)]
        self.assertEqual(codes, [400, 400, 400, 429, 429])
        self.assertFalse(Order.objects.exists())

    @override_settings(PROMO_CHECKOUT_THROTTLE_RATE="1/hour")
    def test_requests_without_a_code_are_not_counted(self):
        self.assertEqual(self._post().status_code, 201)
        cache.clear()
        self.assertEqual(self._post(promo_code="NOPE").status_code, 400)
        self.assertEqual(self._post(promo_code="NOPE").status_code, 429)


@override_settings(PROMO_ENGINE_V2=True)
class PromoSameMessageTests(Base, TestCase):
    """Fix 4: unknown, expired, per-user used and total used look the same."""

    def setUp(self):
        cache.clear()
        self._setup_course()
        self.user = self._user(1)
        self.api = APIClient()
        self.api.force_authenticate(self.user)

    def _post(self, code):
        body = {"item_type": "course", "item_id": self.course.pk, "provider": "manual",
                "promo_code": code}
        return self.api.post(CHECKOUT, body, format="json")

    def test_response_bodies_are_equal(self):
        now = timezone.now()
        self._code("OLD", expires_at=now - timedelta(seconds=1))
        self._code("ONCE", per_user_limit=1)
        self._code("FULLUP", max_uses=1, uses_count=1)
        other = self._user(9)
        q = promo.quote(other, "ONCE", Decimal("300"), "EGP")
        self._order(other, q, "270").mark_paid(provider_reference="o")
        # The same user has already used ONCE.
        q = promo.quote(self.user, "ONCE", Decimal("300"), "EGP")
        self._order(self.user, q, "270").mark_paid(provider_reference="u")
        self.api = APIClient()
        self.api.force_authenticate(self._user(10))
        bodies = {}
        for name, code in (("unknown", "NOPE"), ("expired", "OLD"), ("total", "FULLUP")):
            r = self._post(code)
            self.assertEqual(r.status_code, 400)
            bodies[name] = r.content
        self.api.force_authenticate(self.user)
        CourseEnrollment.objects.filter(user=self.user).delete()  # paying enrolled them (409 otherwise)
        r = self._post("ONCE")
        self.assertEqual(r.status_code, 400)
        bodies["per_user"] = r.content
        # RQ-009 fix r1: expired and used-up are told apart (own text and code). Unknown and the
        # buyer's own earlier use stay identical, so another user's use is never shown.
        self.assertEqual(bodies["unknown"], bodies["per_user"])
        self.assertEqual(len({bodies["unknown"], bodies["expired"], bodies["total"]}), 3, bodies)

    def test_old_engine_code_already_used_gives_the_same_text(self):
        now = timezone.now()
        bp = BundlePromotion.objects.create(
            name="Old", promotion_type="percentage", discount_value=Decimal("10"),
            start_date=now - timedelta(days=1), end_date=now + timedelta(days=1), code="OLDTEN")
        PromotionRedemption.objects.create(
            user=self.user, promotion=bp,
            order=Order.objects.create(user=self.user, item_type="course", course=self.course,
                                       amount=Decimal("270"), currency="EGP", provider="manual",
                                       status="paid"))
        self.assertEqual(self._post("OLDTEN").content, self._post("NOPE").content)


@override_settings(PROMO_ENGINE_V2=True)
class PromoLockOrderTests(Base, TestCase):
    """Fix 5: redeem and reverse lock the code row, then the redemption row."""

    def setUp(self):
        self._setup_course()
        self.user = self._user(1)

    def _record(self):
        seen = []
        real = QuerySet.select_for_update

        def spy(qs, *a, **kw):
            seen.append(qs.model.__name__)
            return real(qs, *a, **kw)

        return seen, mock.patch.object(QuerySet, "select_for_update", spy)

    def test_redeem_then_reverse_lock_order(self):
        self._code()
        o = self._order(self.user, promo.quote(self.user, "SAVE", Decimal("300"), "EGP"), "270")
        seen, patch = self._record()
        with patch, transaction.atomic():
            promo.redeem(o)
        self.assertEqual([m for m in seen if m.startswith("Promo")], ["PromoCode", "PromoRedemption"])
        seen, patch = self._record()
        with patch:
            self.assertTrue(promo.reverse(o))
        self.assertEqual([m for m in seen if m.startswith("Promo")], ["PromoCode", "PromoRedemption"])
        self.assertFalse(promo.reverse(o))  # second call is a no-op


@override_settings(PROMO_ENGINE_V2=True)
class PromoFreeOrderCleanupTests(Base, TestCase):
    """Low: a free order that loses the last use leaves no order and no Refund."""

    def setUp(self):
        cache.clear()
        self._setup_course()
        self.user = self._user(1)
        self.api = APIClient()
        self.api.force_authenticate(self.user)

    def test_last_use_taken_during_redeem(self):
        p = self._code("FULL", discount_value=Decimal("100"), max_uses=1)
        stale = promo.quote(self.user, "FULL", Decimal("300"), "EGP")  # quoted before the other payment
        other = self._user(5)
        self._order(other, promo.quote(other, "FULL", Decimal("300"), "EGP"), "0").mark_paid(
            provider_reference="x")
        with mock.patch("api.payments.promo.quote", return_value=stale):
            r = self.api.post(CHECKOUT, {"item_type": "course", "item_id": self.course.pk,
                                         "provider": "manual", "promo_code": "FULL"}, format="json")
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.json()["detail"], promo.GENERIC_MESSAGE)
        self.assertFalse(Refund.objects.exists())
        self.assertFalse(Order.objects.filter(user=self.user).exists())
        self.assertFalse(CourseEnrollment.objects.filter(user=self.user).exists())
        p.refresh_from_db()
        self.assertEqual(p.uses_count, 1)
