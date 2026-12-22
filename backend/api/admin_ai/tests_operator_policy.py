"""T-12a slice 1: admin AI chat is read-only and has a kill switch. No network, model call mocked."""

import os
from unittest import mock

from api.admin_ai.operator_test_util import _operator_on

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from api.admin_ai.operator_policy import operator_enabled
from api.access.models import Grant
from api.core.models import AdminAuditLog
from api.courses.models import Course, CourseBundle
from services import ai_budget

User = get_user_model()
URL = "/api/v1/admin/chat/"
PASSWORD = "Str0ng-Test-Pass!42"
SERVICE = "services.admin_ai_service.get_admin_ai_service"
VIEW = "api.admin_ai.views.AdminAIChatView"


class OperatorPolicyTests(TestCase):
    def setUp(self):
        _operator_on(self)
        self.staff = User.objects.create_user(email="staff@t.com", password=PASSWORD, is_staff=True)
        Grant.objects.create(user=self.staff, code="ai_agent.use")  # P08 T3: the chat needs this code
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
        for action in ("confirm_latest", "confirm_plan", "expand_course", "switch_mode"):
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
        self.assertEqual(AdminAuditLog.objects.filter(action="ai_tool_refused").count(), 4)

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
            self.assertFalse(operator_enabled())
        for value, expected in (("1", True), ("true", True), (" ON ", True), ("0", False), ("", False), ("maybe", False)):
            with mock.patch.dict("os.environ", {"ADMIN_AI_OPERATOR_ENABLED": value}):
                self.assertEqual(operator_enabled(), expected, value)

    def test_non_staff_still_refused_before_switch_matters(self):
        client = APIClient()
        client.force_authenticate(User.objects.create_user(email="l@t.com", password=PASSWORD))
        self.assertEqual(client.post(URL, {"message": "x"}, format="json").status_code, 403)

    def test_non_string_action_refused_with_audit(self):
        res, _ = self._chat({"action": ["confirm_plan"], "parameters": {}})
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["action"], "refused")
        self.assertTrue(AdminAuditLog.objects.filter(action="ai_tool_refused").exists())

    def test_plain_yes_through_real_matcher_is_refused(self):
        with mock.patch(f"{VIEW}._execute_plan") as execute:
            res = self.client.post(URL, {"message": "yes"}, format="json")
        self.assertEqual(res.json()["action"], "refused")
        self.assertIn("confirm_latest", res.json()["response"])
        execute.assert_not_called()

    def test_roadmap_runs_without_auto_generate_and_writes_no_course(self):
        from api.courses.models import Course

        fake_roadmap = mock.Mock()
        fake_roadmap.create_roadmap.return_value = {
            "existing_courses": [], "gaps": [], "sequence": [], "total_hours": 0,
        }
        before = Course.objects.count()
        with mock.patch("services.roadmap_service.get_roadmap_service", return_value=fake_roadmap):
            res, _ = self._chat({"action": "create_roadmap", "parameters": {"topic": "data"}})
        self.assertTrue(res.json()["success"])
        fake_roadmap.create_roadmap.assert_called_once_with(topic="data", difficulty="beginner", auto_generate=False)
        self.assertEqual(Course.objects.count(), before)

    def _preview(self, action, params):
        from services.admin_ai_service import AdminAIService
        from services.curriculum_planner import CurriculumPlan, ModulePlan

        plan = CurriculumPlan(
            topic="React", audience="professionals", difficulty="beginner",
            modules=[ModulePlan("M1", "و1", ["a"], {"knowledge": 20, "quiz": 15})],
            learning_objectives=["o1"], rationale="why",
        )
        fake = mock.Mock()
        fake.analyze_admin_intent.return_value = {"action": action, "parameters": params}
        fake.store_plan.side_effect = lambda **kw: AdminAIService.store_plan(fake, **kw)
        fake.suggest_bundle_courses.return_value = [{"title": "A", "description": "d"}]
        seen = {}

        def planner(**kw):
            seen["uid"] = ai_budget._user_id.get()
            return plan

        with mock.patch(SERVICE, return_value=fake), \
             mock.patch("services.curriculum_planner.plan_curriculum", side_effect=planner):
            res = self.client.post(URL, {"message": "x"}, format="json")
        return res, fake, seen

    def _assert_preview_text(self, text):
        self.assertIn("preview only", text.lower())
        self.assertIn("cannot be confirmed in this version", text)
        self.assertNotIn('"confirm"', text)
        self.assertNotIn("Reply", text)
        self.assertNotIn("Plan ID", text)

    def test_course_preview_allowed_stores_plan_writes_no_rows(self):
        before = (Course.objects.count(), CourseBundle.objects.count())
        res, fake, _seen = self._preview("create_course", {"title": "React", "difficulty": "beginner"})
        body = res.json()
        self.assertTrue(body["success"])
        self.assertEqual(body["action"], "plan_preview")
        fake.store_plan.assert_called_once()
        self.assertEqual(fake.store_plan.call_args.kwargs["action"], "create_course")
        self._assert_preview_text(body["response"])
        self.assertEqual((Course.objects.count(), CourseBundle.objects.count()), before)
        self.assertTrue(AdminAuditLog.objects.filter(action="ai_plan_course").exists())
        self.assertFalse(AdminAuditLog.objects.filter(action="ai_tool_refused").exists())

    def test_bundle_preview_allowed_stores_plan_writes_no_rows(self):
        before = (Course.objects.count(), CourseBundle.objects.count())
        res, fake, _ = self._preview("create_bundle", {"title": "Web", "course_count": 1})
        body = res.json()
        self.assertTrue(body["success"])
        self.assertEqual(body["action"], "plan_preview")
        self.assertEqual(fake.store_plan.call_args.kwargs["action"], "create_bundle")
        self._assert_preview_text(body["response"])
        self.assertEqual((Course.objects.count(), CourseBundle.objects.count()), before)
        self.assertTrue(AdminAuditLog.objects.filter(action="ai_plan_bundle").exists())

    def test_preview_model_calls_count_against_the_user_cap(self):
        _, _, seen = self._preview("create_course", {"title": "React"})
        self.assertEqual(seen["uid"], self.staff.id)

    def test_confirm_after_preview_is_still_refused(self):
        self._preview("create_course", {"title": "React"})
        for action in ("confirm_latest", "confirm_plan"):
            with self.subTest(action=action):
                with mock.patch(f"{VIEW}._execute_plan") as execute:
                    res, _ = self._chat({"action": action, "parameters": {"plan_id": "x"}})
                self.assertEqual(res.json()["action"], "refused")
                execute.assert_not_called()
        self.assertEqual(Course.objects.count(), 0)
        self.assertEqual(CourseBundle.objects.count(), 0)
