"""P13B slice 1 T3: resolver tests (has, value, remaining, can_access_course)."""

import math
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.utils import timezone

from api.billing.models import EntitlementOverride, FeatureDefinition, Package, PackageFeature, UserPackage
from api.courses.models import Course, CourseCategory, CourseEnrollment
from api.payments.models import Plan, Subscription
from services import entitlements as ent

User = get_user_model()
NOW = timezone.now()
PAST = NOW - timedelta(days=2)
FUTURE = NOW + timedelta(days=2)


class Base(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(email="u@example.com", password="pw12345!")
        self.other = User.objects.create_user(email="o@example.com", password="pw12345!")

    def feature(self, key, value_type="bool", combine="max", default=False):
        return FeatureDefinition.objects.create(
            key=key, name=key, value_type=value_type, combine=combine, default_value=default
        )

    def package(self, code, values, status="active", legacy_plan=None, version=1):
        pkg = Package.objects.create(code=code, version=version, name=code, status="draft", legacy_plan=legacy_plan)
        for feat, val in values.items():
            PackageFeature.objects.create(package=pkg, feature=feat, value=val)
        Package.objects.filter(pk=pkg.pk).update(status=status)
        pkg.refresh_from_db()
        return pkg

    def grant(self, pkg, user=None, **kw):
        kw.setdefault("starts_at", PAST)
        return UserPackage.objects.create(user=user or self.user, package=pkg, package_version=pkg.version, **kw)

    def override(self, feat, val, user=None, **kw):
        return EntitlementOverride.objects.create(user=user or self.user, feature=feat, value=val, **kw)


class DenyByDefaultTests(Base):
    def test_unknown_key_anonymous_and_none_are_denied(self):
        self.feature("a.on", default=True)
        self.assertFalse(ent.has(self.user, "nope"))
        self.assertIsNone(ent.value(self.user, "nope"))
        self.assertEqual(ent.remaining(self.user, "nope"), 0)
        for who in (AnonymousUser(), None):
            self.assertFalse(ent.has(who, "a.on"))
            self.assertIsNone(ent.value(who, "a.on"))
            self.assertEqual(ent.remaining(who, "a.on"), 0)
        for bad in ("", None, 5):
            self.assertFalse(ent.has(self.user, bad))

    def test_default_applies_to_known_key(self):
        self.feature("a.on", default=True)
        self.feature("a.off", default=False)
        self.assertTrue(ent.has(self.user, "a.on"))
        self.assertFalse(ent.has(self.user, "a.off"))
        self.assertIs(ent.value(self.user, "a.off"), False)

    def test_malformed_default_is_denied(self):
        self.feature("a.int", "int", default="lots")
        self.feature("a.bool", "bool", default=1)
        self.feature("a.enum", "enum", default="")
        for key in ("a.int", "a.bool", "a.enum"):
            self.assertFalse(ent.has(self.user, key))
            self.assertIsNone(ent.value(self.user, key))

    def test_internal_error_is_denied(self):
        self.feature("a.on", default=True)
        from unittest import mock

        with mock.patch("api.billing.models.FeatureDefinition.objects") as m:
            m.filter.side_effect = RuntimeError("db down")
            self.assertFalse(ent.has(self.user, "a.on"))
            self.assertIsNone(ent.value(self.user, "a.on"))

    def test_unsaved_user_denied(self):
        self.feature("a.on", default=True)
        self.assertFalse(ent.has(User(email="x@example.com"), "a.on"))


class ResolutionOrderTests(Base):
    """Order: user override > packages > legacy subscription > default."""

    def setUp(self):
        super().setUp()
        self.f = self.feature("ai.msgs", "int", default=10)
        self.plan = Plan.objects.create(code="legacy", name="Legacy")

    def test_default_only(self):
        self.assertEqual(ent.value(self.user, "ai.msgs"), 10)

    def test_package_beats_default_even_when_lower(self):
        self.grant(self.package("p", {self.f: 3}))
        self.assertEqual(ent.value(self.user, "ai.msgs"), 3)

    def test_legacy_subscription_beats_default(self):
        self.package("legacy-pkg", {self.f: 40}, legacy_plan=self.plan)
        Subscription.objects.create(user=self.user, plan=self.plan, status="active")
        self.assertEqual(ent.value(self.user, "ai.msgs"), 40)

    def test_user_package_and_legacy_combine(self):
        self.grant(self.package("p", {self.f: 100}))
        self.package("legacy-pkg", {self.f: 40}, legacy_plan=self.plan)
        Subscription.objects.create(user=self.user, plan=self.plan, status="active")
        self.assertEqual(ent.value(self.user, "ai.msgs"), 100)  # max

    def test_override_beats_everything_even_lower(self):
        self.grant(self.package("p", {self.f: 100}))
        self.override(self.f, 1)
        self.assertEqual(ent.value(self.user, "ai.msgs"), 1)

    def test_override_of_other_user_is_ignored(self):
        self.override(self.f, 999, user=self.other)
        self.assertEqual(ent.value(self.user, "ai.msgs"), 10)

    def test_segment_override_without_user_is_ignored(self):
        EntitlementOverride.objects.create(segment="vip", feature=self.f, value=999)
        self.assertEqual(ent.value(self.user, "ai.msgs"), 10)

    def test_newest_valid_override_wins(self):
        self.override(self.f, 5)
        self.override(self.f, 7)
        self.assertEqual(ent.value(self.user, "ai.msgs"), 7)

    def test_malformed_override_denies_and_logs_never_grants(self):
        """M2 from the PR 209 review: a bad override must not fall through to a package."""
        self.grant(self.package("p", {self.f: 30}))
        for bad in ("many", -4, True, [], 1.5):
            EntitlementOverride.objects.all().delete()
            self.override(self.f, bad)
            with self.assertLogs("services.entitlements", level="WARNING") as logs:
                self.assertIsNone(ent.value(self.user, "ai.msgs"), bad)
            self.assertIn("malformed entitlement override", logs.output[0])
            self.assertFalse(ent.has(self.user, "ai.msgs"))
            self.assertEqual(ent.remaining(self.user, "ai.msgs"), 0)

    def test_valid_override_after_a_malformed_older_one_wins(self):
        self.override(self.f, "many")
        self.override(self.f, 4)
        self.assertEqual(ent.value(self.user, "ai.msgs"), 4)

    def test_malformed_newest_override_hides_older_valid_one(self):
        self.override(self.f, 4)
        self.override(self.f, "many")
        self.assertIsNone(ent.value(self.user, "ai.msgs"))

    def test_expired_malformed_override_is_ignored(self):
        self.override(self.f, "many", ends_at=PAST)
        self.assertEqual(ent.value(self.user, "ai.msgs"), 10)

    def test_override_can_deny(self):
        b = self.feature("sim.access", default=True)
        self.grant(self.package("p", {b: True}))
        self.override(b, False)
        self.assertFalse(ent.has(self.user, "sim.access"))
        self.assertIs(ent.value(self.user, "sim.access"), False)


class CombineRuleTests(Base):
    def two_packages(self, feat, a, b):
        self.grant(self.package("pa", {feat: a}))
        self.grant(self.package("pb", {feat: b}))

    def test_max(self):
        f = self.feature("k", "int", "max")
        self.two_packages(f, 5, 20)
        self.assertEqual(ent.value(self.user, "k"), 20)

    def test_sum(self):
        f = self.feature("k", "int", "sum")
        self.two_packages(f, 5, 20)
        self.assertEqual(ent.value(self.user, "k"), 25)

    def test_or(self):
        f = self.feature("k", "bool", "or")
        self.two_packages(f, False, True)
        self.assertTrue(ent.has(self.user, "k"))

    def test_or_all_false(self):
        f = self.feature("k", "bool", "or")
        self.two_packages(f, False, False)
        self.assertFalse(ent.has(self.user, "k"))

    def test_override_rule_packages_take_highest_and_user_override_wins(self):
        f = self.feature("k", "int", "override")
        self.two_packages(f, 5, 20)
        self.assertEqual(ent.value(self.user, "k"), 20)
        self.override(f, 2)
        self.assertEqual(ent.value(self.user, "k"), 2)

    def test_unlimited_is_null(self):
        f = self.feature("k", "int", "sum")
        self.two_packages(f, 5, -1)
        self.assertEqual(ent.value(self.user, "k"), math.inf)
        self.assertIsNone(ent.remaining(self.user, "k"))
        self.assertTrue(ent.has(self.user, "k"))

    def test_unlimited_with_max(self):
        f = self.feature("k", "int", "max")
        self.two_packages(f, 5, -1)
        self.assertEqual(ent.value(self.user, "k"), math.inf)

    def test_other_negative_and_null_are_malformed(self):
        f = self.feature("k", "int", default=3)
        self.override(f, -2)
        self.assertIsNone(ent.value(self.user, "k"))  # a bad override denies (M2)
        EntitlementOverride.objects.all().delete()
        self.override(f, False)
        self.assertIsNone(ent.value(self.user, "k"))
        EntitlementOverride.objects.all().delete()
        self.grant(self.package("p", {f: -2}))  # a bad package value is skipped, default applies
        self.assertEqual(ent.value(self.user, "k"), 3)

    def test_zero_limit_is_not_entitled_but_known(self):
        f = self.feature("k", "int", default=0)
        self.assertFalse(ent.has(self.user, "k"))
        self.assertEqual(ent.value(self.user, "k"), 0)
        self.assertEqual(ent.remaining(self.user, "k"), 0)
        self.override(f, 1)
        self.assertTrue(ent.has(self.user, "k"))

    def test_remaining_for_int_and_bool(self):
        f = self.feature("n", "int")
        self.grant(self.package("p", {f: 12}))
        self.feature("b", default=True)
        self.assertEqual(ent.remaining(self.user, "n"), 12)
        self.assertEqual(ent.remaining(self.user, "b"), 0)

    def test_enum(self):
        f = self.feature("tier", "enum", default="basic")
        self.assertEqual(ent.value(self.user, "tier"), "basic")
        self.grant(self.package("p", {f: "gold"}))
        self.assertEqual(ent.value(self.user, "tier"), "gold")
        self.assertTrue(ent.has(self.user, "tier"))

    def test_same_package_two_sources_sums_once_per_grant(self):
        f = self.feature("k", "int", "sum")
        pkg = self.package("p", {f: 5})
        self.grant(pkg, source="order", source_id="1")
        self.grant(pkg, source="promo", source_id="1")
        self.assertEqual(ent.value(self.user, "k"), 10)

    def test_legacy_not_double_counted_when_user_package_exists(self):
        f = self.feature("k", "int", "sum")
        plan = Plan.objects.create(code="lp", name="LP")
        pkg = self.package("p", {f: 5}, legacy_plan=plan)
        self.grant(pkg)
        Subscription.objects.create(user=self.user, plan=plan, status="active")
        self.assertEqual(ent.value(self.user, "k"), 5)

    def test_legacy_uses_newest_active_version_only(self):
        f = self.feature("k", "int", "sum")
        plan = Plan.objects.create(code="lp", name="LP")
        self.package("p", {f: 5}, legacy_plan=plan, version=1)
        self.package("p", {f: 8}, legacy_plan=plan, version=2)
        Subscription.objects.create(user=self.user, plan=plan, status="active")
        self.assertEqual(ent.value(self.user, "k"), 8)


class EnumPrecedenceTests(Base):
    """Documented in the services.entitlements docstring: override > package > default; oldest package row first."""

    def setUp(self):
        super().setUp()
        self.f = self.feature("tier", "enum", default="free")

    def test_default_when_nothing_else(self):
        self.assertEqual(ent.value(self.user, "tier"), "free")

    def test_package_beats_default(self):
        self.grant(self.package("p", {self.f: "gold"}))
        self.assertEqual(ent.value(self.user, "tier"), "gold")

    def test_override_beats_package_and_default(self):
        self.grant(self.package("p", {self.f: "gold"}))
        self.override(self.f, "silver")
        self.assertEqual(ent.value(self.user, "tier"), "silver")

    def test_two_packages_the_oldest_row_wins(self):
        self.grant(self.package("a", {self.f: "gold"}))
        self.grant(self.package("b", {self.f: "silver"}))
        self.assertEqual(ent.value(self.user, "tier"), "gold")

    def test_user_package_beats_legacy_subscription(self):
        plan = Plan.objects.create(code="lp", name="LP")
        self.package("legacy", {self.f: "bronze"}, legacy_plan=plan)  # created first, lower row id
        Subscription.objects.create(user=self.user, plan=plan, status="active")
        self.grant(self.package("p", {self.f: "gold"}))
        self.assertEqual(ent.value(self.user, "tier"), "gold")

    def test_malformed_package_value_skipped_and_empty_override_denies(self):
        self.grant(self.package("p", {self.f: ""}))
        self.assertEqual(ent.value(self.user, "tier"), "free")
        self.override(self.f, "")
        self.assertIsNone(ent.value(self.user, "tier"))


class ResolveManyTests(Base):
    def test_matches_value_for_each_key(self):
        a = self.feature("a", "int", default=2)
        b = self.feature("b", default=True)
        c = self.feature("c", "enum", default="x")
        self.grant(self.package("p", {a: 9}))
        self.override(b, False)
        got = ent.resolve_many(self.user, ["a", "b", "c", "nope"])
        self.assertEqual(got, {"a": 9, "b": False, "c": "x", "nope": None})
        for key in ("a", "b", "c", "nope"):
            self.assertEqual(got[key], ent.value(self.user, key))

    def test_four_queries_for_one_or_many_keys(self):
        feats = [self.feature(f"k{i}", "int", "sum", default=1) for i in range(8)]
        for i, f in enumerate(feats):
            self.grant(self.package(f"p{i}", {f: i}))
        plan = Plan.objects.create(code="lp", name="LP")
        self.package("legacy", {feats[0]: 5}, legacy_plan=plan)
        Subscription.objects.create(user=self.user, plan=plan, status="active")
        self.override(feats[1], 3)
        with self.assertNumQueries(4):
            one = ent.resolve_many(self.user, ["k0"])
        with self.assertNumQueries(4):
            many = ent.resolve_many(self.user, [f"k{i}" for i in range(8)] + ["nope"])
        self.assertEqual(one["k0"], 5)  # 0 from the grant + 5 legacy
        self.assertEqual(many["k1"], 3)
        self.assertEqual(many["k7"], 7)
        self.assertIsNone(many["nope"])

    def test_denied_inputs(self):
        self.feature("a", default=True)
        with self.assertNumQueries(0):
            self.assertEqual(ent.resolve_many(AnonymousUser(), ["a"]), {"a": None})
            self.assertEqual(ent.resolve_many(None, ["a"]), {"a": None})
            self.assertEqual(ent.resolve_many(self.user, []), {})
        self.assertEqual(ent.resolve_many(self.user, ["", None, 5, "a"]).get("a"), True)

    def test_other_users_rows_do_not_leak(self):
        a = self.feature("a", "int", default=1)
        self.grant(self.package("p", {a: 50}), user=self.other)
        self.override(a, 70, user=self.other)
        self.assertEqual(ent.resolve_many(self.user, ["a"]), {"a": 1})

    def test_internal_error_denies_all(self):
        from unittest import mock

        self.feature("a", default=True)
        with mock.patch("api.billing.models.FeatureDefinition.objects") as m:
            m.filter.side_effect = RuntimeError("db down")
            self.assertEqual(ent.resolve_many(self.user, ["a", "b"]), {"a": None, "b": None})


class WindowTests(Base):
    def setUp(self):
        super().setUp()
        self.f = self.feature("k", "int", default=1)
        self.pkg = self.package("p", {self.f: 50})

    def test_expired_future_and_bad_status_package_ignored(self):
        self.grant(self.pkg, source="order", source_id="a", ends_at=PAST)
        self.assertEqual(ent.value(self.user, "k"), 1)
        UserPackage.objects.all().delete()
        self.grant(self.pkg, starts_at=FUTURE)
        self.assertEqual(ent.value(self.user, "k"), 1)
        UserPackage.objects.all().delete()
        for st in ("cancelled", "expired"):
            self.grant(self.pkg, status=st, source="order", source_id=st)
        self.assertEqual(ent.value(self.user, "k"), 1)

    def test_active_window_and_grace_count(self):
        self.grant(self.pkg, ends_at=FUTURE)
        self.assertEqual(ent.value(self.user, "k"), 50)
        UserPackage.objects.all().update(status="grace")
        self.assertEqual(ent.value(self.user, "k"), 50)

    def test_open_ended_grant_counts(self):
        self.grant(self.pkg, ends_at=None)
        self.assertEqual(ent.value(self.user, "k"), 50)

    def test_grant_for_other_user_ignored(self):
        self.grant(self.pkg, user=self.other)
        self.assertEqual(ent.value(self.user, "k"), 1)

    def test_draft_package_grant_ignored(self):
        draft = self.package("d", {self.f: 70}, status="draft")
        self.grant(draft)
        self.assertEqual(ent.value(self.user, "k"), 1)

    def test_archived_package_grant_still_counts(self):
        arch = self.package("a", {self.f: 60}, status="archived")
        self.grant(arch)
        self.assertEqual(ent.value(self.user, "k"), 60)

    def test_override_windows(self):
        self.override(self.f, 9, starts_at=FUTURE)
        self.assertEqual(ent.value(self.user, "k"), 1)
        self.override(self.f, 8, ends_at=PAST)
        self.assertEqual(ent.value(self.user, "k"), 1)
        self.override(self.f, 7, starts_at=PAST, ends_at=FUTURE)
        self.assertEqual(ent.value(self.user, "k"), 7)

    def test_grant_unique_constraint(self):
        self.grant(self.pkg)
        with self.assertRaises(IntegrityError), transaction.atomic():
            self.grant(self.pkg)
        self.grant(self.pkg, source="promo")


class LegacySubscriptionTests(Base):
    def setUp(self):
        super().setUp()
        self.f = self.feature("k", "int", default=1)
        self.plan = Plan.objects.create(code="legacy", name="Legacy")

    def sub(self, **kw):
        kw.setdefault("status", "active")
        return Subscription.objects.create(user=self.user, plan=self.plan, **kw)

    def test_with_legacy_plan_mapping(self):
        self.package("m", {self.f: 30}, legacy_plan=self.plan)
        self.sub()
        self.assertEqual(ent.value(self.user, "k"), 30)

    def test_without_legacy_plan_mapping_gives_nothing(self):
        self.package("m", {self.f: 30})
        self.sub()
        self.assertEqual(ent.value(self.user, "k"), 1)

    def test_mapping_to_other_plan_gives_nothing(self):
        other = Plan.objects.create(code="o", name="O")
        self.package("m", {self.f: 30}, legacy_plan=other)
        self.sub()
        self.assertEqual(ent.value(self.user, "k"), 1)

    def test_status_and_period_match_is_current(self):
        self.package("m", {self.f: 30}, legacy_plan=self.plan)
        cases = [
            ({"status": "active"}, 30),
            ({"status": "trialing"}, 30),
            ({"status": "active", "current_period_end": FUTURE}, 30),
            ({"status": "active", "current_period_end": PAST}, 1),
            ({"status": "grace", "current_period_end": PAST}, 30),
            ({"status": "past_due"}, 1),
            ({"status": "cancelled"}, 1),
            ({"status": "expired"}, 1),
        ]
        for kw, want in cases:
            Subscription.objects.all().delete()
            s = self.sub(**kw)
            self.assertEqual(ent.value(self.user, "k"), want, kw)
            self.assertEqual(s.is_current, want == 30, kw)  # same answer as Subscription.is_current

    def test_unmapped_package_not_active_is_ignored(self):
        self.package("m", {self.f: 30}, legacy_plan=self.plan, status="draft")
        self.sub()
        self.assertEqual(ent.value(self.user, "k"), 1)

    def test_other_users_subscription_ignored(self):
        self.package("m", {self.f: 30}, legacy_plan=self.plan)
        Subscription.objects.create(user=self.other, plan=self.plan, status="active")
        self.assertEqual(ent.value(self.user, "k"), 1)


class QueryCountTests(Base):
    def test_fixed_query_counts(self):
        f = self.feature("k", "int", default=1)
        plan = Plan.objects.create(code="lp", name="LP")
        self.assertEqual(ent.value(self.user, "k"), 1)
        with self.assertNumQueries(4):
            ent.value(self.user, "k")
        # same count with rows of every kind present
        pkg = self.package("p", {f: 5}, legacy_plan=plan)
        self.grant(pkg)
        self.grant(self.package("q", {f: 6}), source="promo")
        self.override(f, 2)
        Subscription.objects.create(user=self.user, plan=plan, status="active")
        with self.assertNumQueries(4):
            ent.value(self.user, "k")
        with self.assertNumQueries(4):
            ent.has(self.user, "k")
        with self.assertNumQueries(4):
            ent.remaining(self.user, "k")

    def test_unknown_and_anonymous_counts(self):
        with self.assertNumQueries(1):
            ent.has(self.user, "nope")
        with self.assertNumQueries(0):
            ent.has(AnonymousUser(), "nope")
            ent.has(None, "nope")

    def test_count_does_not_grow_with_rows(self):
        f = self.feature("k", "int", "sum")
        for i in range(6):
            self.grant(self.package(f"p{i}", {f: 1}))
        with self.assertNumQueries(4):
            self.assertEqual(ent.value(self.user, "k"), 6)


class CourseAccessTests(Base):
    def setUp(self):
        super().setUp()
        self.category = CourseCategory.objects.create(name="Cat", slug="cat")
        self.n = 0
        self.f = self.feature(ent.COURSE_PACKAGE_FEATURE, default=False)

    def course(self, pricing_type, price):
        self.n += 1
        return Course.objects.create(
            title=f"C{self.n}", slug=f"c{self.n}", description="d", category=self.category,
            instructor=self.other, status="published", duration_hours=1,
            pricing_type=pricing_type, price=Decimal(price), currency="EGP",
        )

    def reason(self, course, user=None):
        return ent.can_access_course(user or self.user, course).reason

    def test_free_course(self):
        c = self.course("free", "0")
        with self.assertNumQueries(0):
            self.assertEqual(self.reason(c), "free")

    def test_one_time_priced_zero_matches_enroll_and_is_free(self):
        self.assertEqual(self.reason(self.course("one_time", "0")), "free")

    def test_subscription_priced_zero_is_not_free(self):
        self.assertEqual(self.reason(self.course("subscription", "0")), "locked")

    def test_paid_course_locked_without_anything(self):
        for pt in ("one_time", "subscription", "both"):
            self.assertEqual(self.reason(self.course(pt, "300")), "locked", pt)

    def test_anonymous_always_locked(self):
        for c in (self.course("free", "0"), self.course("one_time", "300")):
            self.assertEqual(self.reason(c, AnonymousUser()), "locked")
            self.assertEqual(ent.can_access_course(None, c).reason, "locked")
            self.assertFalse(ent.can_access_course(AnonymousUser(), c).allowed)

    def test_active_and_completed_enrollment_is_purchased(self):
        c = self.course("one_time", "300")
        e = CourseEnrollment.objects.create(user=self.user, course=c, status="active")
        with self.assertNumQueries(1):
            self.assertEqual(self.reason(c), "purchased")
        e.status = "completed"
        e.save()
        self.assertEqual(self.reason(c), "purchased")

    def test_dropped_enrollment_is_not_access(self):
        c = self.course("one_time", "300")
        CourseEnrollment.objects.create(user=self.user, course=c, status="dropped")
        self.assertEqual(self.reason(c), "locked")

    def test_other_users_enrollment_is_not_access(self):
        c = self.course("one_time", "300")
        CourseEnrollment.objects.create(user=self.other, course=c, status="active")
        self.assertEqual(self.reason(c), "locked")

    def test_package_unlocks_subscription_and_both_but_not_one_time(self):
        self.grant(self.package("p", {self.f: True}))
        self.assertEqual(self.reason(self.course("subscription", "300")), "package")
        self.assertEqual(self.reason(self.course("both", "300")), "package")
        self.assertEqual(self.reason(self.course("subscription", "0")), "package")
        self.assertEqual(self.reason(self.course("one_time", "300")), "locked")

    def test_legacy_subscription_unlocks_via_mapped_package(self):
        plan = Plan.objects.create(code="lp", name="LP")
        self.package("m", {self.f: True}, legacy_plan=plan)
        Subscription.objects.create(user=self.user, plan=plan, status="active")
        self.assertEqual(self.reason(self.course("both", "300")), "package")

    def test_expired_package_does_not_unlock(self):
        self.grant(self.package("p", {self.f: True}), ends_at=PAST)
        self.assertEqual(self.reason(self.course("both", "300")), "locked")

    def test_purchase_beats_package(self):
        self.grant(self.package("p", {self.f: True}))
        c = self.course("both", "300")
        CourseEnrollment.objects.create(user=self.user, course=c, status="active")
        self.assertEqual(self.reason(c), "purchased")

    def test_locked_query_count_is_fixed(self):
        c = self.course("both", "300")
        with self.assertNumQueries(8):  # RQ-104c: +3 bundle ownership queries
            self.assertEqual(self.reason(c), "locked")
        self.grant(self.package("p", {self.f: True}))
        with self.assertNumQueries(8):  # RQ-104c: +3 bundle ownership queries
            self.assertEqual(self.reason(c), "package")

    def test_decision_has_empty_upsell(self):
        self.assertEqual(ent.can_access_course(self.user, self.course("both", "300")).upsell, [])


class NoRewriteTests(Base):
    def test_resolving_changes_no_existing_rows(self):
        f = self.feature(ent.COURSE_PACKAGE_FEATURE)
        plan = Plan.objects.create(code="lp", name="LP")
        sub = Subscription.objects.create(user=self.user, plan=plan, status="active")
        cat = CourseCategory.objects.create(name="Cat", slug="cat")
        c = Course.objects.create(
            title="C", slug="c", description="d", category=cat, instructor=self.other,
            status="published", duration_hours=1, pricing_type="both", price=Decimal("300"), currency="EGP",
        )
        en = CourseEnrollment.objects.create(user=self.user, course=c, status="active")
        before = (sub.updated_at, sub.status, en.updated_at, en.status)
        ent.can_access_course(self.user, c)
        ent.has(self.user, f.key)
        sub.refresh_from_db()
        en.refresh_from_db()
        self.assertEqual(before, (sub.updated_at, sub.status, en.updated_at, en.status))
        self.assertEqual((UserPackage.objects.count(), EntitlementOverride.objects.count()), (0, 0))

    # Views that call the seam on purpose (slice 2, behind entitlements.enforce). Add one line per wired view.
    WIRED_VIEWS = (
        "api/ai_workspace/views.py",
        "api/ai_coach/views.py",  # P13B-S2-T02: coach chat, tutor help, tutor message
        "api/practice/views.py",  # P13B-S2-T04: practice submit (practice.items_per_day)
        "api/practice/views_v2.py",  # P13B-S2-T04: practice v2 attempt (practice.items_per_day)
        "services/certificate_service.py",  # P13B-S2-T06: certificate issue (cert.completion)
        "api/courses/access_gate.py",  # P13B T5-T7, S2-T07/T08: enrol and course reads (can_access_course)
        "api/courses/management/commands/check_course_access_readiness.py",  # RQ-104b: read-only readiness report
        "api/courses/tests_access_gate_rest.py",  # RQ-104b: patches can_access_course in tests
        "api/sandbox/views.py",  # P13B-S2-T05: sandbox execute (labs.code)
        "api/simulations/experience/sim_access.py",  # sim advisor/forecast consult limit (P05)
    )

    def test_resolver_is_not_imported_by_live_code(self):
        import pathlib
        import re

        root = pathlib.Path(__file__).resolve().parents[2]
        hits = []
        for path in root.rglob("*.py"):
            rel = path.relative_to(root).as_posix()
            if rel.startswith(("services/entitlements", "api/billing/tests", "api/billing/migrations")) or rel in self.WIRED_VIEWS:
                continue
            # The staff user drawer only shows what the resolver says. It gates nothing (owner order 2026-12-07).
            if rel == "api/billing/views_admin.py":
                continue
            if "/venv" in rel or rel.startswith(("venv", ".venv")):
                continue
            if re.search(r"services(\.| import )entitlements|import entitlements", path.read_text(errors="ignore")):
                hits.append(rel)
        self.assertEqual(hits, [])
