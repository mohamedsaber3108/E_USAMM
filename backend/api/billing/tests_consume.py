"""P13B slice 1 T4: usage counting (consume, refund_usage), Cairo period keys and the 402 body."""

import threading
import unittest
from datetime import datetime, timezone as dt_timezone
from unittest import mock

from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.db import IntegrityError, connection, connections, transaction
from django.test import TestCase, TransactionTestCase

from api.billing.errors import EntitlementDenied
from api.billing.models import (
    EntitlementOverride,
    FeatureDefinition,
    Package,
    PackageFeature,
    UsageCounter,
    UsageEvent,
    UserPackage,
)
from services import entitlements as ent

User = get_user_model()


def utc(*args):
    return datetime(*args, tzinfo=dt_timezone.utc)


def freeze(moment):
    return mock.patch("services.entitlements._now", return_value=moment)


class Base(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(email="u@example.com", password="pw12345!")
        self.other = User.objects.create_user(email="o@example.com", password="pw12345!")

    def feature(self, key="ai.msgs", period="day", default=3, value_type="int"):
        return FeatureDefinition.objects.create(
            key=key, name=key, value_type=value_type, period=period, default_value=default
        )

    def give(self, feat, value):
        EntitlementOverride.objects.create(user=self.user, feature=feat, value=value)

    def used(self, user=None, feat=None):
        return sum(UsageCounter.objects.filter(user=user or self.user, **({"feature": feat} if feat else {})).values_list("used", flat=True))


class PeriodKeyTests(TestCase):
    def test_day_key_is_the_cairo_date(self):
        # Winter, UTC+2: 21:59:59Z is still Dec 6 in Cairo, 22:00:00Z is Dec 7.
        self.assertEqual(ent.period_key("day", utc(2026, 12, 6, 21, 59, 59)), "2026-12-06")
        self.assertEqual(ent.period_key("day", utc(2026, 12, 6, 22, 0, 0)), "2026-12-07")
        self.assertEqual(ent.period_key("day", utc(2026, 12, 6, 0, 0, 0)), "2026-12-06")

    def test_day_rolls_over_at_cairo_midnight_across_spring_forward(self):
        # 2026-04-24 00:00 Cairo jumps to 01:00 (UTC+3). The new day starts at 22:00Z.
        self.assertEqual(ent.period_key("day", utc(2026, 4, 23, 21, 59, 59)), "2026-04-23")
        self.assertEqual(ent.period_key("day", utc(2026, 4, 23, 22, 0, 0)), "2026-04-24")
        self.assertEqual(ent.next_reset("day", utc(2026, 4, 23, 12, 0)), utc(2026, 4, 23, 22, 0))
        # The day after the jump resets at 21:00Z (UTC+3).
        self.assertEqual(ent.next_reset("day", utc(2026, 4, 24, 12, 0)), utc(2026, 4, 24, 21, 0))

    def test_day_rolls_over_at_cairo_midnight_across_fall_back(self):
        # 2026-10-30 00:00 (+03) goes back to 2026-10-29 23:00 (+02). 23:xx Oct 29 happens twice.
        self.assertEqual(ent.period_key("day", utc(2026, 10, 29, 20, 30)), "2026-10-29")  # first 23:30
        self.assertEqual(ent.period_key("day", utc(2026, 10, 29, 21, 30)), "2026-10-29")  # second 23:30
        self.assertEqual(ent.period_key("day", utc(2026, 10, 29, 21, 59, 59)), "2026-10-29")
        self.assertEqual(ent.period_key("day", utc(2026, 10, 29, 22, 0, 0)), "2026-10-30")
        self.assertEqual(ent.next_reset("day", utc(2026, 10, 29, 20, 30)), utc(2026, 10, 29, 22, 0))
        self.assertEqual(ent.next_reset("day", utc(2026, 10, 29, 21, 30)), utc(2026, 10, 29, 22, 0))

    def test_week_key_is_iso_week_starting_monday(self):
        self.assertEqual(ent.period_key("week", utc(2026, 12, 6, 12)), "2026-W49")  # Sunday
        self.assertEqual(ent.period_key("week", utc(2026, 12, 6, 21, 59)), "2026-W49")
        self.assertEqual(ent.period_key("week", utc(2026, 12, 6, 22, 0)), "2026-W50")  # Monday 00:00 Cairo
        self.assertEqual(ent.next_reset("week", utc(2026, 12, 6, 12)), utc(2026, 12, 6, 22, 0))
        self.assertEqual(ent.next_reset("week", utc(2026, 12, 7, 12)), utc(2026, 12, 13, 22, 0))

    def test_week_key_uses_the_iso_year_at_new_year(self):
        self.assertEqual(ent.period_key("week", utc(2026, 12, 31, 12)), "2026-W53")
        self.assertEqual(ent.period_key("week", utc(2027, 1, 1, 12)), "2026-W53")
        self.assertEqual(ent.period_key("week", utc(2027, 1, 3, 12)), "2026-W53")
        self.assertEqual(ent.period_key("week", utc(2027, 1, 4, 12)), "2027-W01")
        self.assertEqual(ent.period_key("week", utc(2024, 12, 30, 12)), "2025-W01")

    def test_month_key(self):
        self.assertEqual(ent.period_key("month", utc(2026, 12, 6, 12)), "2026-12")
        self.assertEqual(ent.period_key("month", utc(2026, 11, 30, 21, 59)), "2026-11")
        self.assertEqual(ent.period_key("month", utc(2026, 11, 30, 22, 0)), "2026-12")
        # Cairo is already in the new year while UTC is not.
        self.assertEqual(ent.period_key("month", utc(2026, 12, 31, 22, 30)), "2027-01")
        self.assertEqual(ent.next_reset("month", utc(2026, 12, 6, 12)), utc(2026, 12, 31, 22, 0))
        self.assertEqual(ent.next_reset("month", utc(2026, 12, 31, 22, 30)), utc(2027, 1, 31, 22, 0))

    def test_month_reset_in_short_months_and_leap_year(self):
        self.assertEqual(ent.next_reset("month", utc(2026, 2, 10, 12)), utc(2026, 2, 28, 22, 0))
        self.assertEqual(ent.next_reset("month", utc(2028, 2, 29, 12)), utc(2028, 2, 29, 22, 0))
        self.assertEqual(ent.period_key("month", utc(2028, 2, 29, 12)), "2028-02")
        self.assertEqual(ent.next_reset("month", utc(2026, 1, 31, 12)), utc(2026, 1, 31, 22, 0))

    def test_no_reset_periods(self):
        for p in ("none", "lifetime"):
            self.assertEqual(ent.period_key(p, utc(2026, 12, 6)), "all")
            self.assertIsNone(ent.next_reset(p, utc(2026, 12, 6)))

    def test_unknown_period_raises(self):
        for fn in (ent.period_key, ent.next_reset):
            with self.assertRaises(ValueError):
                fn("hour", utc(2026, 12, 6))


class ConsumeTests(Base):
    def setUp(self):
        super().setUp()
        self.f = self.feature(default=3)
        self.moment = utc(2026, 12, 6, 10, 0)

    def consume(self, key="a", n=1, user=None, feat_key="ai.msgs"):
        with freeze(self.moment):
            return ent.consume(user or self.user, feat_key, n, idempotency_key=key)

    def test_counts_up_to_the_limit_then_402(self):
        self.assertEqual([self.consume(f"k{i}") for i in range(3)], [1, 2, 3])
        with self.assertRaises(EntitlementDenied) as cm:
            self.consume("k3")
        self.assertEqual(cm.exception.body["code"], "entitlement_exceeded")
        self.assertEqual(self.used(), 3)
        self.assertEqual(UsageEvent.objects.count(), 3)  # the refused call left no event

    def test_n_units_never_overshoot(self):
        self.assertEqual(self.consume("a", 2), 2)
        with self.assertRaises(EntitlementDenied):
            self.consume("b", 2)  # 2 + 2 > 3
        self.assertEqual(self.used(), 2)
        self.assertEqual(self.consume("c", 1), 3)  # the last unit still fits

    def test_n_larger_than_the_limit_is_denied(self):
        with self.assertRaises(EntitlementDenied) as cm:
            self.consume("a", 4)
        self.assertEqual((cm.exception.body["limit"], cm.exception.body["used"]), (3, 0))
        self.assertEqual(self.used(), 0)

    def test_same_idempotency_key_counts_once(self):
        self.assertEqual(self.consume("same"), 1)
        self.assertEqual(self.consume("same"), 1)
        self.assertEqual(self.consume("same"), 1)
        self.assertEqual(self.used(), 1)
        self.assertEqual(UsageEvent.objects.count(), 1)

    def test_retry_after_the_limit_is_hit_returns_the_first_result(self):
        self.consume("first")
        self.consume("b")
        self.consume("c")
        self.assertEqual(self.consume("first"), 1)  # replay, not a 402
        self.assertEqual(self.used(), 3)

    def test_replay_after_the_period_rolled_over_does_not_count_again(self):
        self.consume("same")
        self.moment = utc(2026, 12, 8, 10, 0)
        self.assertEqual(self.consume("same"), 1)
        self.assertEqual(self.used(), 1)
        self.assertEqual(UsageCounter.objects.count(), 1)

    def test_key_reused_for_another_user_or_feature_is_refused(self):
        self.consume("same")
        with self.assertRaises(ValueError):
            self.consume("same", user=self.other)
        self.feature("ai.other", default=5)
        with self.assertRaises(ValueError):
            self.consume("same", feat_key="ai.other")
        self.assertEqual(self.used(), 1)

    def test_users_and_features_count_separately(self):
        self.feature("ai.other", default=2)
        self.consume("a")
        self.consume("b", user=self.other)
        self.consume("c", feat_key="ai.other")
        self.assertEqual(self.used(self.user, self.f), 1)
        self.assertEqual(self.used(self.other, self.f), 1)
        self.assertEqual(UsageCounter.objects.count(), 3)

    def test_day_rolls_over_at_cairo_midnight(self):
        self.moment = utc(2026, 12, 6, 21, 59, 59)  # 23:59:59 Cairo
        for i in range(3):
            self.consume(f"d{i}")
        with self.assertRaises(EntitlementDenied):
            self.consume("d3")
        self.moment = utc(2026, 12, 6, 22, 0, 0)  # 00:00:00 Cairo, new day
        self.assertEqual(self.consume("d3"), 1)
        self.assertEqual(sorted(UsageCounter.objects.values_list("period_key", "used")), [("2026-12-06", 3), ("2026-12-07", 1)])

    def test_day_rollover_across_dst_changes(self):
        for before, after, key_before, key_after in (
            (utc(2026, 4, 23, 21, 59, 59), utc(2026, 4, 23, 22, 0, 0), "2026-04-23", "2026-04-24"),
            (utc(2026, 10, 29, 21, 59, 59), utc(2026, 10, 29, 22, 0, 0), "2026-10-29", "2026-10-30"),
        ):
            UsageCounter.objects.all().delete()
            self.moment = before
            for i in range(3):
                self.consume(f"{key_before}-{i}")
            with self.assertRaises(EntitlementDenied):
                self.consume(f"{key_before}-x")
            self.moment = after
            self.assertEqual(self.consume(f"{key_after}-0"), 1)
            self.assertEqual(
                sorted(UsageCounter.objects.values_list("period_key", flat=True)), [key_before, key_after]
            )

    def test_week_and_month_features(self):
        self.feature("w.k", "week", 1)
        self.feature("m.k", "month", 1)
        self.moment = utc(2026, 12, 6, 21, 0)  # Sunday, week 49
        self.assertEqual(self.consume("w1", feat_key="w.k"), 1)
        self.assertEqual(self.consume("m1", feat_key="m.k"), 1)
        self.moment = utc(2026, 12, 6, 21, 59)
        with self.assertRaises(EntitlementDenied):
            self.consume("w2", feat_key="w.k")
        self.moment = utc(2026, 12, 6, 22, 0)  # Monday 00:00 Cairo: new week, same month
        self.assertEqual(self.consume("w3", feat_key="w.k"), 1)
        with self.assertRaises(EntitlementDenied):
            self.consume("m2", feat_key="m.k")
        self.moment = utc(2026, 12, 31, 22, 0)  # 1 Jan Cairo: new month
        self.assertEqual(self.consume("m3", feat_key="m.k"), 1)

    def test_lifetime_never_resets(self):
        self.feature("l.k", "lifetime", 1)
        self.assertEqual(self.consume("l1", feat_key="l.k"), 1)
        self.moment = utc(2030, 1, 1)
        with self.assertRaises(EntitlementDenied) as cm:
            self.consume("l2", feat_key="l.k")
        self.assertIsNone(cm.exception.body["resets_at"])

    def test_unlimited_still_counts(self):
        self.give(self.f, -1)
        for i in range(5):
            self.consume(f"u{i}")
        self.assertEqual(self.used(), 5)

    def test_limit_comes_from_the_resolver_package_and_override(self):
        pkg = Package.objects.create(code="p", name="p", status="draft")
        PackageFeature.objects.create(package=pkg, feature=self.f, value=5)
        Package.objects.filter(pk=pkg.pk).update(status="active")
        UserPackage.objects.create(user=self.user, package=pkg)
        for i in range(5):
            self.consume(f"p{i}")
        with self.assertRaises(EntitlementDenied):
            self.consume("p5")
        self.give(self.f, 6)
        self.assertEqual(self.consume("p5"), 6)

    def test_zero_limit_and_denied_features_are_locked(self):
        self.give(self.f, 0)
        for feat_key in ("ai.msgs", "nope"):
            with self.assertRaises(EntitlementDenied) as cm:
                self.consume("a", feat_key=feat_key)
            self.assertEqual(cm.exception.body["code"], "feature_locked")
            self.assertEqual((cm.exception.body["limit"], cm.exception.body["used"]), (0, 0))
        self.assertEqual(UsageEvent.objects.count(), 0)

    def test_malformed_override_is_locked_not_granted(self):
        self.give(self.f, "lots")
        with self.assertRaises(EntitlementDenied) as cm:
            self.consume("a")
        self.assertEqual(cm.exception.body["code"], "feature_locked")

    def test_anonymous_none_and_unsaved_user_are_locked(self):
        for who in (AnonymousUser(), None, User(email="x@example.com")):
            with self.assertRaises(EntitlementDenied) as cm:
                ent.consume(who, "ai.msgs", idempotency_key="a")
            self.assertEqual(cm.exception.body["code"], "feature_locked")

    def test_non_count_features_are_not_counted(self):
        self.feature("b.k", default=True, value_type="bool")
        self.feature("b.off", default=False, value_type="bool")
        self.feature("e.k", default="gold", value_type="enum")
        self.assertIsNone(self.consume("a", feat_key="b.k"))
        self.assertIsNone(self.consume("b", feat_key="e.k"))
        with self.assertRaises(EntitlementDenied):
            self.consume("c", feat_key="b.off")
        self.assertEqual((UsageCounter.objects.count(), UsageEvent.objects.count()), (0, 0))

    def test_bad_inputs_raise_value_error_and_change_nothing(self):
        for n in (0, -1, True, 1.5, "1", None):
            with self.assertRaises(ValueError, msg=repr(n)):
                self.consume("a", n)
        for bad in ("", None, 5, "x" * 201):
            with self.assertRaises(ValueError, msg=repr(bad)):
                ent.consume(self.user, "ai.msgs", idempotency_key=bad)
        self.assertEqual(ent.consume(self.user, "ai.msgs", idempotency_key="x" * 200), 1)  # 200 is the longest allowed
        self.assertEqual(UsageEvent.objects.count(), 1)

    def test_idempotency_key_is_required(self):
        with self.assertRaises(TypeError):
            ent.consume(self.user, "ai.msgs", 1)

    def test_unique_key_is_enforced_by_the_database(self):
        self.consume("a")
        counter = UsageCounter.objects.get()
        with self.assertRaises(IntegrityError), transaction.atomic():
            UsageEvent.objects.create(user=self.user, feature=self.f, counter=counter, idempotency_key="a")

    def test_database_refuses_a_second_counter_row_for_the_same_period(self):
        self.consume("a")
        with self.assertRaises(IntegrityError), transaction.atomic():
            UsageCounter.objects.create(user=self.user, feature=self.f, period_key="2026-12-06")

    def test_denied_call_leaves_no_counter_row_behind_that_changes_totals(self):
        with self.assertRaises(EntitlementDenied):
            self.consume("a", 9)
        self.assertEqual(self.used(), 0)


class RefundTests(Base):
    def setUp(self):
        super().setUp()
        self.f = self.feature(default=3)

    def test_refund_gives_units_back_once(self):
        ent.consume(self.user, "ai.msgs", 2, idempotency_key="a")
        self.assertTrue(ent.refund_usage("a"))
        self.assertEqual(self.used(), 0)
        self.assertFalse(ent.refund_usage("a"))
        self.assertFalse(ent.refund_usage("a"))
        self.assertEqual(self.used(), 0)
        self.assertIsNotNone(UsageEvent.objects.get(idempotency_key="a").refunded_at)

    def test_refund_frees_room_to_consume_again(self):
        for i in range(3):
            ent.consume(self.user, "ai.msgs", idempotency_key=f"k{i}")
        with self.assertRaises(EntitlementDenied):
            ent.consume(self.user, "ai.msgs", idempotency_key="k3")
        ent.refund_usage("k1")
        self.assertEqual(ent.consume(self.user, "ai.msgs", idempotency_key="k3"), 3)

    def test_unknown_or_bad_key_refunds_nothing(self):
        ent.consume(self.user, "ai.msgs", idempotency_key="a")
        for bad in ("nope", "", None, 5):
            self.assertFalse(ent.refund_usage(bad))
        self.assertEqual(self.used(), 1)

    def test_refund_hits_the_period_of_the_original_call(self):
        with freeze(utc(2026, 12, 6, 10)):
            ent.consume(self.user, "ai.msgs", idempotency_key="a")
        with freeze(utc(2026, 12, 7, 10)):
            ent.consume(self.user, "ai.msgs", idempotency_key="b")
            ent.refund_usage("a")
        self.assertEqual(dict(UsageCounter.objects.values_list("period_key", "used")), {"2026-12-06": 0, "2026-12-07": 1})

    def test_refund_never_goes_below_zero(self):
        ent.consume(self.user, "ai.msgs", 2, idempotency_key="a")
        UsageCounter.objects.update(used=1)  # drifted data
        self.assertTrue(ent.refund_usage("a"))
        self.assertEqual(self.used(), 0)

    def test_replay_of_a_refunded_key_does_not_count_again(self):
        ent.consume(self.user, "ai.msgs", idempotency_key="a")
        ent.refund_usage("a")
        ent.consume(self.user, "ai.msgs", idempotency_key="a")
        self.assertEqual(self.used(), 0)

    def test_refund_only_touches_its_own_event(self):
        ent.consume(self.user, "ai.msgs", idempotency_key="a")
        ent.consume(self.user, "ai.msgs", idempotency_key="b")
        ent.refund_usage("a")
        self.assertEqual(self.used(), 1)


class DeniedBodyTests(Base):
    PACK_KEYS = {"code", "feature", "limit", "used", "resets_at", "upsell"}

    def test_exceeded_body_has_exactly_the_pack_shape(self):
        self.feature(default=1)
        with freeze(utc(2026, 12, 6, 10)):
            ent.consume(self.user, "ai.msgs", idempotency_key="a")
            with self.assertRaises(EntitlementDenied) as cm:
                ent.consume(self.user, "ai.msgs", idempotency_key="b")
        err = cm.exception
        self.assertEqual(err.status_code, 402)
        self.assertEqual(set(err.body), self.PACK_KEYS)
        self.assertEqual(
            err.body,
            {
                "code": "entitlement_exceeded",
                "feature": "ai.msgs",
                "limit": 1,
                "used": 1,
                "resets_at": "2026-12-06T22:00:00Z",
                "upsell": [],
            },
        )
        self.assertIs(err.detail, err.body)
        self.assertIsInstance(err.body["limit"], int)  # numbers stay numbers

    def test_locked_body(self):
        with self.assertRaises(EntitlementDenied) as cm:
            ent.consume(self.user, "nope", idempotency_key="a")
        self.assertEqual(
            cm.exception.body,
            {"code": "feature_locked", "feature": "nope", "limit": 0, "used": 0, "resets_at": None, "upsell": []},
        )

    def test_drf_renders_a_402_with_the_same_json(self):
        from rest_framework.test import APIRequestFactory
        from rest_framework.views import APIView

        self.feature(default=0)

        class V(APIView):
            authentication_classes = []
            permission_classes = []

            def post(self, request):
                ent.consume(self.user_obj, "ai.msgs", idempotency_key="r")

        V.user_obj = self.user
        response = V.as_view()(APIRequestFactory().post("/x/"))
        self.assertEqual(response.status_code, 402)
        self.assertEqual(set(response.data), self.PACK_KEYS)
        self.assertEqual(response.data["limit"], 0)
        self.assertIsInstance(response.data["limit"], int)

    def test_upsell_is_a_copy_not_shared(self):
        a = EntitlementDenied("feature_locked", "k", 0, 0, None)
        a.body["upsell"].append(1)
        self.assertEqual(EntitlementDenied("feature_locked", "k", 0, 0, None).body["upsell"], [])


@unittest.skipUnless(connection.vendor == "postgresql", "needs PostgreSQL row locks; not run on SQLite")
class ParallelConsumeTests(TransactionTestCase):
    def test_fifty_parallel_requests_at_the_last_unit_do_not_overshoot(self):
        user = User.objects.create_user(email="p@example.com", password="pw12345!")
        FeatureDefinition.objects.create(key="ai.msgs", name="m", value_type="int", period="day", default_value=1)
        start = threading.Barrier(50)
        results = []

        def work(i):
            try:
                start.wait()
                ent.consume(user, "ai.msgs", idempotency_key=f"t{i}")
                results.append("ok")
            except EntitlementDenied:
                results.append("denied")
            except Exception as exc:  # pragma: no cover
                results.append(repr(exc))
            finally:
                connections.close_all()

        threads = [threading.Thread(target=work, args=(i,)) for i in range(50)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(results.count("ok"), 1, results)
        self.assertEqual(results.count("denied"), 49, results)
        self.assertEqual(UsageCounter.objects.get().used, 1)
        self.assertEqual(UsageEvent.objects.count(), 1)

    def test_fifty_parallel_retries_of_one_key_count_once(self):
        user = User.objects.create_user(email="q@example.com", password="pw12345!")
        FeatureDefinition.objects.create(key="ai.msgs", name="m", value_type="int", period="day", default_value=10)
        start = threading.Barrier(50)
        results = []

        def work():
            try:
                start.wait()
                results.append(ent.consume(user, "ai.msgs", idempotency_key="same"))
            except Exception as exc:  # pragma: no cover
                results.append(repr(exc))
            finally:
                connections.close_all()

        threads = [threading.Thread(target=work) for _ in range(50)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(results, [1] * 50)
        self.assertEqual(UsageCounter.objects.get().used, 1)
