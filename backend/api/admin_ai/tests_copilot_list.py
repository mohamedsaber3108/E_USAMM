"""Copilot page list endpoint (GET copilot/plans/): who sees which plan, and the flag."""
from django.test import override_settings
from rest_framework.test import APIClient

from .tests_copilot_execute import BASE, Base, _client, _staff


class PlanListTests(Base):
    def test_requester_sees_own_plan_with_state(self):
        plan = self.propose(self.step("unpublish_course", course_id=self.course.pk)).json()
        rows = self.rc.get(BASE).json()["results"]
        self.assertEqual([r["id"] for r in rows], [plan["id"]])
        self.assertEqual((rows[0]["mine"], rows[0]["status"], rows[0]["approved_steps"]), (True, "proposed", []))
        self.assertEqual(rows[0]["plan_hash"], plan["plan_hash"])

    def test_approver_sees_open_plan_of_someone_else_and_approvals(self):
        plan = self.propose(self.step("unpublish_course", course_id=self.course.pk)).json()
        rows = self.bc.get(BASE).json()["results"]
        self.assertEqual((rows[0]["id"], rows[0]["mine"], rows[0]["admin_email"]), (plan["id"], False, "req@example.com"))
        h = {"plan_hash": plan["plan_hash"]}
        self.bc.post(f"{BASE}{plan['id']}/approve/", h, format="json")
        self.bc.post(f"{BASE}{plan['id']}/steps/0/approve/", h, format="json")
        row = self.rc.get(BASE).json()["results"][0]
        self.assertEqual((row["status"], row["approved_steps"]), ("approved", [0]))

    def test_run_result_shows_in_list(self):
        plan = self.approved(self.step("unpublish_course", course_id=self.course.pk))
        self.assertEqual(self.run_step(plan).status_code, 200)
        row = self.rc.get(BASE).json()["results"][0]
        self.assertEqual((row["status"], row["calls"][0]["tool"], row["calls"][0]["status"]), ("done", "unpublish_course", "ok"))

    def test_other_requester_does_not_see_my_plan(self):
        self.propose(self.step("unpublish_course", course_id=self.course.pk))
        other = _staff("other", "ai_agent.plan")
        self.assertEqual(_client(other).get(BASE).json()["results"], [])

    def test_finished_plan_of_someone_else_is_hidden_from_approver(self):
        plan = self.approved(self.step("unpublish_course", course_id=self.course.pk))
        self.run_step(plan)
        self.assertEqual(self.bc.get(BASE).json()["results"], [])

    def test_learner_and_anonymous_refused(self):
        self.assertIn(APIClient().get(BASE).status_code, (401, 403))
        self.assertEqual(_client(self.learner).get(BASE).status_code, 403)
        nobody = _staff("nobody")
        self.assertEqual(_client(nobody).get(BASE).status_code, 403)

    @override_settings(ADMIN_COPILOT_WRITE_ENABLED=False)
    def test_flag_off_answers_404(self):
        self.assertEqual(self.rc.get(BASE).status_code, 404)
