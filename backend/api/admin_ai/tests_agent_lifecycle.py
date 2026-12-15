"""I1a, I1b, I1c: plan lifecycle, approval, rights intersection, step-up per high-risk step."""
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import RequestFactory, TestCase, override_settings
from django.utils import timezone

from api.access.models import Grant
from api.admin_ai import agent_approval, agent_plans
from api.admin_ai.agent_approval import StepUpNeeded
from api.admin_ai.agent_plans import PlanRefused
from api.admin_ai.models import AgentPlan, AgentStepApproval
from api.core.models import AdminAuditLog
from api.users.models import StaffStepUp

User = get_user_model()
LOW, HIGH = "pricing.view", "pricing.package.edit"


def _user(name, *codes):
    u = User.objects.create_user(email=f"{name}@example.com", password="x-pass-123", is_staff=True)
    for c in codes:
        Grant.objects.create(user=u, code=c)
    return u


def _step(risk="low", permission=LOW, **kw):
    return {"tool": kw.pop("tool", "t_" + risk), "summary": "do it", "params": {"a": 1}, "risk": risk,
            "est_cost": "0.5", "est_seconds": 10, "permission": permission, **kw}


def _req(sid="s1"):
    r = RequestFactory().post("/")
    r.auth = {"sid": sid}
    return r


def _stepup(user, sid="s1", when=None):
    StaffStepUp.objects.update_or_create(user=user, session_key=sid, defaults={"verified_at": when or timezone.now()})


@override_settings(ADMIN_COPILOT_WRITE_ENABLED=True)
class LifecycleBase(TestCase):
    def setUp(self):
        self.req = _user("req", LOW, HIGH)
        self.boss = _user("boss", LOW, HIGH)

    def plan(self, steps=None, autonomy="plan_approval", **kw):
        steps = [_step()] if steps is None else steps
        return agent_plans.create_lifecycle_plan(self.req, steps, autonomy=autonomy, **kw)


class FlagTests(TestCase):
    def test_flag_off_is_inert(self):
        a, b = _user("a", LOW), _user("b", LOW)
        self.assertIsNone(agent_plans.create_lifecycle_plan(a, [_step()]))
        self.assertEqual(AgentPlan.objects.count(), 0)
        p = AgentPlan.objects.create(admin=a, steps=[_step()], autonomy="plan_approval")
        self.assertIsNone(agent_approval.approve_plan(p, b))
        self.assertIsNone(agent_approval.approve_step(p, 0, b))
        self.assertIsNone(agent_plans.revise_plan(p, a, steps=[_step()]))
        self.assertEqual(agent_approval.step_ready(p, 0), (False, "write path is off"))
        p.refresh_from_db()
        self.assertEqual((p.status, p.approved_by_id), ("proposed", None))
        self.assertEqual(AgentStepApproval.objects.count(), 0)
        self.assertEqual(AdminAuditLog.objects.count(), 0)

    def test_flag_is_off_by_default(self):
        from django.conf import settings

        self.assertIs(settings.ADMIN_COPILOT_WRITE_ENABLED, False)


class CreateTests(LifecycleBase):
    def test_default_autonomy_is_suggest_only_and_never_ready(self):
        p = agent_plans.create_lifecycle_plan(self.req, [_step()])
        self.assertEqual((p.autonomy, p.status), ("suggest_only", "proposed"))
        self.assertIsNotNone(p.expires_at)
        self.assertTrue(p.plan_hash)
        with self.assertRaises(PlanRefused):
            agent_approval.approve_plan(p, self.boss)
        self.assertFalse(agent_approval.step_ready(p, 0)[0])

    def test_totals_and_audit_row(self):
        p = self.plan([_step(est_cost="1.25"), _step("high", HIGH, est_cost="2", est_seconds=5)])
        self.assertEqual(agent_plans.plan_totals(p), {"est_cost": "3.2500", "est_seconds": 15, "highest_risk": "high"})
        self.assertEqual(str(p.cost_estimate), "3.2500")
        self.assertEqual(AdminAuditLog.objects.filter(action="agent_plan_create").count(), 1)

    def test_bad_input_refused(self):
        bad = [
            [], "x", [{"tool": "t"}], [_step(risk="extreme")], [_step(permission="")], [_step(est_cost="-1")],
            [_step(est_cost="nan")], [_step(est_seconds="x")],
        ]
        for steps in bad:
            with self.assertRaises(PlanRefused, msg=str(steps)):
                self.plan(steps)
        self.assertEqual(AgentPlan.objects.count(), 0)

    def test_tool_level_above_plan_level_refused(self):
        with self.assertRaises(PlanRefused):
            self.plan(autonomy="step_approval", tool_autonomy={"t_low": "auto_drafts"})
        with self.assertRaises(PlanRefused):
            self.plan(autonomy="nonsense")

    def test_requester_cannot_plan_beyond_own_rights(self):
        weak = _user("weak", LOW)
        with self.assertRaises(PlanRefused):
            agent_plans.create_lifecycle_plan(weak, [_step("high", HIGH)], autonomy="plan_approval")

    def test_secrets_in_params_are_redacted(self):
        p = self.plan([_step(params={"api_key": "abc", "ok": "fine"})])
        self.assertNotIn("abc", str(p.steps))
        self.assertEqual(p.steps[0]["params"]["ok"], "fine")


class TransitionTests(LifecycleBase):
    def test_plan_approval_then_ready(self):
        p = self.plan()
        self.assertEqual(agent_approval.step_ready(p, 0), (False, "plan is not approved"))
        agent_approval.approve_plan(p, self.boss, _req())
        p.refresh_from_db()
        self.assertEqual((p.status, p.approved_by_id, p.approved_hash), ("approved", self.boss.pk, p.plan_hash))
        self.assertEqual(agent_approval.step_ready(p, 0), (True, ""))
        with self.assertRaises(PlanRefused):
            agent_approval.approve_plan(p, self.boss)  # already approved
        self.assertEqual(AdminAuditLog.objects.filter(action="agent_plan_approve", user=self.boss).count(), 1)

    def test_requester_cannot_approve_own_plan(self):
        p = self.plan()
        with self.assertRaises(PlanRefused):
            agent_approval.approve_plan(p, self.req)
        p.refresh_from_db()
        self.assertEqual(p.status, "proposed")

    def test_non_staff_approver_refused(self):
        p = self.plan()
        plain = User.objects.create_user(email="plain@example.com", password="x-pass-123")
        with self.assertRaises(PlanRefused):
            agent_approval.approve_plan(p, plain)

    def test_step_approval_level_needs_each_step(self):
        p = self.plan([_step(tool="a"), _step(tool="b")], autonomy="step_approval")
        agent_approval.approve_plan(p, self.boss)
        self.assertEqual(agent_approval.step_ready(p, 0), (False, "step not approved"))
        agent_approval.approve_step(p, 0, self.boss, _req())
        self.assertTrue(agent_approval.step_ready(p, 0)[0])
        self.assertFalse(agent_approval.step_ready(p, 1)[0])
        self.assertEqual(AdminAuditLog.objects.filter(action="agent_step_approve").count(), 1)

    def test_tool_level_suggest_only_blocks_that_step(self):
        p = self.plan([_step(tool="a"), _step(tool="b")], tool_autonomy={"a": "suggest_only"})
        agent_approval.approve_plan(p, self.boss)
        self.assertEqual(agent_approval.step_ready(p, 0), (False, "suggest only"))
        self.assertTrue(agent_approval.step_ready(p, 1)[0])
        with self.assertRaises(PlanRefused):
            agent_approval.approve_step(p, 0, self.boss)

    def test_auto_drafts_only_skips_low_risk_drafts(self):
        steps = [_step(tool="d", creates_draft=True), _step(tool="n"), _step("high", HIGH, tool="h", creates_draft=True)]
        p = self.plan(steps, autonomy="auto_drafts")
        agent_approval.approve_plan(p, self.boss)
        self.assertTrue(agent_approval.step_ready(p, 0)[0])
        self.assertFalse(agent_approval.step_ready(p, 1)[0])
        self.assertFalse(agent_approval.step_ready(p, 2)[0])

    def test_bad_step_index(self):
        p = self.plan()
        agent_approval.approve_plan(p, self.boss)
        for i in (-1, 5, "0"):
            with self.assertRaises(PlanRefused):
                agent_approval.approve_step(p, i, self.boss)
            self.assertFalse(agent_approval.step_ready(p, i)[0])

    def test_step_before_plan_approval_refused(self):
        p = self.plan()
        with self.assertRaises(PlanRefused):
            agent_approval.approve_step(p, 0, self.boss)


class ExpiryTests(LifecycleBase):
    def test_expired_proposed_plan_cannot_be_approved_and_is_marked(self):
        p = self.plan()
        AgentPlan.objects.filter(pk=p.pk).update(expires_at=timezone.now() - timedelta(seconds=1))
        with self.assertRaises(PlanRefused):
            agent_approval.approve_plan(p, self.boss)
        p.refresh_from_db()
        self.assertEqual(p.status, "expired")
        self.assertEqual(AdminAuditLog.objects.filter(action="agent_plan_expire").count(), 1)

    def test_approved_plan_that_expires_is_not_ready_and_takes_no_step_approval(self):
        p = self.plan(autonomy="step_approval")
        agent_approval.approve_plan(p, self.boss)
        AgentPlan.objects.filter(pk=p.pk).update(expires_at=timezone.now() - timedelta(seconds=1))
        with self.assertRaises(PlanRefused):
            agent_approval.approve_step(p, 0, self.boss)
        self.assertEqual(agent_approval.step_ready(p, 0), (False, "plan expired"))
        self.assertEqual(AgentPlan.objects.get(pk=p.pk).status, "expired")

    def test_expired_plan_cannot_be_revised(self):
        p = self.plan()
        AgentPlan.objects.filter(pk=p.pk).update(expires_at=timezone.now() - timedelta(seconds=1))
        with self.assertRaises(PlanRefused):
            agent_plans.revise_plan(p, self.req, steps=[_step(tool="z")])

    def test_future_plan_is_not_expired(self):
        self.assertFalse(agent_plans.expire_if_due(self.plan()))


class ChangedPlanTests(LifecycleBase):
    def test_change_voids_plan_and_step_approvals(self):
        p = self.plan([_step(tool="a")], autonomy="step_approval")
        agent_approval.approve_plan(p, self.boss)
        agent_approval.approve_step(p, 0, self.boss)
        self.assertTrue(agent_approval.step_ready(p, 0)[0])
        agent_plans.revise_plan(p, self.req, steps=[_step(tool="a", est_cost="9")], request=_req())
        p.refresh_from_db()
        self.assertEqual((p.status, p.approved_by_id, p.approved_hash), ("proposed", None, ""))
        self.assertIsNone(p.approved_at)
        self.assertFalse(agent_approval.step_ready(p, 0)[0])
        row = AgentStepApproval.objects.get()  # kept, not deleted
        self.assertIsNotNone(row.voided_at)
        self.assertEqual(AdminAuditLog.objects.filter(action="agent_plan_revise").count(), 1)
        with self.assertRaises(PlanRefused):
            agent_approval.approve_step(p, 0, self.boss)  # plan must be approved again
        agent_approval.approve_plan(p, self.boss)
        self.assertEqual(agent_approval.step_ready(p, 0), (False, "step not approved"))  # old step approval stays void

    def test_unchanged_revision_keeps_approval(self):
        p = self.plan()
        agent_approval.approve_plan(p, self.boss)
        agent_plans.revise_plan(p, self.req, steps=p.steps)
        p.refresh_from_db()
        self.assertEqual(p.status, "approved")

    def test_autonomy_change_counts_as_change(self):
        p = self.plan()
        agent_approval.approve_plan(p, self.boss)
        agent_plans.revise_plan(p, self.req, autonomy="auto_drafts")
        p.refresh_from_db()
        self.assertEqual(p.status, "proposed")

    def test_edit_in_database_is_detected(self):
        p = self.plan()
        agent_approval.approve_plan(p, self.boss)
        steps = list(p.steps)
        steps[0] = {**steps[0], "est_cost": "99"}
        AgentPlan.objects.filter(pk=p.pk).update(steps=steps)
        self.assertEqual(agent_approval.step_ready(p, 0), (False, "plan changed since approval"))

    def test_only_requester_revises_and_running_plan_is_locked(self):
        p = self.plan()
        with self.assertRaises(PlanRefused):
            agent_plans.revise_plan(p, self.boss, steps=[_step(tool="z")])
        agent_approval.approve_plan(p, self.boss)
        p.refresh_from_db()
        p.advance("running")
        with self.assertRaises(PlanRefused):
            agent_plans.revise_plan(p, self.req, steps=[_step(tool="z")])


class StepUpTests(LifecycleBase):
    def two_high(self):
        p = self.plan([_step("high", HIGH, tool="h1"), _step("high", HIGH, tool="h2")], autonomy="plan_approval")
        agent_approval.approve_plan(p, self.boss)
        return p

    def test_high_risk_step_needs_step_up_even_at_plan_approval_level(self):
        p = self.two_high()
        self.assertEqual(agent_approval.step_ready(p, 0), (False, "step not approved"))
        with self.assertRaises(StepUpNeeded):
            agent_approval.approve_step(p, 0, self.boss, _req())  # no step-up row
        self.assertEqual(AgentStepApproval.objects.count(), 0)

    def test_stale_step_up_refused(self):
        p = self.two_high()
        _stepup(self.boss, when=timezone.now() - timedelta(minutes=30))
        with self.assertRaises(StepUpNeeded):
            agent_approval.approve_step(p, 0, self.boss, _req())

    def test_step_up_of_another_session_refused(self):
        p = self.two_high()
        _stepup(self.boss, sid="other")
        with self.assertRaises(StepUpNeeded):
            agent_approval.approve_step(p, 0, self.boss, _req("s1"))

    def test_one_step_up_covers_one_high_risk_step_only(self):
        p = self.two_high()
        _stepup(self.boss)
        agent_approval.approve_step(p, 0, self.boss, _req())
        self.assertTrue(agent_approval.step_ready(p, 0)[0])
        with self.assertRaises(StepUpNeeded):
            agent_approval.approve_step(p, 1, self.boss, _req())  # same verification reused
        self.assertFalse(agent_approval.step_ready(p, 1)[0])
        _stepup(self.boss, when=timezone.now() + timedelta(seconds=1))  # a new second factor
        agent_approval.approve_step(p, 1, self.boss, _req())
        self.assertTrue(agent_approval.step_ready(p, 1)[0])
        a = AgentStepApproval.objects.order_by("step_index")
        self.assertTrue(all(x.high_risk and x.step_up_verified_at for x in a))
        self.assertNotEqual(a[0].step_up_verified_at, a[1].step_up_verified_at)

    def test_low_risk_step_needs_no_step_up(self):
        p = self.plan([_step(tool="a")], autonomy="step_approval")
        agent_approval.approve_plan(p, self.boss)
        row = agent_approval.approve_step(p, 0, self.boss)
        self.assertFalse(row.high_risk)
        self.assertIsNone(row.step_up_verified_at)


class RightsIntersectionTests(LifecycleBase):
    def test_approver_with_more_rights_cannot_grant_beyond_requester(self):
        p = self.plan([_step("high", HIGH, tool="h")])
        Grant.objects.filter(user=self.req, code=HIGH).delete()  # requester lost the right after planning
        with self.assertRaises(PlanRefused):
            agent_approval.approve_plan(p, self.boss)  # boss still holds HIGH
        self.assertEqual(AgentPlan.objects.get(pk=p.pk).status, "proposed")

    def test_approver_with_fewer_rights_cannot_approve(self):
        p = self.plan([_step("high", HIGH, tool="h")])
        weak = _user("weak", LOW)
        with self.assertRaises(PlanRefused):
            agent_approval.approve_plan(p, weak)
        self.assertEqual(AgentPlan.objects.get(pk=p.pk).status, "proposed")

    def test_step_approval_rechecks_rights(self):
        p = self.plan([_step(tool="a"), _step("high", HIGH, tool="h")], autonomy="step_approval")
        agent_approval.approve_plan(p, self.boss)
        Grant.objects.filter(user=self.boss, code=HIGH).delete()  # approver lost it
        _stepup(self.boss)
        with self.assertRaises(PlanRefused):
            agent_approval.approve_step(p, 1, self.boss, _req())
        agent_approval.approve_step(p, 0, self.boss, _req())  # a step inside the shared rights still works

    def test_effective_rights_is_the_intersection(self):
        weak = _user("weak", LOW)
        self.assertEqual(agent_approval.effective_rights(self.req, weak), {LOW})
        self.assertEqual(agent_approval.effective_rights(weak, self.req), {LOW})

    def test_inactive_requester_has_no_rights(self):
        p = self.plan()
        User.objects.filter(pk=self.req.pk).update(is_active=False)
        p = AgentPlan.objects.get(pk=p.pk)
        with self.assertRaises(PlanRefused):
            agent_approval.approve_plan(p, self.boss)
