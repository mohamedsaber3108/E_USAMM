"""T-12a slice 1: admin AI chat is read-only and has a kill switch. No network, model call mocked."""

import os
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from api.admin_ai.operator_policy import operator_enabled
from api.core.models import AdminAuditLog

User = get_user_model()
URL = "/api/v1/admin/chat/"
PASSWORD = "Str0ng-Test-Pass!42"
SERVICE = "services.admin_ai_service.get_admin_ai_service"
VIEW = "api.admin_ai.views.AdminAIChatView"


class OperatorPolicyTests(TestCase):
    def setUp(self):
        self.staff = User.objects.create_user(email="staff@t.com", password=PASSWORD, is_staff=True)
        self.client = APIClient()
        self.client.force_authenticate(self.staff)

    def _chat(self, intent, message="do it"):
        """Post a message with the model/intent step mocked to return `intent`."""
        fake = mock.Mock()
        fake.analyze_admin_intent.return_value = intent
        with mock.patch(SERVICE, return_value=fake):
            res = self.client.post(URL, {"message": message}, format="json")
        return res, fake

    def test_write_tool_refused_and_not_run(self):
        for action in ("confirm_latest", "confirm_plan", "expand_course", "switch_mode",
                       "create_course", "create_bundle"):
            with self.subTest(action=action):
                with mock.patch(f"{VIEW}._handle_expand_course") as expand, \
                     mock.patch(f"{VIEW}._handle_switch_mode") as switch, \
                     mock.patch(f"{VIEW}._execute_plan") as execute, \
                     mock.patch(f"{VIEW}._handle_plan_course") as plan_course, \
                     mock.patch(f"{VIEW}._handle_plan_bundle") as plan_bundle:
                    res, _ = self._chat({"action": action, "parameters": {"mode": "auto", "course_id": 1}})
                self.assertEqual(res.status_code, 200)
                body = res.json()
                self.assertFalse(body["success"])
                self.assertEqual(body["action"], "refused")
                self.assertIn(action, body["response"])
                for m in (expand, switch, execute, plan_course, plan_bundle):
                    m.assert_not_called()
        self.assertEqual(AdminAuditLog.objects.filter(action="ai_tool_refused").count(), 6)

    def test_unknown_tool_refused(self):
        res, _ = self._chat({"action": "delete_everything", "parameters": {}})
        body = res.json()
        self.assertFalse(body["success"])
        self.assertEqual(body["action"], "refused")
        entry = AdminAuditLog.objects.get(action="ai_tool_refused")
        self.assertEqual(entry.user, self.staff)
        self.assertEqual(entry.changes["tool"], "delete_everything")

    def test_no_tool_answer_is_not_a_refusal(self):
        res, _ = self._chat({"action": "unknown", "parameters": {}, "response": "Try help"})
        body = res.json()
        self.assertEqual(body["response"], "Try help")
        self.assertEqual(body["action"], "none")
        self.assertFalse(AdminAuditLog.objects.filter(action="ai_tool_refused").exists())

    def test_read_tool_allowed(self):
        with mock.patch(f"{VIEW}._handle_list_courses",
                        return_value={"response": "ok", "success": True, "action": "list_courses"}) as h:
            res, _ = self._chat({"action": "list_courses", "parameters": {}})
        self.assertEqual(res.status_code, 200)
        self.assertTrue(res.json()["success"])
        h.assert_called_once()
        self.assertFalse(AdminAuditLog.objects.filter(action="ai_tool_refused").exists())

    def test_help_runs_for_real(self):
        res, _ = self._chat({"action": "help", "parameters": {}})
        self.assertEqual(res.json()["action"], "help")

    def test_kill_switch_off_returns_503_and_no_model_call(self):
        for value in ("0", "false", "off", "no", "garbage"):
            with self.subTest(value=value):
                fake = mock.Mock()
                with mock.patch.dict("os.environ", {"ADMIN_AI_OPERATOR_ENABLED": value}), \
                     mock.patch(SERVICE, return_value=fake) as getter:
                    res = self.client.post(URL, {"message": "list courses"}, format="json")
                self.assertEqual(res.status_code, 503)
                self.assertFalse(res.json()["success"])
                self.assertIn("switched off", res.json()["response"])
                getter.assert_not_called()
                fake.analyze_admin_intent.assert_not_called()

    def test_kill_switch_defaults_and_values(self):
        with mock.patch.dict("os.environ", {}, clear=False):

            os.environ.pop("ADMIN_AI_OPERATOR_ENABLED", None)
            self.assertTrue(operator_enabled())
        for value, expected in (("1", True), ("true", True), (" ON ", True), ("0", False), ("", True), ("maybe", False)):
            with mock.patch.dict("os.environ", {"ADMIN_AI_OPERATOR_ENABLED": value}):
                self.assertEqual(operator_enabled(), expected, value)

    def test_non_staff_still_refused_before_switch_matters(self):
        client = APIClient()
        client.force_authenticate(User.objects.create_user(email="l@t.com", password=PASSWORD))
        self.assertEqual(client.post(URL, {"message": "x"}, format="json").status_code, 403)
