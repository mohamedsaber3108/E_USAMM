"""P08 T3 (agent permission and ai.agent kill switch) and T6 (per-admin and per-tool caps)."""

import os
from unittest import mock

from api.admin_ai.operator_test_util import _operator_on

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase
from rest_framework.test import APIClient

from api.access.models import Grant
from api.admin_ai.flags import DEFAULTS, is_enabled
from api.admin_ai.models import AIBudget, AIUsageDay, FeatureFlag
from api.admin_ai.operator_policy import DISABLED_MESSAGE
from api.core.models import AdminAuditLog
from api.core.permission_catalogue import CATALOGUE, has_catalogue_permission
from services import ai_budget

User = get_user_model()
URL = "/api/v1/admin/chat/"
SERVICE = "services.admin_ai_service.get_admin_ai_service"
VIEW = "api.admin_ai.views.AdminAIChatView"
PW = "Str0ng-Test-Pass!42"
OK = {"response": "ok", "success": True, "action": "list_courses"}


class Base(TestCase):
    def setUp(self):
        _operator_on(self)
        self.admin = User.objects.create_user(email="a@t.com", password=PW, is_staff=True)
        Grant.objects.create(user=self.admin, code="ai_agent.use")
        self.client = APIClient()
        self.client.force_authenticate(self.admin)

    def chat(self, action="list_courses", client=None):
        fake = mock.Mock()
        fake.analyze_admin_intent.return_value = {"action": action, "parameters": {}}
        with mock.patch(SERVICE, return_value=fake) as svc, mock.patch(f"{VIEW}._handle_list_courses", return_value=OK) as h:
            res = (client or self.client).post(URL, {"message": "list"}, format="json")
        return res, svc, h


class CatalogueAndGateTests(Base):
    def test_codes_exist_and_are_role_only(self):
        for code, sens in (("ai_agent.use", "high"), ("ai_agent.plan", "high"), ("ai_agent.approve", "critical")):
            self.assertTrue(CATALOGUE[code].role_only)
            self.assertEqual(CATALOGUE[code].sensitivity, sens)

    def test_superuser_passes_and_plain_staff_does_not(self):
        root = User.objects.create_superuser(email="r@t.com", password=PW)
        plain = User.objects.create_user(email="p@t.com", password=PW, is_staff=True)
        self.assertTrue(has_catalogue_permission(root, "ai_agent.approve"))
        self.assertFalse(has_catalogue_permission(plain, "ai_agent.use"))
        self.assertFalse(has_catalogue_permission(self.admin, "ai_agent.approve"))  # only .use was granted

    def test_staff_without_the_code_gets_403_and_nothing_runs(self):
        plain = User.objects.create_user(email="p@t.com", password=PW, is_staff=True)
        c = APIClient()
        c.force_authenticate(plain)
        res, svc, h = self.chat(client=c)
        self.assertEqual(res.status_code, 403)
        svc.assert_not_called()
        h.assert_not_called()

    def test_non_staff_gets_403(self):
        c = APIClient()
        c.force_authenticate(User.objects.create_user(email="l@t.com", password=PW))
        self.assertEqual(self.chat(client=c)[0].status_code, 403)

    def test_staff_with_the_code_works(self):
        res, _, h = self.chat()
        self.assertEqual(res.status_code, 200, res.content)
        h.assert_called_once()

    def test_flag_is_on_by_default_and_no_row_is_seeded(self):
        self.assertTrue(DEFAULTS["ai.agent"])
        self.assertTrue(is_enabled("ai.agent", self.admin))
        self.assertFalse(FeatureFlag.objects.filter(key="ai.agent").exists())

    def test_flag_off_gives_503_with_the_existing_message_and_no_model_call(self):
        FeatureFlag.objects.update_or_create(key="ai.agent", defaults={"enabled": False})
        res, svc, h = self.chat()
        self.assertEqual(res.status_code, 503)
        self.assertEqual(res.json()["response"], DISABLED_MESSAGE)
        self.assertEqual(res.json()["error"], "operator_disabled")
        svc.assert_not_called()
        h.assert_not_called()

    def test_flag_read_error_turns_the_agent_off(self):
        with mock.patch("api.admin_ai.flags.is_enabled", side_effect=RuntimeError("db down")):
            res, svc, _ = self.chat()
        self.assertEqual(res.status_code, 503)
        svc.assert_not_called()

    def test_env_switch_off_gives_503_even_with_flag_on(self):
        with mock.patch.dict(os.environ, {"ADMIN_AI_OPERATOR_ENABLED": "off"}):
            res, svc, _ = self.chat()
        self.assertEqual(res.status_code, 503)
        svc.assert_not_called()


class AgentCapTests(Base):
    def env(self, admin=None, tool=None):
        vals = {}
        if admin is not None:
            vals["AI_AGENT_ADMIN_DAILY_MAX"] = str(admin)
        if tool is not None:
            vals["AI_AGENT_TOOL_DAILY_MAX"] = str(tool)
        return mock.patch.dict(os.environ, vals)

    def test_under_the_cap_runs_and_counts_in_the_database(self):
        with self.env(admin=5, tool=5):
            for _ in range(3):
                res, _, h = self.chat()
                self.assertTrue(res.json()["success"])
        self.assertEqual(AIUsageDay.objects.get(user_id=ai_budget.AGENT_ADMIN_BASE + self.admin.id).calls, 3)
        self.assertEqual(AIUsageDay.objects.get(user_id=ai_budget._tool_id("list_courses")).calls, 3)

    def test_admin_cap_hard_stops_with_message_audit_row_and_no_handler(self):
        with self.env(admin=2, tool=50):
            self.chat()
            self.chat()
            res, _, h = self.chat()
        body = res.json()
        self.assertFalse(body["success"])
        self.assertEqual((body["action"], body["error"]), ("capped", "agent_cap"))
        self.assertEqual(body["response"], ai_budget.AGENT_CAP_TEXT)
        self.assertIn("daily limit", body["response"])
        self.assertIn("الوكيل الذكي", body["response"])
        h.assert_not_called()
        row = AdminAuditLog.objects.get(action="ai_agent_cap_stop")
        self.assertEqual((row.user, row.changes["scope"], row.changes["tool"], row.changes["cap"]), (self.admin, "admin", "list_courses", 2))

    def test_tool_cap_stops_other_admins_too_and_a_capped_call_is_not_counted(self):
        other = User.objects.create_user(email="b@t.com", password=PW, is_staff=True)
        Grant.objects.create(user=other, code="ai_agent.use")
        c2 = APIClient()
        c2.force_authenticate(other)
        with self.env(admin=50, tool=2):
            self.chat()
            self.chat(client=c2)
            res, _, h = self.chat(client=c2)
        self.assertEqual(res.json()["error"], "agent_cap")
        self.assertEqual(AdminAuditLog.objects.get(action="ai_agent_cap_stop").changes["scope"], "tool")
        self.assertEqual(AIUsageDay.objects.get(user_id=ai_budget._tool_id("list_courses")).calls, 2)
        # the admin count rolled back with the refused call
        self.assertEqual(AIUsageDay.objects.get(user_id=ai_budget.AGENT_ADMIN_BASE + other.id).calls, 1)

    def test_warning_row_is_written_once_at_the_alert_level(self):
        AIBudget.objects.create(scope="agent", period="daily", alert_pct=50)
        with self.env(admin=4, tool=50):
            for _ in range(3):
                self.chat()
        warns = AdminAuditLog.objects.filter(action="ai_agent_cap_warn")
        self.assertEqual(warns.count(), 1)  # reached at the 2nd call of 4, not repeated on the 3rd
        self.assertEqual((warns[0].changes["scope"], warns[0].changes["used"], warns[0].changes["alert_pct"]), ("admin", 2, 50))

    def test_default_alert_level_is_80_when_no_budget_row(self):
        with self.env(admin=5, tool=50):
            for _ in range(3):
                self.chat()
            self.assertFalse(AdminAuditLog.objects.filter(action="ai_agent_cap_warn").exists())
            self.chat()  # 4 of 5 = 80 percent
        self.assertEqual(AdminAuditLog.objects.filter(action="ai_agent_cap_warn").count(), 1)

    def test_counts_survive_a_cache_flush(self):
        with self.env(admin=2, tool=50):
            self.chat()
            self.chat()
            cache.clear()
            res, _, h = self.chat()
        self.assertEqual(res.json()["error"], "agent_cap")
        h.assert_not_called()

    def test_unreadable_count_stops_the_tool(self):
        with mock.patch("services.ai_budget._reserve", side_effect=RuntimeError("db down")):
            res, _, h = self.chat()
        self.assertEqual(res.json()["error"], "agent_cap")
        h.assert_not_called()

    def test_refused_and_no_tool_actions_are_not_counted(self):
        with self.env(admin=1, tool=1):
            self.chat(action="delete_everything")
            self.chat(action="unknown")
        self.assertFalse(AIUsageDay.objects.filter(user_id__gte=ai_budget.AGENT_ADMIN_BASE).exists())

    def test_model_call_cap_is_unchanged(self):
        with mock.patch.dict(os.environ, {"AI_DAILY_CALL_MAX": "1"}):
            self.assertTrue(ai_budget.reserve_call())
            self.assertFalse(ai_budget.reserve_call())


class AgentCapsApiTests(Base):
    def test_state_endpoint_shows_caps_counts_and_states(self):
        root = User.objects.create_superuser(email="r@t.com", password=PW)
        with mock.patch.dict(os.environ, {"AI_AGENT_ADMIN_DAILY_MAX": "2", "AI_AGENT_TOOL_DAILY_MAX": "10"}):
            self.chat()
            self.chat()
            c = APIClient()
            c.force_authenticate(root)
            body = c.get("/api/v1/admin/ai-control/agent-caps/").json()
        self.assertEqual(body["caps"], {"admin": 2, "tool": 10})
        self.assertEqual(body["admins"], [{"admin_id": self.admin.id, "used": 2, "state": "breached"}])
        self.assertEqual(body["tools"], [{"tool": "list_courses", "used": 2, "state": "ok"}])

    def test_state_endpoint_is_staff_only(self):
        self.assertEqual(self.client.get("/api/v1/admin/ai-control/agent-caps/").status_code, 403)
        self.assertIn(APIClient().get("/api/v1/admin/ai-control/agent-caps/").status_code, (401, 403))
