"""AI cost control A: limits engine (precedence, actions, thresholds once, pause-all) and the writes API."""

from datetime import timedelta
from decimal import Decimal
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from api.admin_ai.models import AICostControl, AIFeatureGroup, AILimit, AILimitAlert
from api.billing.models import Package, UserPackage
from api.core.models import AdminAuditLog, AIUsageLog
from services import ai_budget, ai_limits, ai_switches, ai_usage_log
from services.ai_service import AIService, BedrockClient, ModelRouter, TaskType

User = get_user_model()
BASE = "/api/v1/admin/ai-control/"
COACH = TaskType.LEARNING_COACH.value
NOVA_PRO = "amazon.nova-pro-v1:0"


def use(user=None, feature=COACH, n=1, cost="0.01", tokens=10, program=None, cohort=None, success=True):
    for _ in range(n):
        AIUsageLog.objects.create(
            feature=feature, model_id=NOVA_PRO, total_tokens=tokens, cost_usd=Decimal(cost), user=user,
            program_id=program, cohort_id=cohort, success=success,
        )


def limit(level="global", target="", metric="messages", amount=1, period="day", action="hard_stop", **kw):
    row = AILimit.objects.create(
        level=level, target=target, metric=metric, amount=amount, period=period, action_at_100=action, **kw
    )
    ai_limits.flush()  # what every API save does
    return row


class Base(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.root = User.objects.create_superuser(email="root@t.local", password="pw12345!")
        cls.staff = User.objects.create_user(email="staff@t.local", password="pw12345!", is_staff=True)
        cls.u1 = User.objects.create_user(email="u1@t.local", password="pw12345!")
        cls.u2 = User.objects.create_user(email="u2@t.local", password="pw12345!")

    def setUp(self):
        cache.clear()
        self.c = APIClient()
        self.c.force_authenticate(self.root)
        patcher = mock.patch("tasks.notification_tasks.email_queue")  # no Redis in tests
        self.queue = patcher.start().return_value
        self.addCleanup(patcher.stop)

    def decide(self, user=None, feature=COACH, **scope):
        with ai_budget.for_user(user.id if user else None):
            return ai_limits.check(feature)


class PrecedenceTests(Base):
    def test_nothing_set_means_allow(self):
        use(self.u1, n=50)
        self.assertEqual(self.decide(self.u1).action, "allow")

    def test_strictest_wins_across_levels(self):
        limit("global", amount=1000)
        limit("feature", "masar_chat", amount=3)
        limit("user", str(self.u1.id), amount=100)
        use(self.u1, n=3)
        d = self.decide(self.u1)
        self.assertEqual((d.action, d.level), ("block", "feature"))
        self.assertEqual(self.decide(self.u2).action, "block")  # the feature pool is shared
        self.assertEqual(self.decide(self.u2, feature="tutor_response").action, "allow")  # another group

    def test_hard_stop_beats_fallback_and_alert_only(self):
        limit("global", amount=1, action="alert_only")
        limit("feature", "masar_chat", amount=1, action="fallback_cheaper")
        use(self.u1)
        ai_limits.flush()
        self.assertEqual(self.decide(self.u1).action, "fallback")
        limit("user", str(self.u1.id), amount=1, action="hard_stop")
        self.assertEqual(self.decide(self.u1).action, "block")

    def test_alert_only_never_blocks(self):
        limit("global", amount=1, action="alert_only")
        use(self.u1, n=5)
        self.assertEqual(self.decide(self.u1).action, "allow")

    def test_below_100_percent_allows(self):
        limit("global", amount=10)
        use(self.u1, n=9)
        self.assertEqual(self.decide(self.u1).action, "allow")

    def test_metrics_cost_and_tokens(self):
        limit("global", metric="cost_usd", amount="0.05")
        use(self.u1, n=5, cost="0.01")
        self.assertEqual(self.decide(self.u1).action, "block")
        AILimit.objects.all().delete()
        ai_limits.flush()
        limit("global", metric="tokens", amount=100)
        use(self.u1, n=10, tokens=10)
        self.assertEqual(self.decide(self.u1).action, "block")

    def test_package_limit_is_per_user_and_user_row_replaces_it(self):
        pkg = Package.objects.create(code="free", name="Free", status="active")
        UserPackage.objects.create(user=self.u1, package=pkg)
        limit("package", "free", amount=2)
        use(self.u1, n=2)
        use(self.u2, n=0)
        self.assertEqual(self.decide(self.u1).action, "block")
        self.assertEqual(self.decide(self.u2).action, "allow")  # u2 has no package
        limit("user", str(self.u1.id), amount=10)  # raise replaces the package limit
        AILimit.objects.filter(level="user").update(override_type="raise")
        ai_limits.flush()
        self.assertEqual(self.decide(self.u1).action, "allow")

    def test_cohort_and_program_use_program_scope(self):
        limit("cohort", "7", amount=2)
        limit("program", "9", amount=100)
        use(self.u1, n=2, cohort=7, program=9)
        with ai_usage_log.program_scope(9, 7), ai_budget.for_user(self.u2.id):
            self.assertEqual(ai_limits.check(COACH).level, "cohort")
        self.assertEqual(self.decide(self.u2).action, "allow")  # no scope, no cohort limit

    def test_call_without_user_sees_global_and_feature_only(self):
        limit("user", str(self.u1.id), amount=1)
        limit("global", amount=1)
        use(self.u1, n=2)
        self.assertEqual(self.decide(None).level, "global")
        AILimit.objects.filter(level="global").delete()
        ai_limits.flush()
        self.assertEqual(self.decide(None).action, "allow")

    def test_schedule_and_custom_period(self):
        now = timezone.now()
        limit("global", amount=1, active_from=now + timedelta(days=1))
        use(self.u1, n=3)
        self.assertEqual(self.decide(self.u1).action, "allow")  # not active yet
        AILimit.objects.all().delete()
        ai_limits.flush()
        limit("global", amount=1, period="custom", period_start=now - timedelta(hours=1), period_end=now + timedelta(hours=1))
        self.assertEqual(self.decide(self.u1).action, "block")

    def test_disabled_limit_is_ignored(self):
        limit("global", amount=1, enabled=False)
        use(self.u1, n=3)
        self.assertEqual(self.decide(self.u1).action, "allow")

    def test_feature_group_off_blocks_with_switched_off_text(self):
        AIFeatureGroup.objects.filter(key="masar_chat").update(enabled=False)
        ai_limits.flush()
        d = self.decide(self.u1)
        self.assertEqual(d.action, "off")
        self.assertEqual(d.text, ai_switches.SWITCHED_OFF_TEXT)
        self.assertEqual(self.decide(self.u1, feature="tutor_response").action, "allow")

    def test_translation_is_split_from_grading(self):
        groups = list(AIFeatureGroup.objects.values("key", "patterns", "enabled").order_by("sort_order", "key"))
        self.assertEqual(ai_limits.group_of("evaluation:translation", groups)["key"], "translation")
        self.assertEqual(ai_limits.group_of("evaluation", groups)["key"], "ai_grading")
        self.assertEqual(ai_limits.group_of("learning_coach:staff", groups)["key"], "masar_chat")
        self.assertIsNone(ai_limits.group_of("reengagement", groups))  # "other"
        limit("feature", "ai_grading", amount=1)
        use(self.u1, feature="evaluation:translation", n=3)
        self.assertEqual(self.decide(self.u1, feature="evaluation").action, "allow")
        use(self.u1, feature="evaluation")
        ai_limits.flush()
        self.assertEqual(self.decide(self.u1, feature="evaluation").action, "block")

    def test_translation_call_sites_write_the_tag(self):
        with ai_usage_log.feature_tag("translation"):
            self.assertEqual(ai_usage_log.full_feature("evaluation"), "evaluation:translation")
        self.assertEqual(ai_usage_log.full_feature("evaluation"), "evaluation")
        from api.translation import engine

        seen = []

        class Fake:
            def _call_api(self, **kw):
                seen.append(ai_usage_log.full_feature("evaluation"))
                return '{"a": "b"}'

        with mock.patch.object(engine, "get_ai_service", return_value=Fake()):
            try:
                engine.translate_fields({"a": "x"}, "en", "ar")
            except Exception:
                pass
        self.assertEqual(seen[:1], ["evaluation:translation"])

    def test_cost_usd_is_always_written(self):
        resp = {"usage": {"inputTokens": 1000, "outputTokens": 1000, "totalTokens": 2000}}
        row = ai_usage_log.record_call(COACH, NOVA_PRO, resp)
        self.assertIsNotNone(row.cost_usd)
        self.assertIsNone(row.program_id)


class UnlimitedAndBlockTests(Base):
    def test_unlimited_skips_limits_but_not_pause(self):
        limit("global", amount=1)
        use(self.staff, n=5)
        self.assertEqual(self.decide(self.staff).action, "block")
        limit("user", str(self.staff.id), override_type="unlimited", amount=0)
        ai_limits.flush()
        self.assertEqual(self.decide(self.staff).action, "allow")
        AICostControl.objects.update_or_create(pk=1, defaults={"paused": True})
        self.assertEqual(self.decide(self.staff).action, "paused")

    def test_unlimited_ignored_when_user_is_no_longer_staff(self):
        limit("global", amount=1)
        limit("user", str(self.staff.id), override_type="unlimited", amount=0)
        use(self.staff, n=5)
        self.assertEqual(self.decide(self.staff).action, "allow")
        User.objects.filter(pk=self.staff.pk).update(is_staff=False)  # no cache flush: checked at runtime
        self.assertEqual(self.decide(self.staff).action, "block")
        User.objects.filter(pk=self.staff.pk).update(is_staff=True, is_active=False)
        self.assertEqual(self.decide(self.staff).action, "block")

    def test_block_override_blocks_only_that_user(self):
        limit("user", str(self.u1.id), amount=0, override_type="block")
        self.assertEqual(self.decide(self.u1).action, "block")
        self.assertEqual(self.decide(self.u2).action, "allow")


class PauseAndCacheTests(Base):
    def test_pause_blocks_every_call_without_cache(self):
        self.assertEqual(self.decide(self.u1).action, "allow")  # fills the cache
        AICostControl.objects.update_or_create(pk=1, defaults={"paused": True})  # no flush on purpose
        self.assertEqual(self.decide(self.u1).action, "paused")
        self.assertEqual(self.decide(None, feature="anything").action, "paused")

    def test_cache_holds_60s_and_save_flushes(self):
        limit("global", amount=2)
        use(self.u1, n=2)
        self.assertEqual(self.decide(self.u1).action, "block")
        AILimit.objects.update(amount=100)  # change behind the cache's back
        self.assertEqual(self.decide(self.u1).action, "block")  # still cached
        ai_limits.flush()
        self.assertEqual(self.decide(self.u1).action, "allow")

    def test_api_save_flushes_cache(self):
        x = limit("global", amount=1)
        use(self.u1, n=2)
        self.assertEqual(self.decide(self.u1).action, "block")
        r = self.c.patch(f"{BASE}limits/{x.pk}/", {"amount": 50, "reason": "raise"}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(self.decide(self.u1).action, "allow")

    def test_engine_error_fails_open(self):
        with mock.patch.object(ai_limits, "_config", side_effect=RuntimeError("db")):
            self.assertEqual(self.decide(self.u1).action, "allow")

    def _cache_down(self):
        down = mock.Mock()
        for n in ("get", "set", "add", "delete"):
            getattr(down, n).side_effect = RuntimeError("redis down")
        return mock.patch.object(ai_limits, "cache", down)

    def test_cache_down_reads_limits_from_database(self):
        limit("global", amount=1)
        use(self.u1, n=2)
        with self._cache_down():
            self.assertEqual(self.decide(self.u1).action, "block")  # limits still enforced
            self.assertEqual(AILimitAlert.objects.filter(threshold=100).count(), 1)  # alert row still written
            self.decide(self.u1)
            self.assertEqual(AILimitAlert.objects.filter(threshold=100).count(), 1)  # and only once
            ai_limits.flush()  # must not raise

    def test_database_error_fails_open_with_admin_alert_and_floor_stays(self):
        from api.admin_ai.models import AdminNotification
        from django.db import OperationalError

        with mock.patch.object(ai_limits, "_config", side_effect=OperationalError("db gone")):
            self.assertEqual(self.decide(self.u1).action, "allow")
            self.decide(self.u1)
        n = AdminNotification.objects.get(dedup_key="ai_cost:engine_unreadable")
        self.assertEqual((n.severity, n.category, n.count), ("critical", "ai_cost", 2))
        with mock.patch.dict("os.environ", {"AI_USER_DAILY_CALL_MAX": "1"}), ai_budget.for_user(self.u1.id):
            with mock.patch.object(ai_limits, "_config", side_effect=OperationalError("db gone")):
                self.assertTrue(ai_budget.reserve_call())
                self.assertFalse(ai_budget.reserve_call())  # floor still enforced


class AlertTests(Base):
    def test_each_threshold_fires_once_per_period(self):
        x = limit("global", amount=10, thresholds=[50, 80])
        use(self.u1, n=5)
        for _ in range(3):
            self.decide(self.u1)
        self.assertEqual(sorted(AILimitAlert.objects.values_list("threshold", flat=True)), [50])
        use(self.u1, n=3)
        ai_limits.flush()
        for _ in range(3):
            self.decide(self.u1)
        self.assertEqual(sorted(AILimitAlert.objects.values_list("threshold", flat=True)), [50, 80])
        use(self.u1, n=2)
        ai_limits.flush()
        self.decide(self.u1)
        self.decide(self.u1)
        self.assertEqual(AILimitAlert.objects.filter(limit=x, threshold=100).count(), 1)

    def test_delivery_in_app_and_outbox_mail(self):
        from api.admin_ai.models import AdminNotification
        from api.notifications.models import Notification, OutboxEmail

        limit("global", amount=1)
        use(self.u1)
        self.decide(self.u1)
        self.assertTrue(AdminNotification.objects.filter(category="ai_cost").exists())
        self.assertTrue(Notification.objects.filter(user=self.root, notif_type="system").exists())
        row = OutboxEmail.objects.get(user=self.root)
        self.assertEqual(row.category, "transactional")
        self.assertEqual(row.mode, "auto")

    def test_mail_is_queued_not_sent_inside_the_call(self):
        from api.notifications import outbox
        from api.notifications.models import OutboxEmail

        limit("global", amount=1)
        use(self.u1)
        with mock.patch.object(outbox, "release") as release:
            self.decide(self.u1)
        release.assert_not_called()  # nothing is sent inline
        row = OutboxEmail.objects.get(user=self.root)
        self.assertEqual(row.status, "queued")
        self.queue.enqueue.assert_called_once_with(release, row.pk)  # the job is outbox.release, run by the worker

    def test_mail_queue_down_keeps_row_queued_and_call_goes_on(self):
        from api.notifications.models import OutboxEmail

        self.queue.enqueue.side_effect = RuntimeError("redis down")
        limit("global", amount=1)
        use(self.u1)
        self.assertEqual(self.decide(self.u1).action, "block")
        self.assertEqual(OutboxEmail.objects.get(user=self.root).status, "queued")

    def test_alert_race_integrity_error_counts_as_already_fired(self):
        from django.db import IntegrityError

        limit("global", amount=1)
        use(self.u1)
        with mock.patch.object(AILimitAlert.objects, "get_or_create", side_effect=IntegrityError("dup")), \
                mock.patch.object(ai_limits, "_deliver") as deliver:
            self.assertEqual(self.decide(self.u1).action, "block")  # no error, call decided
        deliver.assert_not_called()
        # the same race for an env floor alert
        with mock.patch.object(AILimitAlert.objects, "get_or_create", side_effect=IntegrityError("dup")), \
                mock.patch.object(ai_limits, "_deliver") as deliver:
            ai_limits.floor_alert("AI_DAILY_CALL_MAX", 10, 9)
        deliver.assert_not_called()

    def test_new_period_fires_again(self):
        x = limit("global", amount=1)
        use(self.u1)
        self.decide(self.u1)
        AILimitAlert.objects.filter(limit=x).update(period_key="2000-01-01")
        cache.clear()
        self.decide(self.u1)
        self.assertEqual(AILimitAlert.objects.filter(limit=x).count(), 2)


class FloorTests(Base):
    def test_floor_alert_at_80_percent_once_per_day_per_floor(self):
        from api.admin_ai.models import AdminNotification

        env = {"AI_DAILY_CALL_MAX": "10", "AI_USER_DAILY_CALL_MAX": "5"}
        with mock.patch.dict("os.environ", env), ai_budget.for_user(self.u1.id):
            for _ in range(3):
                self.assertTrue(ai_budget.reserve_call())
            self.assertEqual(AILimitAlert.objects.count(), 0)  # 3 of 5 = 60%
            for _ in range(2):
                self.assertTrue(ai_budget.reserve_call())  # 4 of 5 = 80%, then 100%
            rows = AILimitAlert.objects.all()
            self.assertEqual(sorted((r.floor, r.threshold, r.subject) for r in rows),
                             [("AI_USER_DAILY_CALL_MAX", 80, str(self.u1.id))])
            for _ in range(3):  # global reaches 8 of 10 (80%) on the 8th call, other users
                with ai_budget.for_user(self.u2.id):
                    ai_budget.reserve_call()
            self.assertEqual(AILimitAlert.objects.filter(floor="AI_DAILY_CALL_MAX").count(), 1)
            self.assertFalse(ai_budget.reserve_call())  # u1 is at the floor: no new alert, no second row
        self.assertEqual(AILimitAlert.objects.filter(floor="AI_DAILY_CALL_MAX").count(), 1)
        self.assertEqual(AILimitAlert.objects.filter(floor="AI_USER_DAILY_CALL_MAX", subject=str(self.u1.id)).count(), 1)
        self.assertTrue(AdminNotification.objects.filter(category="ai_cost").exists())

    def test_api_returns_floor_and_todays_usage(self):
        with mock.patch.dict("os.environ", {"AI_DAILY_CALL_MAX": "100", "AI_USER_DAILY_CALL_MAX": "10"}):
            with ai_budget.for_user(self.u1.id):
                for _ in range(4):
                    ai_budget.reserve_call()
            with ai_budget.for_user(self.u2.id):
                ai_budget.reserve_call()
            floor = self.c.get(f"{BASE}limits/").json()["system_floor"]
        self.assertEqual(floor["today"]["daily"], {"env": "AI_DAILY_CALL_MAX", "cap": 100, "used_today": 5, "pct": 5.0})
        self.assertEqual(floor["today"]["user"]["highest_used_today"], 4)
        self.assertEqual(floor["today"]["user"]["highest_user_id"], self.u1.id)
        self.assertEqual(floor["AI_USER_DAILY_CALL_MAX"], 10)


class GateTests(Base):
    def call(self, method="_call_api", task=TaskType.LEARNING_COACH):
        model = mock.Mock(return_value="a real answer")
        with mock.patch.object(BedrockClient, "invoke_model", model):
            return getattr(AIService(), method)("hello", task_type=task), model

    def test_hard_stop_returns_friendly_en_ar_text_and_no_call(self):
        limit("global", amount=1)
        use(self.u1)
        for m in ("_call_api", "_call_api_with_fallback"):
            text, model = self.call(m)
            self.assertEqual(text, ai_budget.BUDGET_REACHED_TEXT)
            model.assert_not_called()
        self.assertIn("usage limit", text)
        self.assertIn("المساعد الذكي", text)

    def test_pause_and_feature_off_return_switched_off_text(self):
        AICostControl.objects.update_or_create(pk=1, defaults={"paused": True})
        self.assertEqual(self.call()[0], ai_switches.SWITCHED_OFF_TEXT)
        self.assertIn("المساعد الذكي", ai_switches.SWITCHED_OFF_TEXT)

    def test_invoke_model_makes_no_bedrock_call_when_blocked(self):
        limit("global", amount=1)
        use(self.u1)
        fake = mock.Mock()
        with mock.patch.object(BedrockClient, "client", new_callable=mock.PropertyMock, return_value=fake):
            self.assertEqual(BedrockClient().invoke_model("m", "hi", feature=COACH), "")
        fake.converse.assert_not_called()

    def _converse(self, **kw):
        fake = mock.Mock()
        fake.converse.return_value = {"output": {"message": {"content": [{"text": "ok"}]}}, "usage": {}}
        with mock.patch.object(BedrockClient, "client", new_callable=mock.PropertyMock, return_value=fake):
            BedrockClient().invoke_model(NOVA_PRO, "hi", feature=COACH, **kw)
        return fake.converse.call_args.kwargs["modelId"]

    def test_fallback_uses_cheaper_model_from_router_data(self):
        self.assertEqual(self._converse(), NOVA_PRO)
        limit("global", amount=1, action="fallback_cheaper")
        use(self.u1)
        used = self._converse()
        cheaper = ModelRouter.cheaper_model(TaskType.LEARNING_COACH, NOVA_PRO)
        self.assertEqual(used, cheaper.model_id)
        self.assertNotEqual(used, NOVA_PRO)

    def test_fallback_without_cheaper_model_is_a_hard_stop(self):
        limit("global", amount=1, action="fallback_cheaper")
        use(self.u1)
        with mock.patch.object(ModelRouter, "cheaper_model", return_value=None):
            fake = mock.Mock()
            with mock.patch.object(BedrockClient, "client", new_callable=mock.PropertyMock, return_value=fake):
                self.assertEqual(BedrockClient().invoke_model(NOVA_PRO, "hi", feature=COACH), "")
            fake.converse.assert_not_called()
            for m in ("_call_api", "_call_api_with_fallback"):  # same friendly EN/AR text as a hard stop
                text, model = self.call(m)
                self.assertEqual(text, ai_budget.BUDGET_REACHED_TEXT)
                model.assert_not_called()

    def test_forced_model_wins_over_fallback(self):
        limit("global", amount=1, action="fallback_cheaper")
        use(self.u1)
        self.assertEqual(self._converse(force_model="amazon.nova-micro-v1:0"), "amazon.nova-micro-v1:0")

    def test_cheaper_model_none_for_cheapest_or_unknown(self):
        self.assertIsNone(ModelRouter.cheaper_model(None, "amazon.nova-micro-v1:0"))
        self.assertIsNone(ModelRouter.cheaper_model(None, "unknown.model"))

    def test_non_ai_endpoint_still_works_when_ai_blocked(self):
        AICostControl.objects.update_or_create(pk=1, defaults={"paused": True})
        self.assertEqual(self.c.get(f"{BASE}limits/").status_code, 200)

    def test_env_floor_always_enforced_for_every_row_kind(self):
        from api.admin_ai.models import AIUsageDay

        now = timezone.now()
        uid_u1, uid_staff = str(self.u1.id), str(self.staff.id)
        kinds = [
            ("alert_only", self.u1, dict(level="global", amount=100, action="alert_only")),
            ("disabled", self.u1, dict(level="global", amount=100, enabled=False)),
            ("scheduled_out", self.u1, dict(level="global", amount=100, active_from=now + timedelta(days=1))),
            ("feature_scoped", self.u1, dict(level="global", amount=100, feature_group="masar_chat")),
            ("feature_level", self.u1, dict(level="feature", target="masar_chat", amount=100)),
            ("user_raise", self.u1, dict(level="user", target=uid_u1, amount=1000, override_type="raise")),
            ("user_plain", self.u1, dict(level="user", target=uid_u1, amount=1000)),
            ("global_big", self.u1, dict(level="global", amount=100000)),
            ("user_unlimited", self.staff, dict(level="user", target=uid_staff, amount=0, override_type="unlimited")),
        ]
        for name, user, kw in kinds:
            with self.subTest(kind=name):
                AIUsageDay.objects.all().delete()
                AILimit.objects.all().delete()
                limit(**kw)
                with mock.patch.dict("os.environ", {"AI_USER_DAILY_CALL_MAX": "1", "AI_DAILY_CALL_MAX": "1500"}):
                    with ai_budget.for_user(user.id):
                        self.assertTrue(ai_budget.reserve_call())
                        self.assertFalse(ai_budget.reserve_call())  # the env user floor still stops it
                AIUsageDay.objects.all().delete()
                with mock.patch.dict("os.environ", {"AI_USER_DAILY_CALL_MAX": "50", "AI_DAILY_CALL_MAX": "1"}):
                    with ai_budget.for_user(user.id):
                        self.assertTrue(ai_budget.reserve_call())
                        self.assertFalse(ai_budget.reserve_call())  # and the env global floor

    def test_floor_stays_when_cache_or_limits_read_fails(self):
        down = mock.Mock()
        for n in ("get", "set", "add", "delete"):
            getattr(down, n).side_effect = RuntimeError("redis down")
        with mock.patch.dict("os.environ", {"AI_USER_DAILY_CALL_MAX": "1"}), ai_budget.for_user(self.u1.id):
            with mock.patch.object(ai_limits, "cache", down):
                self.assertTrue(ai_budget.reserve_call())
                self.assertFalse(ai_budget.reserve_call())
            from api.admin_ai.models import AIUsageDay

            AIUsageDay.objects.all().delete()
            with mock.patch.object(ai_limits, "_config", side_effect=RuntimeError("db")):
                self.assertTrue(ai_budget.reserve_call())
                self.assertFalse(ai_budget.reserve_call())

    def test_floor_fails_closed_when_count_unreadable(self):
        with mock.patch.object(ai_budget, "_reserve", side_effect=RuntimeError("db")):
            self.assertIsNone(ai_budget.reserve_call())  # None = count unknown, no model call


class ApiTests(Base):
    def post(self, **over):
        body = {"level": "global", "metric": "cost_usd", "amount": "5", "period": "day", "thresholds": [80],
                "reason": "cap"}
        body.update(over)
        return self.c.post(f"{BASE}limits/", body, format="json")

    def test_create_requires_period_and_thresholds_nothing_prefilled(self):
        for missing in ("period", "thresholds"):
            body = {"level": "global", "metric": "cost_usd", "amount": "5", "period": "day", "thresholds": [80],
                    "reason": "cap"}
            del body[missing]
            r = self.c.post(f"{BASE}limits/", body, format="json")
            self.assertEqual(r.status_code, 400, missing)
            self.assertIn(f"{missing} is required", r.json()["detail"])
        r = self.c.post(f"{BASE}limits/user-overrides/", {
            "user_ids": [self.u1.id], "override_type": "lower", "amount": 3, "reason": "b"}, format="json")
        self.assertEqual(r.status_code, 400)
        self.assertIn("is required", r.json()["detail"])
        self.assertEqual(AILimit.objects.count(), 0)
        self.assertEqual(self.post(thresholds=[]).status_code, 201)  # sent empty on purpose: allowed
        # a block override has a fixed day period and no thresholds, so it needs neither
        r = self.c.post(f"{BASE}limits/user-overrides/", {
            "user_ids": [self.u1.id], "override_type": "block", "reason": "b"}, format="json")
        self.assertEqual(r.status_code, 201, r.content)

    def test_patch_keeps_existing_period_and_thresholds(self):
        pk = self.post(thresholds=[50]).json()["id"]
        r = self.c.patch(f"{BASE}limits/{pk}/", {"amount": 9, "reason": "r"}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        x = AILimit.objects.get(pk=pk)
        self.assertEqual((x.period, x.thresholds), ("day", [50]))

    def test_needs_global_cap_until_set(self):
        r = self.c.get(f"{BASE}limits/").json()
        self.assertTrue(r["needs_global_cap"])
        self.assertEqual(r["results"], [])  # no seeded limits
        self.assertGreaterEqual(len(r["groups"]), 8)  # groups are seeded
        self.assertTrue(r["system_floor"]["read_only"])
        self.assertEqual(self.post().status_code, 201)
        self.assertFalse(self.c.get(f"{BASE}limits/").json()["needs_global_cap"])

    def test_create_update_delete_each_write_an_audit_row(self):
        r = self.post()
        pk = r.json()["id"]
        self.assertEqual(self.c.patch(f"{BASE}limits/{pk}/", {"amount": 9, "reason": "r2"}, format="json").status_code, 200)
        self.assertEqual(self.c.delete(f"{BASE}limits/{pk}/", {"reason": "r3"}, format="json").status_code, 204)
        rows = AdminAuditLog.objects.filter(model_name="AILimit").order_by("id")
        self.assertEqual([x.action for x in rows], ["create", "update", "delete"])
        self.assertEqual([x.reason for x in rows], ["cap", "r2", "r3"])
        self.assertEqual(rows[1].changes["before"]["amount"], "5.0000")

    def test_group_pause_and_fx_writes_are_audited(self):
        r = self.c.post(f"{BASE}feature-groups/", {"key": "extra", "name_en": "Extra", "patterns": ["x*"], "reason": "g"}, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        pk = r.json()["id"]
        self.assertEqual(self.c.patch(f"{BASE}feature-groups/{pk}/", {"enabled": False, "reason": "g2"}, format="json").status_code, 200)
        self.assertEqual(self.c.post(f"{BASE}pause/", {"paused": True, "reason": "p"}, format="json").status_code, 200)
        self.assertTrue(self.c.get(f"{BASE}pause/").json()["paused"])
        self.assertEqual(self.c.post(f"{BASE}fx/", {"show_egp": False, "reason": "f"}, format="json").status_code, 200)
        self.assertEqual(self.c.delete(f"{BASE}feature-groups/{pk}/", {"reason": "g3"}, format="json").status_code, 204)
        models = list(AdminAuditLog.objects.order_by("id").values_list("model_name", "action"))
        self.assertEqual(models, [("AIFeatureGroup", "create"), ("AIFeatureGroup", "update"),
                                  ("AICostControl", "update"), ("AICostControl", "update"),
                                  ("AIFeatureGroup", "delete")])

    def test_reason_required_400_and_mfa_required_403_for_every_write(self):
        pk = self.post().json()["id"]
        gid = AIFeatureGroup.objects.first().pk
        writes = [
            ("post", f"{BASE}limits/", {"level": "global", "metric": "messages", "amount": 1, "period": "day"}),
            ("patch", f"{BASE}limits/{pk}/", {"amount": 3}),
            ("delete", f"{BASE}limits/{pk}/", {}),
            ("post", f"{BASE}limits/user-overrides/", {"user_ids": [self.u1.id], "override_type": "block"}),
            ("post", f"{BASE}feature-groups/", {"key": "k2", "name_en": "K"}),
            ("patch", f"{BASE}feature-groups/{gid}/", {"enabled": False}),
            ("delete", f"{BASE}feature-groups/{gid}/", {}),
            ("post", f"{BASE}pause/", {"paused": True}),
            ("post", f"{BASE}fx/", {"show_egp": True}),
        ]
        before = AdminAuditLog.objects.count()
        for method, url, body in writes:
            with self.subTest(method=method, url=url):
                r = getattr(self.c, method)(url, body, format="json")  # no reason
                self.assertEqual(r.status_code, 400, r.content)
        with self.settings(ADMIN_MFA_REQUIRED=True):
            for method, url, body in writes:
                with self.subTest(mfa=True, method=method, url=url):
                    r = getattr(self.c, method)(url, {**body, "reason": "x"}, format="json")
                    self.assertEqual(r.status_code, 403, r.content)
        self.assertEqual(AdminAuditLog.objects.count(), before)
        self.assertFalse(AICostControl.objects.filter(paused=True).exists())

    def test_plain_staff_and_anonymous_refused(self):
        c = APIClient()
        c.force_authenticate(self.staff)
        self.assertEqual(c.get(f"{BASE}limits/").status_code, 403)
        self.assertEqual(c.post(f"{BASE}limits/", {"reason": "x"}, format="json").status_code, 403)
        self.assertIn(APIClient().get(f"{BASE}limits/").status_code, (401, 403))

    def test_bad_input_refused_and_nothing_written(self):
        for over in (
            {"level": "nope"}, {"level": "org", "target": "1"}, {"metric": "x"}, {"period": "week"},
            {"amount": -1}, {"amount": "abc"}, {"amount": True}, {"metric": "messages", "amount": 1.5},
            {"thresholds": [0]}, {"thresholds": "80"}, {"action_at_100": "x"}, {"target": "5"},
            {"level": "feature", "target": "no_such_group"}, {"level": "package", "target": "nope"},
            {"level": "user", "target": "999999"}, {"period": "custom"}, {"override_type": "block"},
            {"active_from": "2030-01-02T00:00:00Z", "active_to": "2030-01-01T00:00:00Z"},
        ):
            with self.subTest(over=over):
                self.assertEqual(self.post(**over).status_code, 400, over)
        self.assertEqual(AILimit.objects.count(), 0)

    def test_duplicate_is_409(self):
        self.assertEqual(self.post().status_code, 201)
        self.assertEqual(self.post().status_code, 409)

    def test_per_user_override_types(self):
        uid = str(self.u1.id)
        for ot, amount in (("raise", 50), ("lower", 2)):
            r = self.post(level="user", target=uid, override_type=ot, metric="messages", amount=amount)
            self.assertEqual(r.status_code, 201, r.content)
            AILimit.objects.all().delete()
        r = self.post(level="user", target=uid, override_type="block", metric="messages", amount=77)
        self.assertEqual((r.status_code, r.json()["amount"], r.json()["action_at_100"]), (201, "0", "hard_stop"))
        AILimit.objects.all().delete()
        # unlimited: staff only
        r = self.post(level="user", target=uid, override_type="unlimited")
        self.assertEqual(r.status_code, 400)
        self.assertIn("staff", r.json()["detail"])
        r = self.post(level="user", target=str(self.staff.id), override_type="unlimited")
        self.assertEqual(r.status_code, 201, r.content)

    def test_bulk_override_all_or_nothing_with_audit_per_user(self):
        r = self.c.post(f"{BASE}limits/user-overrides/", {
            "user_ids": [self.u1.id, self.u2.id], "override_type": "lower", "amount": 3, "period": "day",
            "thresholds": [80], "reason": "bulk"}, format="json")
        self.assertEqual((r.status_code, r.json()["count"]), (201, 2))
        self.assertEqual(AdminAuditLog.objects.filter(model_name="AILimit", reason="bulk").count(), 2)
        r = self.c.post(f"{BASE}limits/user-overrides/", {
            "user_ids": [self.u1.id, self.u2.id], "override_type": "unlimited", "reason": "bulk"}, format="json")
        self.assertEqual(r.status_code, 400)  # neither is staff; nothing changed
        self.assertEqual(AILimit.objects.filter(override_type="unlimited").count(), 0)
        r = self.c.post(f"{BASE}limits/user-overrides/", {
            "user_ids": [self.u1.id], "override_type": "raise", "reason": "bulk"}, format="json")
        self.assertEqual(r.status_code, 400)  # amount missing
        # same call again updates the row, no second row
        self.c.post(f"{BASE}limits/user-overrides/", {
            "user_ids": [self.u1.id], "override_type": "lower", "amount": 1, "period": "day", "thresholds": [80],
            "reason": "again"}, format="json")
        self.assertEqual(AILimit.objects.filter(level="user", target=str(self.u1.id)).count(), 1)

    def test_egp_is_none_without_a_rate_and_never_a_constant(self):
        self.assertIsNone(ai_limits.usd_to_egp(10))
        self.assertIsNone(self.c.get(f"{BASE}fx/").json()["egp_for_1_usd"])
        from api.payments.models import ExchangeRate

        ExchangeRate.objects.create(quote_currency="USD", rate=Decimal("0.02"), source="manual",
                                    fetched_at=timezone.now(), is_active=True)
        self.assertEqual(ai_limits.usd_to_egp(1), Decimal("50.00"))
        AICostControl.objects.update_or_create(pk=1, defaults={"show_egp": False})
        self.assertIsNone(ai_limits.usd_to_egp(1))
