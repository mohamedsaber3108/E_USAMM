"""P18 T13 (kill switches) and T11 (route list, reset, 60 second cache)."""

from unittest import mock

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from api.admin_ai.models import AITaskRoute
from api.core.models import AdminAuditLog, PlatformSettings
from services import ai_switches
from services.ai_service import AIService, BedrockClient, ModelRouter, TaskType

User = get_user_model()
BASE = "/api/v1/admin/ai-control/"
TASK = TaskType.LEARNING_COACH


class Base(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.root = User.objects.create_superuser(email="root@t.local", password="pw12345!")
        cls.staff = User.objects.create_user(email="staff@t.local", password="pw12345!", is_staff=True)

    def setUp(self):
        ModelRouter.invalidate_route_cache()
        self.addCleanup(ModelRouter.invalidate_route_cache)
        self.c = APIClient()
        self.c.force_authenticate(self.root)


class KillSwitchRuntimeTests(Base):
    def call(self, method="_call_api", task=TASK):
        model = mock.Mock(return_value="a real answer")
        with mock.patch.object(BedrockClient, "invoke_model", model):
            return getattr(AIService(), method)("hello", task_type=task), model

    def set_off(self, enabled=True, tasks=()):
        ps = PlatformSettings.load()
        ps.ai_enabled, ps.ai_disabled_tasks = enabled, list(tasks)
        ps.save()

    def test_switches_on_by_default_and_model_is_called(self):
        for method in ("_call_api", "_call_api_with_fallback"):
            with self.subTest(method=method):
                text, model = self.call(method)
                self.assertEqual(text, "a real answer")
                self.assertEqual(model.call_count, 1)

    def test_global_off_gives_friendly_text_and_no_model_call(self):
        self.set_off(enabled=False)
        for method in ("_call_api", "_call_api_with_fallback"):
            with self.subTest(method=method):
                text, model = self.call(method)
                self.assertEqual(text, ai_switches.SWITCHED_OFF_TEXT)
                model.assert_not_called()
        self.assertIn("switched off", ai_switches.SWITCHED_OFF_TEXT)
        self.assertIn("المساعد الذكي", ai_switches.SWITCHED_OFF_TEXT)

    def test_one_task_off_blocks_only_that_task(self):
        self.set_off(tasks=[TASK.value])
        text, model = self.call()
        self.assertEqual(text, ai_switches.SWITCHED_OFF_TEXT)
        model.assert_not_called()
        text, model = self.call(task=TaskType.COURSE_GENERATION)
        self.assertEqual(text, "a real answer")
        self.assertEqual(model.call_count, 1)

    def test_invoke_model_makes_no_bedrock_call_when_off(self):
        self.set_off(enabled=False)
        client = BedrockClient()
        fake = mock.Mock()
        with mock.patch.object(BedrockClient, "client", new_callable=mock.PropertyMock, return_value=fake):
            self.assertEqual(client.invoke_model("m", "hi", feature=TASK.value), "")
        fake.converse.assert_not_called()

    def test_database_error_leaves_ai_on(self):
        with mock.patch.object(PlatformSettings.objects, "filter", side_effect=RuntimeError("db down")):
            self.assertFalse(ai_switches.is_off(TASK.value))


class SwitchApiTests(Base):
    def post(self, scope, enabled, reason="maintenance", client=None):
        return (client or self.c).post(
            f"{BASE}switches/", {"scope": scope, "enabled": enabled, "reason": reason}, format="json"
        )

    def test_get_lists_state_and_tasks(self):
        r = self.c.get(f"{BASE}switches/")
        self.assertEqual(r.status_code, 200)
        body = r.json()
        self.assertTrue(body["enabled"])
        self.assertEqual(body["disabled_tasks"], [])
        self.assertIn(TASK.value, body["tasks"])

    def test_global_toggle_changes_state_and_writes_one_audit_row(self):
        r = self.post("global", False)
        self.assertEqual(r.status_code, 200, r.content)
        self.assertFalse(r.json()["enabled"])
        self.assertFalse(PlatformSettings.load().ai_enabled)
        row = AdminAuditLog.objects.get(model_name="AISwitch")
        self.assertEqual((row.user_id, row.reason, row.object_id), (self.root.pk, "maintenance", "global"))
        self.assertEqual(row.changes["before"]["enabled"], True)
        self.assertEqual(row.changes["after"]["enabled"], False)
        self.post("global", True)
        self.assertTrue(PlatformSettings.load().ai_enabled)
        self.assertEqual(AdminAuditLog.objects.filter(model_name="AISwitch").count(), 2)

    def test_task_toggle_adds_and_removes_the_task(self):
        self.post(TASK.value, False)
        self.assertEqual(PlatformSettings.load().ai_disabled_tasks, [TASK.value])
        self.post(TASK.value, True)
        self.assertEqual(PlatformSettings.load().ai_disabled_tasks, [])

    def test_bad_input_changes_nothing(self):
        self.assertEqual(self.post("nope", False).status_code, 400)
        self.assertEqual(self.post("global", "yes").status_code, 400)
        self.assertEqual(self.post("global", False, reason="").status_code, 400)
        self.assertEqual(AdminAuditLog.objects.filter(model_name="AISwitch").count(), 0)
        self.assertTrue(PlatformSettings.load().ai_enabled)

    def test_plain_staff_gets_403(self):
        c = APIClient()
        c.force_authenticate(self.staff)
        self.assertEqual(c.get(f"{BASE}switches/").status_code, 403)
        self.assertEqual(self.post("global", False, client=c).status_code, 403)
        self.assertTrue(PlatformSettings.load().ai_enabled)

    def test_anonymous_is_refused(self):
        self.assertIn(self.post("global", False, client=APIClient()).status_code, (401, 403))


class RouteListResetCacheTests(Base):
    def route(self, **over):
        vals = {"task": TASK.value, "provider": "bedrock", "model_id": "route-1", "fallback": ["route-2"]}
        vals.update(over)
        return AITaskRoute.objects.create(**vals)

    def default_id(self):
        return ModelRouter.FALLBACK_CHAINS[TASK][0].model_id

    def test_get_lists_every_task_with_default_or_override(self):
        self.route()
        r = self.c.get(f"{BASE}routes/")
        self.assertEqual(r.status_code, 200)
        rows = {x["task"]: x for x in r.json()["results"]}
        self.assertEqual(set(rows), {t.value for t in TaskType})
        self.assertEqual(rows[TASK.value]["source"], "override")
        self.assertEqual(rows[TASK.value]["model_id"], "route-1")
        other = rows[TaskType.COURSE_GENERATION.value]
        self.assertEqual(other["source"], "default")
        self.assertEqual(other["model_id"], ModelRouter.FALLBACK_CHAINS[TaskType.COURSE_GENERATION][0].model_id)

    def test_override_then_reset_returns_to_default_and_audits(self):
        self.route()
        self.assertEqual(ModelRouter.get_model_for_task(TASK).model_id, "route-1")
        r = self.c.post(f"{BASE}routes/reset/", {"task": TASK.value, "reason": "back to default"}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertTrue(r.json()["reset"])
        self.assertFalse(AITaskRoute.objects.exists())
        self.assertEqual(ModelRouter.get_model_for_task(TASK).model_id, self.default_id())  # no wait for the cache
        row = AdminAuditLog.objects.get(model_name="AITaskRoute", changes__op="reset")
        self.assertEqual(row.reason, "back to default")

    def test_reset_without_override_is_a_no_op_and_bad_input_is_refused(self):
        r = self.c.post(f"{BASE}routes/reset/", {"task": TASK.value, "reason": "x"}, format="json")
        self.assertEqual((r.status_code, r.json()["reset"]), (200, False))
        self.assertEqual(self.c.post(f"{BASE}routes/reset/", {"task": "nope", "reason": "x"}, format="json").status_code, 400)
        self.assertEqual(self.c.post(f"{BASE}routes/reset/", {"task": TASK.value}, format="json").status_code, 400)

    def test_plain_staff_gets_403_on_list_and_reset(self):
        c = APIClient()
        c.force_authenticate(self.staff)
        self.route()
        self.assertEqual(c.get(f"{BASE}routes/").status_code, 403)
        self.assertEqual(c.post(f"{BASE}routes/reset/", {"task": TASK.value, "reason": "x"}, format="json").status_code, 403)
        self.assertTrue(AITaskRoute.objects.exists())

    def test_cache_holds_for_60_seconds_then_expires(self):
        row = self.route()
        clock = {"now": 1000.0}
        with mock.patch.object(ModelRouter, "_route_clock", staticmethod(lambda: clock["now"])):
            self.assertEqual(ModelRouter.get_model_for_task(TASK).model_id, "route-1")
            AITaskRoute.objects.filter(pk=row.pk).update(model_id="route-9")  # queryset update sends no signal
            clock["now"] += 59
            self.assertEqual(ModelRouter.get_model_for_task(TASK).model_id, "route-1")  # still cached
            clock["now"] += 2
            self.assertEqual(ModelRouter.get_model_for_task(TASK).model_id, "route-9")  # expired, read again

    def test_saving_or_deleting_a_route_clears_the_cache_at_once(self):
        self.assertEqual(ModelRouter.get_model_for_task(TASK).model_id, self.default_id())  # caches "no route"
        row = self.route()
        self.assertEqual(ModelRouter.get_model_for_task(TASK).model_id, "route-1")
        row.delete()
        self.assertEqual(ModelRouter.get_model_for_task(TASK).model_id, self.default_id())

    def test_a_database_error_is_not_cached(self):
        self.route()
        with mock.patch.object(AITaskRoute.objects, "filter", side_effect=RuntimeError("db down")):
            self.assertEqual(ModelRouter.get_model_for_task(TASK).model_id, self.default_id())
        self.assertEqual(ModelRouter.get_model_for_task(TASK).model_id, "route-1")
