"""Proof that the owner's settings are enforced at the one AI gate (BedrockClient.invoke_model).

Owner setup: "All AI" daily budget 20 USD (AIBudget scope global, daily; tab "Budgets & usage")
plus a global cap (AILimit level global; tab "Budgets & Limits"), all AI switches on.
The model call (converse) is mocked. Nothing here reads production.
"""

import math
from decimal import Decimal
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase

from api.admin_ai.models import AIBudget, AILimit
from api.core.models import AIUsageLog
from services import ai_budget, ai_limits
from services.ai_service import BedrockClient, TaskType

User = get_user_model()
COACH = TaskType.LEARNING_COACH.value
MODEL = "amazon.nova-pro-v1:0"
OK = {"output": {"message": {"content": [{"text": "answer"}]}}}


def price_in():
    p = ai_budget._prices()[MODEL][0]
    assert p > 0, "test needs a priced model"
    return p


def tokens_for(usd):
    return math.ceil(usd / price_in() * 1000)


def spend(usd):
    """One past usage row worth `usd`: tokens x list price (budget path) and cost_usd (limit path)."""
    t = tokens_for(usd)
    AIUsageLog.objects.create(
        feature=COACH, model_id=MODEL, input_tokens=t, output_tokens=0, total_tokens=t,
        cost_usd=Decimal(str(usd)), success=True,
    )
    ai_limits.flush()


def global_budget(usd=20):
    return AIBudget.objects.create(scope="global", period="daily", max_usd=Decimal(usd), enabled=True)


def global_cap(usd, action="hard_stop"):
    row = AILimit.objects.create(
        level="global", metric="cost_usd", amount=Decimal(usd), period="day", action_at_100=action
    )
    ai_limits.flush()
    return row


class Enforcement(TestCase):
    def setUp(self):
        cache.clear()
        p = mock.patch("tasks.notification_tasks.email_queue")  # no Redis in tests
        p.start()
        self.addCleanup(p.stop)
        self.fake = mock.MagicMock()
        self.fake.converse.return_value = dict(OK, usage={"inputTokens": 10, "outputTokens": 10})

    def call(self, user_id=None, **env):
        env = {"AI_DAILY_CALL_MAX": "1500", "AI_USER_DAILY_CALL_MAX": "50", **env}
        with mock.patch.dict("os.environ", env), ai_budget.for_user(user_id), mock.patch.object(
            BedrockClient, "client", new_callable=mock.PropertyMock, return_value=self.fake
        ):
            return BedrockClient().invoke_model(MODEL, "hi", feature=COACH)

    def assertBlocked(self, **kw):
        n = self.fake.converse.call_count
        self.assertEqual(self.call(**kw), "")
        self.assertEqual(self.fake.converse.call_count, n, "a blocked call must not reach the model")

    def assertPasses(self, **kw):
        n = self.fake.converse.call_count
        self.assertEqual(self.call(**kw), "answer")
        self.assertEqual(self.fake.converse.call_count, n + 1)

    # --- All AI 20 USD/day (Budgets & usage) ---

    def test_under_20_usd_passes(self):
        global_budget(20)
        global_cap(100)
        spend(5)
        self.assertPasses()

    def test_at_20_usd_is_blocked_and_text_is_friendly(self):
        global_budget(20)
        global_cap(100)
        spend(20)
        self.assertTrue(ai_budget.legacy_breach(COACH))
        self.assertBlocked()
        self.assertEqual(ai_budget.refusal_text(COACH), ai_budget.BUDGET_REACHED_TEXT)

    def test_call_that_crosses_20_usd_passes_then_next_is_blocked(self):
        # The check sees past spend only: the crossing call itself is allowed, the next is not.
        global_budget(20)
        global_cap(100)
        spend(19)
        self.fake.converse.return_value = dict(
            OK, usage={"inputTokens": tokens_for(2), "outputTokens": 0, "totalTokens": tokens_for(2)}
        )
        self.assertPasses()
        self.assertBlocked()

    def test_disabled_budget_does_not_block(self):
        b = global_budget(20)
        AIBudget.objects.filter(pk=b.pk).update(enabled=False)
        spend(25)
        self.assertPasses()

    # --- global cap (Budgets & Limits) ---

    def test_global_cap_blocks(self):
        global_cap(10)
        spend(9)
        self.assertPasses()
        spend(2)
        self.assertBlocked()
        self.assertEqual(ai_limits.check(COACH).level, "global")

    def test_alert_only_cap_does_not_block(self):
        global_cap(1, action="alert_only")
        spend(5)
        self.assertPasses()

    # --- both set: strictest wins, each one blocks on its own ---

    def test_stricter_cap_blocks_first_when_it_is_the_cap(self):
        global_budget(20)
        global_cap(10)
        spend(12)  # over the 10 cap, under the 20 budget
        self.assertIsNone(ai_budget.legacy_breach(COACH))
        self.assertEqual(ai_limits.check(COACH).action, "block")
        self.assertBlocked()

    def test_stricter_budget_blocks_first_when_it_is_the_budget(self):
        global_budget(20)
        global_cap(50)
        spend(25)  # over the 20 budget, under the 50 cap
        self.assertTrue(ai_budget.legacy_breach(COACH))
        self.assertEqual(ai_limits.check(COACH).action, "allow")
        self.assertBlocked()

    def test_check_order_budget_is_asked_before_limits(self):
        global_budget(20)
        global_cap(10)
        spend(25)  # both breached
        calls = []
        real_legacy, real_check = ai_budget.legacy_breach, ai_limits.check
        with mock.patch.object(ai_budget, "legacy_breach", side_effect=lambda *a, **k: calls.append("budget") or real_legacy(*a, **k)), \
                mock.patch.object(ai_limits, "check", side_effect=lambda *a, **k: calls.append("limits") or real_check(*a, **k)):
            self.assertBlocked()
        self.assertEqual(calls, ["budget"])  # budget refused first; limits never reached

    # --- env floor ---

    def test_env_floor_blocks_with_nothing_else_set(self):
        self.assertPasses(AI_DAILY_CALL_MAX="1")
        self.assertBlocked(AI_DAILY_CALL_MAX="1")

    def test_env_floor_still_applies_when_budget_and_cap_are_far_away(self):
        global_budget(20)
        global_cap(1000)
        self.assertPasses(AI_DAILY_CALL_MAX="1")
        self.assertBlocked(AI_DAILY_CALL_MAX="1")

    def test_env_floor_per_user_still_applies(self):
        u = User.objects.create_user(email="u@t.local", password="pw12345!")
        global_budget(20)
        global_cap(1000)
        self.assertPasses(user_id=u.id, AI_USER_DAILY_CALL_MAX="1")
        self.assertBlocked(user_id=u.id, AI_USER_DAILY_CALL_MAX="1")

    def test_budget_in_usd_only_egp_is_display(self):
        # Spend, budgets and caps are all USD. EGP is shown only (usd_to_egp), never enforced.
        self.assertTrue(hasattr(ai_limits, "usd_to_egp"))
        self.assertFalse(hasattr(AIBudget, "max_egp"))
