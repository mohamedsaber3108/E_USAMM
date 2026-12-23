"""P26 copilot execute v2: real executors, server-issued approval, replay and hard-deny tests."""
from datetime import timedelta
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from api.access.models import Grant
from api.admin_ai import agent_executors
from api.admin_ai.agent_plans import PlanRefused
from api.admin_ai.models import AgentPlan, AgentToolCall
from api.core.models import AdminAuditLog
from api.courses.models import Course, CourseBundle, CourseCategory, Domain
from api.notifications.models import OutboxEmail
from services.quality_assurance_service import QualityAssuranceService

User = get_user_model()
BASE = "/api/v1/admin/copilot/plans/"
PASS = {"valid": True, "blocking_issues": [], "warnings": []}
FAIL = {"valid": False, "blocking_issues": ["only 3 cards"], "warnings": []}
CODES = ["courses.course.publish", "courses.course.unpublish", "notifications.message.create", "courses.bundle.edit"]


def _staff(name, *codes):
    u = User.objects.create_user(email=f"{name}@example.com", password="x-pass-123", is_staff=True)
    for c in codes:
        Grant.objects.create(user=u, code=c)
    return u


def _client(user):
    c = APIClient()
    c.force_authenticate(user)
    return c


@override_settings(ADMIN_COPILOT_WRITE_ENABLED=True)
class Base(TestCase):
    def setUp(self):
        self.req = _staff("req", "ai_agent.plan", *CODES)
        self.boss = _staff("boss", "ai_agent.approve", *CODES)
        self.rc, self.bc = _client(self.req), _client(self.boss)
        domain = Domain.objects.create(name="Tech", slug="tech", icon="x")
        cat = CourseCategory.objects.create(name="Prog", slug="prog", domain=domain)
        teacher = User.objects.create_user(email="t@t.com", password="pw12345!")
        self.course = Course.objects.create(title="Py", slug="py", description="d", category=cat,
                                            instructor=teacher, status="draft", duration_hours=1)
        self.bundle = CourseBundle.objects.create(title="B", is_official=True)
        self.learner = User.objects.create_user(email="l@t.com", password="pw12345!")

    def step(self, tool, **params):
        return {"tool": tool, "params": params, "est_cost": "0", "est_seconds": 1}

    def propose(self, *steps, client=None):
        r = (client or self.rc).post(BASE, {"steps": list(steps)}, format="json")
        return r

    def approved(self, *steps):
        """Propose, approve the plan and every step as the other person. Returns the plan json."""
        r = self.propose(*steps)
        self.assertEqual(r.status_code, 201, r.content)
        plan = r.json()
        h = {"plan_hash": plan["plan_hash"]}
        self.assertEqual(self.bc.post(f"{BASE}{plan['id']}/approve/", h, format="json").status_code, 200)
        for i in range(len(steps)):
            self.assertEqual(self.bc.post(f"{BASE}{plan['id']}/steps/{i}/approve/", h, format="json").status_code, 200)
        return plan

    def run_step(self, plan, i=0, client=None):
        return (client or self.rc).post(f"{BASE}{plan['id']}/steps/{i}/run/", {}, format="json")


class ExecutorTests(Base):
    def test_publish_course_changes_the_course(self):
        plan = self.approved(self.step("publish_course", course_id=self.course.pk))
        with mock.patch.object(QualityAssuranceService, "validate_for_publishing", return_value=PASS):
            r = self.run_step(plan)
        self.assertEqual(r.status_code, 200, r.content)
        self.course.refresh_from_db()
        self.assertEqual(self.course.status, "published")
        self.assertIsNotNone(self.course.published_at)
        self.assertEqual(AgentPlan.objects.get(pk=plan["id"]).status, "done")

    def test_publish_is_blocked_by_the_quality_gate(self):
        plan = self.approved(self.step("publish_course", course_id=self.course.pk))
        with mock.patch.object(QualityAssuranceService, "validate_for_publishing", return_value=FAIL):
            r = self.run_step(plan)
        self.assertEqual(r.status_code, 422)
        self.course.refresh_from_db()
        self.assertEqual(self.course.status, "draft")
        self.assertEqual(AgentToolCall.objects.get().status, "failed")
        self.assertEqual(AgentPlan.objects.get(pk=plan["id"]).status, "failed")

    def test_unpublish_course_changes_the_course(self):
        Course.objects.filter(pk=self.course.pk).update(status="published")
        plan = self.approved(self.step("unpublish_course", course_id=self.course.pk))
        self.assertEqual(self.run_step(plan).status_code, 200)
        self.course.refresh_from_db()
        self.assertEqual(self.course.status, "draft")

    def test_send_notification_goes_through_the_outbox(self):
        plan = self.approved(self.step("send_notification", user_id=self.learner.pk, subject="Hi", body="A <b>note</b>"))
        self.assertEqual(self.run_step(plan).status_code, 200)
        row = OutboxEmail.objects.get(user=self.learner)
        self.assertEqual((row.subject, row.category), ("Hi", "copilot_notice"))
        self.assertIn("&lt;b&gt;", row.html_content)

    def test_add_course_to_bundle_changes_the_bundle(self):
        plan = self.approved(self.step("add_course_to_bundle", bundle_id=self.bundle.pk, course_id=self.course.pk))
        self.assertEqual(self.run_step(plan).status_code, 200)
        self.assertEqual(list(self.bundle.courses.all()), [self.course])

    def test_personal_bundle_is_refused(self):
        mine = CourseBundle.objects.create(title="Mine", user=self.learner, is_official=False)
        r = self.propose(self.step("add_course_to_bundle", bundle_id=mine.pk, course_id=self.course.pk))
        self.assertEqual(r.status_code, 400)

    def test_audit_rows_and_tool_call_written(self):
        plan = self.approved(self.step("unpublish_course", course_id=self.course.pk))
        self.run_step(plan)
        row = AdminAuditLog.objects.get(action="agent_step_run")
        self.assertEqual(row.user_id, self.req.pk)
        self.assertEqual(AdminAuditLog.objects.filter(action="agent_plan_approve").count(), 1)
        self.assertEqual(AdminAuditLog.objects.filter(action="agent_step_approve").count(), 1)
        call = AgentToolCall.objects.get()
        self.assertEqual((call.tool, call.status, call.ids), ("unpublish_course", "ok", [0]))


class ConfirmationTests(Base):
    def test_replay_is_refused(self):
        plan = self.approved(self.step("send_notification", user_id=self.learner.pk, subject="Hi", body="x"),
                             self.step("unpublish_course", course_id=self.course.pk))
        self.assertEqual(self.run_step(plan, 0).status_code, 200)
        r = self.run_step(plan, 0)
        self.assertEqual((r.status_code, r.json()["code"]), (403, "already_run"))
        self.assertEqual(OutboxEmail.objects.count(), 1)

    def test_own_plan_cannot_be_approved(self):
        plan = self.propose(self.step("unpublish_course", course_id=self.course.pk)).json()
        both = _staff("both", "ai_agent.approve", "ai_agent.plan", *CODES)
        mine = self.propose(self.step("unpublish_course", course_id=self.course.pk), client=_client(both)).json()
        r = _client(both).post(f"{BASE}{mine['id']}/approve/", {"plan_hash": mine["plan_hash"]}, format="json")
        self.assertEqual((r.status_code, r.json()["code"]), (403, "own_plan"))
        self.assertEqual(plan["status"], "proposed")

    def test_requester_cannot_confirm_by_sending_a_flag(self):
        plan = self.propose(self.step("unpublish_course", course_id=self.course.pk)).json()
        r = self.rc.post(f"{BASE}{plan['id']}/steps/0/run/", {"confirmed": True, "approved": True}, format="json")
        self.assertEqual(r.status_code, 403)
        self.assertEqual(AgentToolCall.objects.count(), 0)

    def test_step_not_approved_cannot_run(self):
        plan = self.propose(self.step("unpublish_course", course_id=self.course.pk)).json()
        self.bc.post(f"{BASE}{plan['id']}/approve/", {"plan_hash": plan["plan_hash"]}, format="json")
        r = self.run_step(plan)
        self.assertEqual((r.status_code, r.json()["code"]), (403, "b_step_not_approved"))

    def test_expired_plan_refused(self):
        plan = self.approved(self.step("unpublish_course", course_id=self.course.pk))
        AgentPlan.objects.filter(pk=plan["id"]).update(expires_at=timezone.now() - timedelta(seconds=1))
        r = self.run_step(plan)
        self.assertEqual((r.status_code, r.json()["code"]), (403, "b_expired"))

    def test_changed_args_refused(self):
        plan = self.approved(self.step("unpublish_course", course_id=self.course.pk))
        other = Course.objects.create(title="O", slug="o", description="d", category=self.course.category,
                                      instructor=self.course.instructor, status="published", duration_hours=1)
        p = AgentPlan.objects.get(pk=plan["id"])
        p.steps = [{**p.steps[0], "params": {"course_id": other.pk}}]
        p.save()
        r = self.run_step(plan)
        self.assertEqual((r.status_code, r.json()["code"]), (403, "b_changed"))
        other.refresh_from_db()
        self.assertEqual(other.status, "published")

    def test_stale_hash_cannot_approve(self):
        plan = self.propose(self.step("unpublish_course", course_id=self.course.pk)).json()
        r = self.bc.post(f"{BASE}{plan['id']}/approve/", {"plan_hash": "0" * 64}, format="json")
        self.assertEqual((r.status_code, r.json()["code"]), (409, "hash_mismatch"))
        r = self.bc.post(f"{BASE}{plan['id']}/approve/", {}, format="json")
        self.assertEqual(r.status_code, 409)

    def test_other_user_cannot_run(self):
        plan = self.approved(self.step("unpublish_course", course_id=self.course.pk))
        r = self.run_step(plan, client=self.bc)  # approver is not the requester, and lacks ai_agent.plan
        self.assertIn(r.status_code, (403, 404))
        self.assertEqual(AgentToolCall.objects.count(), 0)

    def test_requester_losing_the_right_stops_the_run(self):
        plan = self.approved(self.step("unpublish_course", course_id=self.course.pk))
        Grant.objects.filter(user=self.req, code="courses.course.unpublish").delete()
        r = self.run_step(plan)
        self.assertEqual((r.status_code, r.json()["code"]), (403, "b_rights"))


class PermissionAndFlagTests(Base):
    def test_per_tool_permission_checked_at_propose(self):
        weak = _staff("weak", "ai_agent.plan", "courses.course.unpublish")
        r = self.propose(self.step("publish_course", course_id=self.course.pk), client=_client(weak))
        self.assertEqual((r.status_code, r.json()["code"]), (400, "requester_lacks"))

    def test_non_staff_is_403(self):
        c = _client(self.learner)
        self.assertEqual(c.post(BASE, {"steps": []}, format="json").status_code, 403)
        self.assertEqual(c.post(f"{BASE}{'0' * 32}/approve/", {}, format="json").status_code, 403)
        self.assertEqual(c.post(f"{BASE}{'0' * 32}/steps/0/run/", {}, format="json").status_code, 403)

    def test_staff_without_the_code_is_403(self):
        plain = _staff("plain")
        self.assertEqual(_client(plain).post(BASE, {"steps": []}, format="json").status_code, 403)

    def test_anonymous_is_denied(self):
        self.assertIn(APIClient().post(BASE, {}, format="json").status_code, (401, 403))

    def test_flag_off_is_404_and_writes_nothing(self):
        with override_settings(ADMIN_COPILOT_WRITE_ENABLED=False):
            step = self.step("unpublish_course", course_id=self.course.pk)
            self.assertEqual(self.rc.post(BASE, {"steps": [step]}, format="json").status_code, 404)
            self.assertEqual(self.bc.post(f"{BASE}{'0' * 32}/approve/", {}, format="json").status_code, 404)
            self.assertEqual(self.bc.post(f"{BASE}{'0' * 32}/steps/0/approve/", {}, format="json").status_code, 404)
            self.assertEqual(self.rc.post(f"{BASE}{'0' * 32}/steps/0/run/", {}, format="json").status_code, 404)
        self.assertEqual(AgentPlan.objects.count(), 0)

class FlagDefaultTests(TestCase):
    def test_flag_is_off_by_default(self):
        from django.conf import settings

        self.assertIs(settings.ADMIN_COPILOT_WRITE_ENABLED, False)


class HardDenyTests(Base):
    def test_each_denied_tool_is_refused_at_propose(self):
        for tool in ("delete_course", "remove_user", "refund_payment", "approve_refund", "change_user_role",
                     "grant_permission", "set_permission", "read_secret", "get_api_key", "update_settings",
                     "set_env_config", "rotate_credential", "reset_password", "drop_table"):
            r = self.propose({"tool": tool, "params": {}, "est_cost": "0", "est_seconds": 1})
            self.assertEqual((r.status_code, r.json()["code"]), (400, "tool_unknown"), tool)
        self.assertEqual(AgentPlan.objects.count(), 0)

    def test_unknown_tool_is_refused(self):
        r = self.propose({"tool": "make_coffee", "params": {}, "est_cost": "0", "est_seconds": 1})
        self.assertEqual((r.status_code, r.json()["code"]), (400, "tool_unknown"))

    def test_read_tool_is_not_executable(self):
        r = self.propose({"tool": "view_pricing", "params": {}, "est_cost": "0", "est_seconds": 1})
        self.assertEqual(r.status_code, 400)

    def test_a_denied_tool_planted_in_a_plan_never_runs(self):
        """Even if a plan row holds a denied tool (made outside the API), run_step refuses it."""
        plan = self.approved(self.step("unpublish_course", course_id=self.course.pk))
        with mock.patch.object(agent_executors, "denied", return_value=True):
            r = self.run_step(plan)
        self.assertEqual((r.status_code, r.json()["code"]), (403, "tool_unknown"))
        self.course.refresh_from_db()
        self.assertEqual(AgentToolCall.objects.count(), 0)

    def test_secret_names_in_params_are_masked_in_the_stored_plan(self):
        r = self.propose(self.step("unpublish_course", course_id=self.course.pk, api_key="AKIAABCDEFGHIJKLMNOP"))
        self.assertEqual(r.status_code, 201)
        self.assertNotIn("AKIA", str(AgentPlan.objects.get().steps))

    def test_deny_words_do_not_catch_the_four_tools(self):
        for tool in agent_executors.EXECUTORS:
            self.assertFalse(agent_executors.denied(tool), tool)

    def test_bad_params_refused(self):
        for params in ({}, {"course_id": "1"}, {"course_id": True}, {"course_id": 999999}, {"course_id": -1}):
            r = self.propose(self.step("unpublish_course", **params))
            self.assertEqual(r.status_code, 400, params)
        with self.assertRaises(PlanRefused):
            agent_executors.check_steps("x")
