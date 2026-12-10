"""AI cost control B: the read/report API (sums, caps, EGP, projection, top N, CSV, permissions)."""

from datetime import datetime, timedelta, timezone as dt_tz
from decimal import Decimal
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.utils import timezone
from rest_framework.test import APIClient

from api.admin_ai.models import AICostControl, AIFeatureGroup, AILimit, AILimitAlert
from api.billing.models import Package, UserPackage
from api.core.models import AIUsageLog
from services import ai_cost_report as rep
from services import ai_limits
from services.ai_service import TaskType

User = get_user_model()
R = "/api/v1/admin/ai-control/reports/"
COACH = TaskType.LEARNING_COACH.value
NOVA_PRO = "amazon.nova-pro-v1:0"
ROUTES = ("summary/", "breakdown/", "breakdown.csv?by=user", "projection/", "alerts/")


def use(user=None, feature=COACH, cost="0.50", tokens=10, program=None, cohort=None, model=NOVA_PRO, n=1, at=None):
    for _ in range(n):
        row = AIUsageLog.objects.create(
            feature=feature, model_id=model, total_tokens=tokens, input_tokens=tokens, output_tokens=0,
            cost_usd=None if cost is None else Decimal(cost), user=user, program_id=program, cohort_id=cohort,
        )
        if at:
            AIUsageLog.objects.filter(pk=row.pk).update(created_at=at)


def cap(level="global", target="", metric="cost_usd", amount=1, period="month", **kw):
    row = AILimit.objects.create(level=level, target=target, metric=metric, amount=amount, period=period, **kw)
    ai_limits.flush()
    return row


class Base(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.root = User.objects.create_superuser(email="root@t.local", password="pw12345!")
        cls.staff = User.objects.create_user(email="staff@t.local", password="pw12345!", is_staff=True)
        cls.learner = User.objects.create_user(email="l@t.local", password="pw12345!")
        cls.u1 = User.objects.create_user(email="u1@t.local", password="pw12345!")
        cls.u2 = User.objects.create_user(email="u2@t.local", password="pw12345!")

    def setUp(self):
        cache.clear()
        self.c = APIClient()
        self.c.force_authenticate(self.root)

    def get(self, path, **params):
        return self.c.get(R + path, params)


class SumTests(Base):
    def test_sums_match_the_log_across_levels(self):
        use(self.u1, n=2, cost="0.25", tokens=100, cohort=7, program=3)
        use(self.u2, feature="evaluation:translation", cost="1.00", tokens=50, program=3)
        use(None, feature="evaluation", cost="2.00", tokens=5)
        r = self.get("breakdown/", top=10).json()
        self.assertEqual(r["totals"]["usd"], 3.5)
        b = r["breakdown"]
        for dim in ("feature", "user"):
            self.assertAlmostEqual(sum(x["usd"] for x in b[dim]["rows"]), 3.5, places=6, msg=dim)
            self.assertEqual(sum(x["calls"] for x in b[dim]["rows"]), 4, dim)
            self.assertEqual(sum(x["tokens"] for x in b[dim]["rows"]), 255, dim)
        feat = {x["key"]: x["usd"] for x in b["feature"]["rows"]}
        self.assertEqual(feat, {"masar_chat": 0.5, "translation": 1.0, "ai_grading": 2.0})
        self.assertEqual({x["key"]: x["usd"] for x in b["cohort"]["rows"]}, {7: 0.5})
        self.assertEqual({x["key"]: x["usd"] for x in b["program"]["rows"]}, {3: 1.5})
        users = {x["key"]: x["usd"] for x in b["user"]["rows"]}
        self.assertEqual(users, {self.u1.id: 0.5, self.u2.id: 1.0, None: 2.0})

    def test_old_row_without_cost_uses_tokens_times_list_price(self):
        from services.ai_budget import _prices

        p_in, _p_out = _prices()[NOVA_PRO]
        use(self.u1, cost=None, tokens=2000)
        r = self.get("breakdown/", by="user").json()
        self.assertAlmostEqual(r["totals"]["usd"], 2 * p_in, places=6)

    def test_package_dimension_uses_the_active_package(self):
        pkg = Package.objects.create(code="free", name="Free", status="active")
        UserPackage.objects.create(user=self.u1, package=pkg)
        use(self.u1, cost="0.40")
        use(self.u2, cost="0.10")
        rows = {x["key"]: x["usd"] for x in self.get("breakdown/", by="package").json()["breakdown"]["package"]["rows"]}
        self.assertEqual(rows, {"free": 0.4, None: 0.1})

    def test_rows_name_the_limits_that_apply(self):
        pkg = Package.objects.create(code="pro", name="Pro", status="active")
        UserPackage.objects.create(user=self.u1, package=pkg)
        use(self.u1, cohort=7, program=3)
        ids = {
            "feature": cap("feature", "masar_chat").pk, "user": cap("user", str(self.u1.id), amount=5).pk,
            "package": cap("package", "pro", amount=5).pk, "cohort": cap("cohort", "7").pk,
            "program": cap("program", "3").pk,
        }
        b = self.get("breakdown/").json()["breakdown"]
        for dim, pk in ids.items():
            self.assertEqual(b[dim]["rows"][0]["limit_ids"], [pk], dim)

    def test_only_the_asked_period_is_counted(self):
        old = timezone.now() - timedelta(days=40)
        use(self.u1, cost="9.00", at=old)
        use(self.u1, cost="1.00")
        self.assertEqual(self.get("breakdown/").json()["totals"]["usd"], 1.0)
        d = old.date().isoformat()
        self.assertEqual(self.get("breakdown/", **{"from": d, "to": d}).json()["totals"]["usd"], 9.0)

    def test_query_count_does_not_grow_with_rows(self):
        use(self.u1)
        self.get("breakdown/")  # warm the 60 s config cache so both counts are comparable
        with CaptureQueriesContext(connection) as few:
            self.get("breakdown/")
        for i in range(8):
            u = User.objects.create_user(email=f"x{i}@t.local", password="pw12345!")
            use(u, cohort=i + 1, program=i + 1)
        with CaptureQueriesContext(connection) as many:
            self.get("breakdown/")
        self.assertEqual(len(few), len(many))


class SummaryTests(Base):
    def test_today_month_and_pct_against_caps(self):
        use(self.u1, cost="0.25", tokens=40)
        use(self.u1, cost="3.00", at=timezone.now().replace(day=1, hour=0, minute=1) - timedelta(days=1))  # last month
        g = cap("global", amount=1, thresholds=[50])
        f = cap("feature", "masar_chat", metric="messages", amount=4, period="day")
        c = self.get("summary/").json()
        self.assertEqual(c["time_zone"], "UTC")
        self.assertEqual((c["today"]["usd"], c["today"]["tokens"], c["today"]["calls"]), (0.25, 40, 1))
        self.assertEqual(c["month"]["usd"], 0.25)
        rows = {x["limit_id"]: x for x in c["caps"]}
        self.assertEqual((rows[g.pk]["used"], rows[g.pk]["pct"], rows[g.pk]["state"]), (0.25, 25.0, "ok"))
        self.assertEqual((rows[f.pk]["used"], rows[f.pk]["pct"]), (1.0, 25.0))
        use(self.u1, cost="0.30")
        cache.clear()
        ai_limits.flush()
        again = {x["limit_id"]: x for x in self.get("summary/").json()["caps"]}
        self.assertEqual((again[g.pk]["pct"], again[g.pk]["state"]), (55.0, "alert"))
        use(self.u1, cost="1.00")
        ai_limits.flush()
        over = {x["limit_id"]: x for x in self.get("summary/").json()["caps"]}
        self.assertEqual(over[g.pk]["state"], "over")

    def test_package_cap_is_per_user_and_has_no_total(self):
        Package.objects.create(code="free", name="Free", status="active")
        x = cap("package", "free", amount=3)
        row = next(i for i in self.get("summary/").json()["caps"] if i["limit_id"] == x.pk)
        self.assertEqual((row["per_user"], row["used"], row["pct"]), (True, None, None))

    def test_floor_and_needs_global_cap(self):
        c = self.get("summary/").json()
        self.assertTrue(c["needs_global_cap"])
        self.assertEqual(c["env_floor"]["daily"]["env"], "AI_DAILY_CALL_MAX")
        self.assertIn("highest_user_id", c["env_floor"]["user"])
        cap("global")
        self.assertFalse(self.get("summary/").json()["needs_global_cap"])

    def test_egp_null_without_a_rate_and_correct_with_one(self):
        use(self.u1, cost="1.50")
        c = self.get("summary/").json()
        self.assertIsNone(c["today"]["egp"])
        self.assertFalse(c["egp_available"])
        from api.payments.models import ExchangeRate

        ExchangeRate.objects.create(quote_currency="USD", rate=Decimal("0.02"), source="manual",
                                    fetched_at=timezone.now(), is_active=True)
        c = self.get("summary/").json()
        self.assertEqual(Decimal(c["today"]["egp"]), Decimal("75.00"))
        self.assertEqual(Decimal(self.get("breakdown/", by="user").json()["totals"]["egp"]), Decimal("75.00"))
        AICostControl.objects.update_or_create(pk=1, defaults={"show_egp": False})
        self.assertIsNone(self.get("summary/").json()["today"]["egp"])


class ProjectionTests(Base):
    def test_linear_from_month_to_date(self):
        now = datetime(2026, 12, 11, 12, 0, tzinfo=dt_tz.utc)  # 10.5 days into a 31-day month
        use(self.u1, cost="2.10", tokens=21, at=datetime(2026, 12, 3, tzinfo=dt_tz.utc))
        use(self.u1, cost="9.00", at=datetime(2026, 11, 30, tzinfo=dt_tz.utc))  # last month, not counted
        g = cap("global", amount=5)
        p = rep.projection(now)
        self.assertEqual(p["elapsed_days"], 10.5)
        self.assertEqual(p["days_in_month"], 31)
        self.assertEqual(p["month_to_date"]["usd"], 2.1)
        self.assertAlmostEqual(p["projected_month_end"]["usd"], 6.2, places=6)
        self.assertEqual(p["projected_month_end"]["tokens"], 62)
        self.assertFalse(p["low_confidence"])
        self.assertIn("linear", p["method"])
        self.assertEqual(p["against_global_month_caps"][0]["limit_id"], g.pk)
        self.assertTrue(p["against_global_month_caps"][0]["will_exceed"])
        self.assertEqual(p["against_global_month_caps"][0]["projected_pct"], 124.0)

    def test_first_hours_are_low_confidence_and_empty_month_is_zero(self):
        p = rep.projection(datetime(2026, 12, 1, 6, 0, tzinfo=dt_tz.utc))
        self.assertTrue(p["low_confidence"])
        self.assertEqual(p["projected_month_end"]["usd"], 0.0)

    def test_endpoint(self):
        use(self.u1)
        r = self.get("projection/").json()
        self.assertEqual(r["time_zone"], "UTC")
        self.assertIn("method", r)


class TopNAndDatesTests(Base):
    def test_top_n_is_bounded_and_flags_the_cut(self):
        for i in range(5):
            u = User.objects.create_user(email=f"t{i}@t.local", password="pw12345!")
            use(u, cost=str(1 + i))
        r = self.get("breakdown/", by="user", top=2).json()["breakdown"]["user"]
        self.assertEqual([x["usd"] for x in r["rows"]], [5.0, 4.0])
        self.assertTrue(r["truncated"])
        self.assertFalse(self.get("breakdown/", by="user", top=5).json()["breakdown"]["user"]["truncated"])

    def test_bad_parameters_are_400(self):
        for q in (
            {"top": 0}, {"top": 101}, {"top": "x"}, {"by": "nope"}, {"from": "2026-13-01"}, {"to": "yesterday"},
            {"from": "2026-12-05", "to": "2026-12-01"}, {"from": "2020-01-01", "to": "2026-12-01"},
        ):
            for path in ("breakdown/", "alerts/"):
                if path == "alerts/" and set(q) <= {"top", "by"}:
                    continue
                with self.subTest(path=path, q=q):
                    self.assertEqual(self.get(path, **q).status_code, 400)

    def test_csv_needs_exactly_one_dimension(self):
        self.assertEqual(self.c.get(R + "breakdown.csv").status_code, 400)
        self.assertEqual(self.c.get(R + "breakdown.csv?by=user,feature").status_code, 400)


class AlertTests(Base):
    def test_alert_rows_in_the_period(self):
        lim = cap("global", amount=1, thresholds=[50])
        a = AILimitAlert.objects.create(limit=lim, period_key="2026-12", threshold=50, used=Decimal("0.6"))
        AILimitAlert.objects.create(floor="AI_DAILY_CALL_MAX", period_key="2026-12-01", threshold=80, used=1200)
        old = AILimitAlert.objects.create(limit=lim, period_key="2026-01", threshold=50, used=Decimal("0.6"))
        AILimitAlert.objects.filter(pk=old.pk).update(fired_at=timezone.now() - timedelta(days=90))
        r = self.get("alerts/").json()
        self.assertEqual(sorted(x["id"] for x in r["results"]) , sorted([a.pk, a.pk + 1]))
        by_id = {x["id"]: x for x in r["results"]}
        self.assertEqual(by_id[a.pk]["limit"]["level"], "global")
        self.assertEqual(by_id[a.pk + 1]["floor"], "AI_DAILY_CALL_MAX")
        self.assertFalse(r["truncated"])
        d = (timezone.now() - timedelta(days=90)).date().isoformat()
        self.assertEqual([x["id"] for x in self.get("alerts/", **{"from": d, "to": d}).json()["results"]], [old.pk])


class CsvTests(Base):
    def test_csv_guards_formulas_and_lists_limit_ids(self):
        AIFeatureGroup.objects.filter(key="masar_chat").update(name_en="=HYPERLINK(1)")
        use(self.u1, cost="0.50")
        lim = cap("feature", "masar_chat")
        r = self.c.get(R + "breakdown.csv?by=feature")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r["X-Rows-Cut"], "false")
        self.assertTrue(r["Content-Type"].startswith("text/csv"))
        lines = r.content.decode().strip().split("\r\n")
        self.assertEqual(lines[0], "dimension,key,label,cost_usd,tokens,calls,limit_ids")
        self.assertEqual(lines[1], f"feature,masar_chat,'=HYPERLINK(1),0.500000,10,1,{lim.pk}")

    def test_csv_row_cap_and_cut_note(self):
        for i in range(3):
            u = User.objects.create_user(email=f"c{i}@t.local", password="pw12345!")
            use(u, cost=str(1 + i))
        with mock.patch.object(rep, "CSV_MAX_ROWS", 2):
            r = self.c.get(R + "breakdown.csv?by=user")
        lines = r.content.decode().strip().split("\r\n")
        self.assertEqual(r["X-Rows-Cut"], "true")
        self.assertEqual(len(lines), 1 + 2 + 1)
        self.assertTrue(lines[-1].startswith("# CUT"))

    def test_csv_safe_blocks_leading_formula_characters(self):
        for bad in ("=1+1", "+1", "-1", "@x", "\tx"):
            self.assertTrue(rep.csv_safe(bad).startswith("'"), bad)
        self.assertEqual(rep.csv_safe("ok"), "ok")


class PermissionTests(Base):
    def test_anonymous_learner_and_staff_refused_superuser_allowed(self):
        for route in ROUTES:
            with self.subTest(route=route):
                self.assertIn(APIClient().get(R + route).status_code, (401, 403))
                for who in (self.learner, self.staff):  # view_usage is Super Admin only today
                    c = APIClient()
                    c.force_authenticate(who)
                    self.assertEqual(c.get(R + route).status_code, 403, (route, who))
                self.assertEqual(self.c.get(R + route).status_code, 200, route)

    def test_reads_only(self):
        for route in ROUTES:
            for method in ("post", "put", "patch", "delete"):
                r = getattr(self.c, method)(R + route, {}, format="json")
                self.assertIn(r.status_code, (403, 405), (method, route))
        self.assertEqual(AILimit.objects.count(), 0)
