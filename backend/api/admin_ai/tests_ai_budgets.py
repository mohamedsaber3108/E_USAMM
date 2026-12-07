"""P18 T12: staff budgets (USD, tokens, calls), enforced before a call, with alerts."""

from datetime import timedelta
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from api.admin_ai.models import AIBudget
from api.core.models import AdminAuditLog, AIUsageLog
from services import ai_budget
from services.ai_service import AIService, BedrockClient, TaskType

User = get_user_model()
BASE = "/api/v1/admin/ai-control/"
TASK = TaskType.LEARNING_COACH
NOVA_PRO = "amazon.nova-pro-v1:0"  # 0.0008 USD per 1K in, 0.0032 per 1K out


def log(tokens=0, feature=TASK.value, model=NOVA_PRO, tin=None, tout=None, days_ago=0):
    row = AIUsageLog.objects.create(
        feature=feature, model_id=model, input_tokens=tokens if tin is None else tin,
        output_tokens=0 if tout is None else tout,
        total_tokens=tokens if tin is None else tin + (tout or 0),
    )
    if days_ago:
        AIUsageLog.objects.filter(pk=row.pk).update(created_at=timezone.now() - timedelta(days=days_ago))
    return row


def budget(scope="global", period="daily", **over):
    return AIBudget.objects.create(scope=scope, period=period, **over)


class Base(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.root = User.objects.create_superuser(email="root@t.local", password="pw12345!")
        cls.staff = User.objects.create_user(email="staff@t.local", password="pw12345!", is_staff=True)

    def setUp(self):
        self.c = APIClient()
        self.c.force_authenticate(self.root)


class EnforcementTests(Base):
    def call(self, method="_call_api", task=TASK):
        model = mock.Mock(return_value="a real answer")
        with mock.patch.object(BedrockClient, "invoke_model", model):
            return getattr(AIService(), method)("hello", task_type=task), model

    def test_no_budget_means_unlimited(self):
        log(10**9)
        self.assertEqual(AIBudget.objects.count(), 0)  # nothing is seeded
        text, model = self.call()
        self.assertEqual(text, "a real answer")
        self.assertEqual(model.call_count, 1)

    def test_breach_refuses_with_friendly_text_and_no_model_call(self):
        budget(max_tokens=100)
        log(100)
        for method in ("_call_api", "_call_api_with_fallback"):
            with self.subTest(method=method):
                text, model = self.call(method)
                self.assertEqual(text, ai_budget.BUDGET_REACHED_TEXT)
                model.assert_not_called()
        self.assertIn("usage limit", ai_budget.BUDGET_REACHED_TEXT)
        self.assertIn("المساعد الذكي", ai_budget.BUDGET_REACHED_TEXT)

    def test_below_the_limit_the_call_goes_ahead(self):
        budget(max_tokens=100)
        log(99)
        text, model = self.call()
        self.assertEqual(text, "a real answer")

    def test_invoke_model_makes_no_bedrock_call_on_breach(self):
        budget(max_calls=1)
        log(5)
        fake = mock.Mock()
        with mock.patch.object(BedrockClient, "client", new_callable=mock.PropertyMock, return_value=fake):
            self.assertEqual(BedrockClient().invoke_model("m", "hi", feature=TASK.value), "")
        fake.converse.assert_not_called()

    def test_task_budget_blocks_only_that_task(self):
        budget(scope=TASK.value, max_tokens=10)
        log(10)
        self.assertEqual(self.call()[0], ai_budget.BUDGET_REACHED_TEXT)
        text, model = self.call(task=TaskType.COURSE_GENERATION)
        self.assertEqual(text, "a real answer")

    def test_usd_budget_uses_token_prices(self):
        log(tin=1000, tout=1000)  # 0.0008 + 0.0032 = 0.004 USD
        self.assertEqual(ai_budget.spend("global", "daily")["usd"], 0.004)
        b = budget(max_usd="0.01")
        self.assertEqual(ai_budget._status(b, ai_budget.spend("global", "daily"))["pct"]["usd"], 40.0)
        self.assertIsNone(ai_budget.breach(TASK.value))
        AIBudget.objects.filter(pk=b.pk).update(max_usd="0.00")  # a limit of 0 blocks everything
        self.assertEqual(ai_budget.breach(TASK.value), {"scope": "global", "period": "daily"})

    def test_unknown_model_counts_tokens_and_zero_usd(self):
        log(tin=500, tout=500, model="some.other-model")
        self.assertEqual(ai_budget.spend("global", "daily"), {"calls": 1, "tokens": 1000, "usd": 0.0})

    def test_monthly_counts_the_month_but_daily_counts_today_only(self):
        now = timezone.now().replace(day=15, hour=12)
        AIUsageLog.objects.create(feature="x", model_id="m", total_tokens=7)
        AIUsageLog.objects.all().update(created_at=now - timedelta(days=1))
        self.assertEqual(ai_budget.spend("global", "daily", now)["tokens"], 0)
        self.assertEqual(ai_budget.spend("global", "monthly", now)["tokens"], 7)
        AIUsageLog.objects.all().update(created_at=now - timedelta(days=40))
        self.assertEqual(ai_budget.spend("global", "monthly", now)["tokens"], 0)

    def test_disabled_budget_is_ignored(self):
        budget(max_tokens=1, enabled=False)
        log(50)
        self.assertIsNone(ai_budget.breach(TASK.value))

    def test_database_error_lets_the_call_go_ahead(self):
        with mock.patch.object(AIBudget.objects, "filter", side_effect=RuntimeError("db down")):
            self.assertIsNone(ai_budget.breach(TASK.value))


class AlertTests(Base):
    def state(self, used, alert_pct=80):
        b = budget(max_tokens=100, alert_pct=alert_pct)
        log(used)
        return ai_budget.report()[0]["state"]

    def test_ok_below_the_threshold(self):
        self.assertEqual(self.state(79), "ok")

    def test_alert_at_the_threshold_and_still_allowed(self):
        self.assertEqual(self.state(80), "alert")
        self.assertIsNone(ai_budget.breach(TASK.value))

    def test_breached_at_100(self):
        self.assertEqual(self.state(100), "breached")

    def test_get_lists_alerts_and_scopes(self):
        budget(max_tokens=100)
        budget(scope=TASK.value, period="monthly", max_calls=100)
        log(85)
        body = self.c.get(f"{BASE}budgets/").json()
        self.assertEqual(len(body["results"]), 2)
        self.assertEqual([(a["scope"], a["state"]) for a in body["alerts"]], [("global", "alert")])
        self.assertEqual(body["scopes"][0], "global")
        self.assertIn(TASK.value, body["scopes"])
        row = next(r for r in body["results"] if r["scope"] == "global")
        self.assertEqual(row["used"]["tokens"], 85)
        self.assertEqual(row["pct"]["tokens"], 85.0)


class BudgetApiTests(Base):
    def post(self, client=None, **over):
        body = {"scope": "global", "period": "daily", "max_tokens": 1000, "max_usd": "5", "alert_pct": 70, "reason": "cap"}
        body.update(over)
        return (client or self.c).post(f"{BASE}budgets/", body, format="json")

    def test_nothing_is_seeded(self):
        self.assertEqual(AIBudget.objects.count(), 0)
        self.assertEqual(self.c.get(f"{BASE}budgets/").json()["results"], [])

    def test_create_update_and_audit(self):
        r = self.post()
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual((r.json()["max_usd"], r.json()["alert_pct"], r.json()["max_calls"]), ("5.00", 70, None))
        r = self.post(max_tokens=None, max_calls=50)
        self.assertEqual(r.status_code, 200)
        b = AIBudget.objects.get()
        self.assertEqual((b.max_tokens, b.max_calls), (None, 50))
        rows = AdminAuditLog.objects.filter(model_name="AIBudget").order_by("id")
        self.assertEqual([x.action for x in rows], ["create", "update"])
        self.assertEqual(rows[1].changes["before"]["max_tokens"], 1000)
        self.assertEqual(rows[1].reason, "cap")

    def test_bad_input_is_refused_and_changes_nothing(self):
        for over in (
            {"scope": "nope"}, {"period": "weekly"}, {"max_tokens": -1}, {"max_tokens": 1.5}, {"max_tokens": True},
            {"max_usd": "abc"}, {"max_usd": -1}, {"max_usd": "NaN"}, {"alert_pct": 101}, {"alert_pct": True},
            {"enabled": "yes"}, {"reason": ""},
        ):
            with self.subTest(over=over):
                self.assertEqual(self.post(**over).status_code, 400)
        self.assertEqual(AIBudget.objects.count(), 0)
        self.assertEqual(AdminAuditLog.objects.filter(model_name="AIBudget").count(), 0)

    def test_saving_a_budget_makes_no_model_call(self):
        with mock.patch.object(BedrockClient, "invoke_model") as model:
            self.post()
        model.assert_not_called()

    def test_plain_staff_gets_403_and_anonymous_is_refused(self):
        c = APIClient()
        c.force_authenticate(self.staff)
        self.assertEqual(c.get(f"{BASE}budgets/").status_code, 403)
        self.assertEqual(self.post(client=c).status_code, 403)
        self.assertIn(self.post(client=APIClient()).status_code, (401, 403))
        self.assertEqual(AIBudget.objects.count(), 0)
