"""
Tier assignment + management command tests.

Guarantees:
  * every paid course ends on one of the six approved price points
  * the catalog gets a VARIED, balanced distribution (not one price for all)
  * similar courses get the same price; harder/longer/bigger/higher-value cost more
  * free courses stay free (unless --include-free); legacy rows are repaired
  * dry-run writes nothing; apply is audited, idempotent and rollback-able
  * enrollments, orders and course content are never modified
"""
import json
import tempfile
from decimal import Decimal
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.core.management import call_command
from django.test import SimpleTestCase, TestCase, override_settings

from api.core.models import AdminAuditLog
from api.courses import pricing_tiers
from api.courses.models import Course, CourseCategory, CourseEnrollment
from api.courses.pricing_ops import audit_catalog
from api.payments.models import Order

User = get_user_model()
LADDER = (200, 250, 300, 350, 400, 450)
LOCMEM = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}


class SpreadTest(SimpleTestCase):
    def test_equal_scores_share_a_price(self):
        out = pricing_tiers.spread_over_ladder([(1, 5.0), (2, 5.0), (3, 5.0), (4, 5.0)])
        self.assertEqual(len(set(out.values())), 1)

    def test_prices_are_monotonic_in_score(self):
        scored = [(i, float(i)) for i in range(1, 41)]
        out = pricing_tiers.spread_over_ladder(scored)
        prices = [out[i] for i in range(1, 41)]
        self.assertEqual(prices, sorted(prices))
        self.assertEqual(set(prices), set(LADDER))

    def test_target_shares_for_forty_courses(self):
        out = pricing_tiers.spread_over_ladder([(i, float(i)) for i in range(40)])
        counts = [list(out.values()).count(p) for p in LADDER]
        self.assertEqual(counts, [6, 8, 8, 8, 6, 4])

    def test_tiny_catalogs_do_not_crash(self):
        self.assertEqual(pricing_tiers.spread_over_ladder([]), {})
        self.assertIn(pricing_tiers.spread_over_ladder([(1, 3.0)])[1], LADDER)
        two = pricing_tiers.spread_over_ladder([(1, 1.0), (2, 9.0)])
        self.assertLess(two[1], two[2])


class CatalogMixin:
    def build_catalog(self):
        # No Redis in the test environment: Course post_save signals enqueue jobs via
        # django_rq, so use a mock queue (same approach as api/courses/tests.py).
        patcher = patch("django_rq.get_queue")
        patcher.start()
        self.addCleanup(patcher.stop)

        self.instructor = User.objects.create_user(email="i@t.com", password="pw12345!", first_name="I", last_name="N")
        self.student = User.objects.create_user(email="s@t.com", password="pw12345!")
        self.tech = CourseCategory.objects.create(name="Technology", slug="technology")
        self.soft = CourseCategory.objects.create(name="Soft Skills", slug="soft-skills")
        self.biz = CourseCategory.objects.create(name="Business", slug="business")
        cats = [self.tech, self.biz, self.soft]
        diffs = ["beginner", "intermediate", "advanced"]
        self.paid = []
        for i in range(36):
            self.paid.append(self.make(
                f"p-{i}", "49.00", "one_time", cats[i % 3],
                difficulty=diffs[(i // 3) % 3], duration_hours=2 + (i * 7) % 18, total_cards=10 + (i * 13) % 150,
            ))
        self.free = [self.make(f"f-{i}", "0.00", "free", self.soft, difficulty="beginner") for i in range(4)]

    def make(self, slug, price, ptype, cat, currency="EGP", **kw):
        return Course.objects.create(
            title=f"Course {slug}", slug=slug, description="Original description", category=cat,
            instructor=self.instructor, status=kw.pop("status", "published"),
            duration_hours=kw.pop("duration_hours", 5), pricing_type=ptype,
            price=Decimal(price), currency=currency, **kw,
        )

    def prices(self):
        return {c.slug: c for c in Course.objects.all()}


@patch("api.payments.pricing.enforce_price_points", new=lambda: True)
class PlanTest(CatalogMixin, TestCase):
    def setUp(self):
        self.build_catalog()

    def plan(self, **kw):
        return pricing_tiers.plan_course_prices(Course.objects.select_related("category").order_by("id"), **kw)

    def test_every_paid_course_lands_on_an_approved_price(self):
        rows = [r for r in self.plan() if r.target_type != "free"]
        self.assertEqual(len(rows), 36)
        for r in rows:
            self.assertIn(r.target_price, LADDER, r.slug)
            self.assertIsInstance(r.target_price, int)

    def test_distribution_is_varied_and_balanced(self):
        dist = pricing_tiers.distribution(self.plan())
        self.assertEqual(sum(dist.values()), 36)
        self.assertTrue(all(count >= 1 for count in dist.values()), dist)     # all six used
        self.assertLessEqual(max(dist.values()) / 36, 0.30, dist)             # no tier dominates
        self.assertGreater(len({r.target_price for r in self.plan() if r.target_type != "free"}), 1)

    def test_plan_is_deterministic(self):
        a = [(r.course_id, r.target_price) for r in self.plan()]
        b = [(r.course_id, r.target_price) for r in self.plan()]
        self.assertEqual(a, b)

    def test_price_never_depends_on_the_current_price(self):
        before = {r.course_id: r.target_price for r in self.plan()}
        Course.objects.filter(slug__startswith="p-").update(price=Decimal("450.00"))
        after = {r.course_id: r.target_price for r in self.plan()}
        self.assertEqual(before, after)

    def test_costlier_for_more_complex_courses(self):
        rows = sorted((r for r in self.plan() if r.score is not None), key=lambda r: r.score)
        prices = [r.target_price for r in rows]
        self.assertEqual(prices, sorted(prices))                              # monotonic in score
        self.assertLess(prices[0], prices[-1])

    def test_similar_courses_get_the_same_price(self):
        twin_a = self.make("twin-a", "49.00", "one_time", self.tech, difficulty="advanced", duration_hours=12, total_cards=90)
        twin_b = self.make("twin-b", "49.00", "one_time", self.tech, difficulty="advanced", duration_hours=12, total_cards=90)
        got = {r.slug: r.target_price for r in self.plan()}
        self.assertEqual(got["twin-a"], got["twin-b"])

    def test_category_value_influences_price(self):
        hi = self.make("cat-tech", "49.00", "one_time", self.tech, difficulty="intermediate", duration_hours=8, total_cards=60)
        lo = self.make("cat-soft", "49.00", "one_time", self.soft, difficulty="intermediate", duration_hours=8, total_cards=60)
        got = {r.slug: r.target_price for r in self.plan()}
        self.assertGreaterEqual(got["cat-tech"], got["cat-soft"])

    def test_free_courses_stay_free_by_default(self):
        for r in self.plan():
            if r.slug.startswith("f-"):
                self.assertEqual((r.target_type, r.target_price, r.action), ("free", 0, "keep"))

    def test_include_free_prices_them(self):
        rows = {r.slug: r for r in self.plan(include_free=True)}
        for i in range(4):
            self.assertIn(rows[f"f-{i}"].target_price, LADDER)
            self.assertEqual(rows[f"f-{i}"].target_type, "one_time")

    def test_legacy_and_broken_rows_are_repaired(self):
        legacy = self.make("legacy", "300.00", "paid", self.tech)
        fractional = self.make("frac", "49.50", "one_time", self.tech)
        zero = self.make("zero", "0.00", "one_time", self.tech)
        usd = self.make("usd", "12.00", "one_time", self.tech, currency="USD")
        stray = self.make("stray", "99.00", "free", self.soft)
        rows = {r.slug: r for r in self.plan()}
        for slug in ("legacy", "frac", "zero", "usd"):
            self.assertIn(rows[slug].target_price, LADDER, slug)
            self.assertEqual(rows[slug].target_type, "one_time", slug)
            self.assertEqual(rows[slug].action, "update", slug)
        self.assertEqual((rows["stray"].target_type, rows["stray"].target_price), ("free", 0))
        self.assertEqual(rows["stray"].action, "update")

    def test_only_invalid_keeps_valid_prices(self):
        good = self.make("good-450", "450.00", "one_time", self.soft, difficulty="beginner", duration_hours=1, total_cards=1)
        rows = {r.slug: r for r in self.plan(only_invalid=True)}
        self.assertEqual((rows["good-450"].target_price, rows["good-450"].action), (450, "keep"))
        self.assertEqual(rows["p-0"].action, "update")                       # 49 EGP is invalid

    def test_subscription_courses_are_left_alone(self):
        sub = self.make("sub", "0.00", "subscription", self.tech)
        row = {r.slug: r for r in self.plan()}["sub"]
        self.assertEqual(row.action, "skip")


@override_settings(CACHES=LOCMEM)
@patch("api.payments.pricing.enforce_price_points", new=lambda: True)
class CommandTest(CatalogMixin, TestCase):
    def setUp(self):
        cache.clear()
        self.build_catalog()
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def run_cmd(self, *args, **opts):
        out = StringIO()
        call_command("apply_course_price_tiers", *args, stdout=out, backup_dir=self.tmp.name, **opts)
        return out.getvalue()

    def snapshot(self):
        return {c.pk: (c.pricing_type, str(c.price), c.currency) for c in Course.objects.all()}

    def test_dry_run_changes_nothing(self):
        before = self.snapshot()
        text = self.run_cmd()
        self.assertIn("DRY RUN", text)
        self.assertEqual(self.snapshot(), before)
        self.assertEqual(list(Path(self.tmp.name).iterdir()), [])             # no snapshot written either
        self.assertEqual(AdminAuditLog.objects.filter(model_name="Course").count(), 0)

    def test_apply_makes_the_whole_catalog_valid(self):
        self.assertGreater(audit_catalog()["invalid_count"], 0)
        self.run_cmd(apply=True)
        report = audit_catalog()
        self.assertEqual(report["invalid_count"], 0)
        self.assertEqual(report["total"], 40)
        self.assertEqual(report["free"], 4)
        self.assertEqual(report["paid_valid"], 36)
        self.assertEqual(sum(report["distribution"].values()), 36)
        for c in Course.objects.exclude(pricing_type="free"):
            self.assertIn(c.price, [Decimal(p) for p in LADDER], c.slug)
            self.assertEqual(c.price % 1, 0, c.slug)                           # whole number
            self.assertEqual(c.currency, "EGP")
        self.assertEqual(Course.objects.filter(pricing_type="free", price=0).count(), 4)

    def test_apply_is_audited_and_writes_a_snapshot(self):
        self.run_cmd(apply=True)
        snaps = list(Path(self.tmp.name).glob("course_prices_*.json"))
        self.assertEqual(len(snaps), 1)
        data = json.loads(snaps[0].read_text())
        self.assertEqual(len(data["courses"]), 40)
        self.assertEqual(AdminAuditLog.objects.filter(model_name="Course", action="update").count(), 36)

    def test_apply_is_idempotent(self):
        self.run_cmd(apply=True)
        after_first = self.snapshot()
        audit_rows = AdminAuditLog.objects.count()
        out = self.run_cmd(apply=True)
        self.assertEqual(self.snapshot(), after_first)
        self.assertEqual(AdminAuditLog.objects.count(), audit_rows)           # no churn
        self.assertIn("Updated 0 course(s)", out)

    def test_apply_does_not_touch_content_enrollments_or_orders(self):
        course = Course.objects.get(slug="p-3")
        CourseEnrollment.objects.create(user=self.student, course=course, status="active")
        order = Order.objects.create(
            user=self.student, item_type="course", course=course,
            amount=Decimal("49.00"), currency="EGP", provider="manual", status="paid",
        )
        titles = {c.pk: (c.title, c.description, c.status, c.slug) for c in Course.objects.all()}
        self.run_cmd(apply=True)
        self.assertEqual({c.pk: (c.title, c.description, c.status, c.slug) for c in Course.objects.all()}, titles)
        self.assertTrue(CourseEnrollment.objects.filter(user=self.student, course=course).exists())
        order.refresh_from_db()
        self.assertEqual((order.amount, order.status), (Decimal("49.00"), "paid"))

    def test_rollback_restores_original_values_exactly(self):
        legacy = self.make("legacy-x", "49.50", "paid", self.tech, currency="USD")
        before = self.snapshot()
        self.run_cmd(apply=True)
        self.assertNotEqual(self.snapshot(), before)
        snap = next(Path(self.tmp.name).glob("course_prices_*.json"))
        out = StringIO()
        call_command("apply_course_price_tiers", rollback=str(snap), stdout=out)
        self.assertEqual(self.snapshot(), before)                              # incl. the invalid legacy row
        self.assertIn("Restored", out.getvalue())

    def test_rollback_with_missing_file_fails_cleanly(self):
        from django.core.management.base import CommandError
        with self.assertRaises(CommandError):
            call_command("apply_course_price_tiers", rollback="/nope/none.json")

    def test_include_free_flag_prices_free_courses(self):
        self.run_cmd(apply=True, include_free=True)
        self.assertEqual(Course.objects.filter(pricing_type="free").count(), 0)
        self.assertEqual(audit_catalog()["invalid_count"], 0)

    def test_audit_command_reports_and_can_fail(self):
        out = StringIO()
        with self.assertRaises(SystemExit) as cm:
            call_command("audit_course_prices", "--fail-on-invalid", stdout=out)
        self.assertEqual(cm.exception.code, 1)
        self.assertIn("INVALID", out.getvalue())
        self.run_cmd(apply=True)
        out = StringIO()
        call_command("audit_course_prices", "--fail-on-invalid", stdout=out)      # now clean: no exit
        out = StringIO()
        call_command("audit_course_prices", "--json", stdout=out)
        report = json.loads(out.getvalue())
        self.assertEqual(report["invalid_count"], 0)
        self.assertEqual(report["total"], 40)

    def test_apply_invalidates_the_catalog_cache(self):
        from api.payments.pricing import get_catalog_cache_version
        v0 = get_catalog_cache_version()
        self.run_cmd(apply=True)
        self.assertGreater(get_catalog_cache_version(), v0)
