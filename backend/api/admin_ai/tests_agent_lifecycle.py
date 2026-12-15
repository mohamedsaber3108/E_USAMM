"""I1a, I1b, I1c: plan lifecycle, approval, rights intersection, step-up per high-risk step.

I1 fix-1 tests are marked FIX n (n = finding number in the fix order).
"""
from datetime import timedelta
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import RequestFactory, TestCase, override_settings
from django.utils import timezone

from api.access.models import Grant
from api.admin_ai import agent_approval, agent_plans
from api.admin_ai.agent_approval import StepUpNeeded
from api.admin_ai.agent_plans import MSG, PlanRefused
from api.admin_ai.models import AgentPlan, AgentStepApproval, AgentToolCall
from api.core.models import AdminAuditLog
from api.users.models import StaffStepUp

User = get_user_model()
LOW, HIGH, PLAN = "pricing.view", "pricing.package.edit", "ai_agent.plan"
# Registry tools (agent_plans.STEP_TOOLS): permission and risk come from there.
LOW_T, LOW_T2 = "view_pricing", "list_packages"  # pricing.view, low
HIGH_T, HIGH_T2 = "edit_package", "edit_package_price"  # pricing.package.edit, high
DRAFT_T = "draft_course_outline"  # ai_agent.plan, low, makes a draft


def B(key):
    """What step_ready returns for a blocked step."""
    return False, agent_plans.message(key)


def _user(name, *codes):
    u = User.objects.create_user(email=f"{name}@example.com", password="x-pass-123", is_staff=True)
    for c in codes:
        Grant.objects.create(user=u, code=c)
    return u


def _step(tool=LOW_T, **kw):
    return {"tool": tool, "summary": "do it", "params": {"a": 1}, "est_cost": "0.5", "est_seconds": 10, **kw}


def _req(sid="s1"):
    r = RequestFactory().post("/")
    r.auth = {"sid": sid}
    return r


def _stepup(user, sid="s1", when=None):
    StaffStepUp.objects.update_or_create(user=user, session_key=sid, defaults={"verified_at": when or timezone.now()})


@override_settings(ADMIN_COPILOT_WRITE_ENABLED=True)
class LifecycleBase(TestCase):
    def setUp(self):
        self.req = _user("req", LOW, HIGH, PLAN)
        self.boss = _user("boss", LOW, HIGH, PLAN)

    def plan(self, steps=None, autonomy="plan_approval", **kw):
        steps = [_step()] if steps is None else steps
        return agent_plans.create_lifecycle_plan(self.req, steps, autonomy=autonomy, **kw)

    def expire(self, p):
        AgentPlan.objects.filter(pk=p.pk).update(expires_at=timezone.now() - timedelta(seconds=1))


class FlagTests(TestCase):
    def test_flag_off_is_inert(self):
        a, b = _user("a", LOW), _user("b", LOW)
        self.assertIsNone(agent_plans.create_lifecycle_plan(a, [_step()]))
        self.assertEqual(AgentPlan.objects.count(), 0)
        p = AgentPlan.objects.create(admin=a, steps=[_step()], autonomy="plan_approval")
        self.assertIsNone(agent_approval.approve_plan(p, b))
        self.assertIsNone(agent_approval.approve_step(p, 0, b))
        self.assertIsNone(agent_plans.revise_plan(p, a, steps=[_step()]))
        self.assertEqual(agent_approval.step_ready(p, 0), B("b_off"))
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
        p = self.plan([_step(est_cost="1.25"), _step(HIGH_T, est_cost="2", est_seconds=5)])
        self.assertEqual(agent_plans.plan_totals(p), {
            "est_cost": "3.2500", "est_seconds": 15, "unknown_steps": 0, "highest_risk": "high"})
        self.assertEqual(str(p.cost_estimate), "3.2500")
        self.assertEqual(AdminAuditLog.objects.filter(action="agent_plan_create").count(), 1)

    def test_bad_input_refused(self):
        bad = [
            [], "x", [{"tool": "t"}], [_step(est_cost="-1")], [_step(est_cost="nan")], [_step(est_seconds="x")],
            [_step(est_seconds=-1)], [_step(est_cost=None)],  # unknown estimate without a reason
        ]
        for steps in bad:
            with self.assertRaises(PlanRefused, msg=str(steps)):
                self.plan(steps)
        self.assertEqual(AgentPlan.objects.count(), 0)

    def test_tool_level_above_plan_level_refused(self):
        with self.assertRaises(PlanRefused):
            self.plan(autonomy="step_approval", tool_autonomy={LOW_T: "auto_drafts"})
        with self.assertRaises(PlanRefused):
            self.plan(autonomy="nonsense")

    def test_requester_cannot_plan_beyond_own_rights(self):
        weak = _user("weak", LOW)
        with self.assertRaises(PlanRefused):
            agent_plans.create_lifecycle_plan(weak, [_step(HIGH_T)], autonomy="plan_approval")

    def test_secrets_in_params_are_redacted(self):
        p = self.plan([_step(params={"api_key": "abc", "ok": "fine"})])
        self.assertNotIn("abc", str(p.steps))
        self.assertEqual(p.steps[0]["params"]["ok"], "fine")

    # FIX 1
    def test_fix1_permission_risk_and_draft_come_from_the_registry(self):
        p = self.plan([_step(HIGH_T, permission="pricing.view", risk="low", creates_draft=True)])
        s = p.steps[0]
        self.assertEqual((s["permission"], s["risk"], s["creates_draft"]), (HIGH, "high", False))
        # the client value is not what the rights check uses: a user without HIGH is still refused
        weak = _user("weak", LOW)
        with self.assertRaises(PlanRefused):
            agent_plans.create_lifecycle_plan(weak, [_step(HIGH_T, permission=LOW, risk="low")], autonomy="plan_approval")

    def test_fix1_unknown_tool_refused(self):
        with self.assertRaises(PlanRefused) as cm:
            self.plan([_step("delete_everything")])
        self.assertEqual(cm.exception.key, "tool_unknown")
        self.assertEqual(AgentPlan.objects.count(), 0)

    def test_fix1_step_ready_refuses_a_tool_changed_to_unknown_in_the_database(self):
        p = self.plan()
        agent_approval.approve_plan(p, self.boss)
        p = AgentPlan.objects.get(pk=p.pk)
        steps = [{**p.steps[0], "tool": "delete_everything"}]
        new_hash = agent_plans.compute_hash(steps, p.autonomy, p.tool_autonomy)  # hash forged too
        AgentPlan.objects.filter(pk=p.pk).update(steps=steps, plan_hash=new_hash, approved_hash=new_hash)
        self.assertEqual(agent_approval.step_ready(p, 0), B("b_tool"))

    # FIX 9
    def test_fix9_unknown_estimate_is_null_with_a_reason(self):
        p = self.plan([_step(est_cost=None, est_seconds=None, est_reason="Depends on how many courses match."),
                       _step(LOW_T2, est_cost="1", est_seconds=4)])
        s = p.steps[0]
        self.assertEqual((s["est_cost"], s["est_seconds"]), (None, None))
        self.assertIn("how many courses", s["est_reason"])
        self.assertIsNone(p.cost_estimate)
        self.assertEqual(agent_plans.plan_totals(p), {
            "est_cost": None, "est_seconds": None, "unknown_steps": 1, "highest_risk": "low"})
        agent_approval.approve_plan(p, self.boss)  # an unknown estimate does not block approval

    def test_fix9_unknown_estimate_without_reason_refused(self):
        with self.assertRaises(PlanRefused) as cm:
            self.plan([_step(est_cost="", est_seconds=3)])
        self.assertEqual(cm.exception.key, "est_reason")

    # FIX 10
    def test_fix10_refusals_have_english_and_arabic(self):
        for key, (en, ar) in MSG.items():
            self.assertTrue(en and ar and en != ar, key)
            self.assertTrue(any("\u0600" <= c <= "\u06ff" for c in ar), key)
        with self.assertRaises(PlanRefused) as cm:
            self.plan([])
        e = cm.exception
        self.assertEqual((e.en, str(e)), (MSG["need_step"][0], MSG["need_step"][0]))
        self.assertEqual(e.ar, MSG["need_step"][1])


class TransitionTests(LifecycleBase):
    def test_plan_approval_then_ready(self):
        p = self.plan()
        self.assertEqual(agent_approval.step_ready(p, 0), B("b_not_approved"))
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
        p = self.plan([_step(LOW_T), _step(LOW_T2)], autonomy="step_approval")
        agent_approval.approve_plan(p, self.boss)
        self.assertEqual(agent_approval.step_ready(p, 0), B("b_step_not_approved"))
        agent_approval.approve_step(p, 0, self.boss, _req())
        self.assertTrue(agent_approval.step_ready(p, 0)[0])
        self.assertFalse(agent_approval.step_ready(p, 1)[0])
        self.assertEqual(AdminAuditLog.objects.filter(action="agent_step_approve").count(), 1)

    def test_tool_level_suggest_only_blocks_that_step(self):
        p = self.plan([_step(LOW_T), _step(LOW_T2)], tool_autonomy={LOW_T: "suggest_only"})
        agent_approval.approve_plan(p, self.boss)
        self.assertEqual(agent_approval.step_ready(p, 0), B("b_suggest_only"))
        self.assertTrue(agent_approval.step_ready(p, 1)[0])
        with self.assertRaises(PlanRefused):
            agent_approval.approve_step(p, 0, self.boss)

    def test_auto_drafts_only_skips_low_risk_drafts(self):
        steps = [_step(DRAFT_T), _step(LOW_T), _step(HIGH_T, creates_draft=True)]
        p = self.plan(steps, autonomy="auto_drafts")
        agent_approval.approve_plan(p, self.boss)
        self.assertTrue(agent_approval.step_ready(p, 0)[0])
        self.assertFalse(agent_approval.step_ready(p, 1)[0])
        self.assertFalse(agent_approval.step_ready(p, 2)[0])  # client creates_draft=True did not make it a draft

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
        self.expire(p)
        with self.assertRaises(PlanRefused):
            agent_approval.approve_plan(p, self.boss)
        p.refresh_from_db()
        self.assertEqual(p.status, "expired")
        self.assertEqual(AdminAuditLog.objects.filter(action="agent_plan_expire").count(), 1)

    def test_approved_plan_that_expires_is_not_ready_and_takes_no_step_approval(self):
        p = self.plan(autonomy="step_approval")
        agent_approval.approve_plan(p, self.boss)
        self.expire(p)
        with self.assertRaises(PlanRefused):
            agent_approval.approve_step(p, 0, self.boss)
        self.assertEqual(agent_approval.step_ready(p, 0), B("b_expired"))
        self.assertEqual(AgentPlan.objects.get(pk=p.pk).status, "expired")

    def test_expired_plan_cannot_be_revised(self):
        p = self.plan()
        self.expire(p)
        with self.assertRaises(PlanRefused):
            agent_plans.revise_plan(p, self.req, steps=[_step(LOW_T2)])

    def test_future_plan_is_not_expired(self):
        self.assertFalse(agent_plans.expire_if_due(self.plan()))

    # FIX 2
    def test_fix2_running_plan_past_expiry_does_not_run(self):
        p = self.plan(autonomy="step_approval")
        agent_approval.approve_plan(p, self.boss)
        agent_approval.approve_step(p, 0, self.boss)
        p = AgentPlan.objects.get(pk=p.pk)
        p.advance("running")
        self.assertTrue(agent_approval.step_ready(p, 0)[0])
        self.expire(p)
        self.assertEqual(agent_approval.step_ready(p, 0), B("b_expired"))
        self.assertEqual(AgentPlan.objects.get(pk=p.pk).status, "expired")  # moved under a row lock
        self.assertEqual(AdminAuditLog.objects.filter(action="agent_plan_expire").count(), 1)

    def test_fix2_approve_step_refuses_past_expiry_whatever_the_status(self):
        p = self.plan(autonomy="step_approval")
        agent_approval.approve_plan(p, self.boss)
        AgentPlan.objects.get(pk=p.pk).advance("running")
        self.expire(p)
        with self.assertRaises(PlanRefused) as cm:
            agent_approval.approve_step(p, 0, self.boss)
        self.assertEqual(cm.exception.key, "expired")
        # a plan that is already final but past its expiry is not ready either
        q = self.plan()
        agent_approval.approve_plan(q, self.boss)
        AgentPlan.objects.filter(pk=q.pk).update(status="done")
        self.expire(q)
        self.assertEqual(agent_approval.step_ready(q, 0), B("b_expired"))

    def test_fix2_expire_if_due_takes_the_row_lock(self):
        p = self.plan()
        self.expire(p)
        with mock.patch.object(AgentPlan.objects, "select_for_update", wraps=AgentPlan.objects.select_for_update) as lock:
            self.assertTrue(agent_plans.expire_if_due(AgentPlan.objects.get(pk=p.pk)))
        lock.assert_called()


class ChangedPlanTests(LifecycleBase):
    def test_change_voids_plan_and_step_approvals(self):
        p = self.plan([_step(LOW_T)], autonomy="step_approval")
        agent_approval.approve_plan(p, self.boss)
        agent_approval.approve_step(p, 0, self.boss)
        self.assertTrue(agent_approval.step_ready(p, 0)[0])
        agent_plans.revise_plan(p, self.req, steps=[_step(LOW_T, est_cost="9")], request=_req())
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
        self.assertEqual(agent_approval.step_ready(p, 0), B("b_step_not_approved"))  # old step approval stays void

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
        self.assertEqual(agent_approval.step_ready(p, 0), B("b_changed"))

    def test_only_requester_revises_and_running_plan_is_locked(self):
        p = self.plan()
        with self.assertRaises(PlanRefused):
            agent_plans.revise_plan(p, self.boss, steps=[_step(LOW_T2)])
        agent_approval.approve_plan(p, self.boss)
        p.refresh_from_db()
        p.advance("running")
        with self.assertRaises(PlanRefused):
            agent_plans.revise_plan(p, self.req, steps=[_step(LOW_T2)])

    # FIX 7
    def test_fix7_revise_locks_the_row_and_moves_approved_to_proposed_through_transitions(self):
        self.assertIn("proposed", AgentPlan.TRANSITIONS["approved"])
        p = self.plan()
        agent_approval.approve_plan(p, self.boss)
        with mock.patch.object(AgentPlan.objects, "select_for_update", wraps=AgentPlan.objects.select_for_update) as lock, \
                mock.patch.object(AgentPlan, "advance", autospec=True, side_effect=AgentPlan.advance) as adv:
            agent_plans.revise_plan(p, self.req, steps=[_step(LOW_T2)])
        lock.assert_called()
        self.assertEqual([c.args[1] for c in adv.call_args_list], ["proposed"])
        self.assertEqual(AgentPlan.objects.get(pk=p.pk).status, "proposed")

    def test_fix7_revise_refuses_a_plan_that_moved_to_running(self):
        p = self.plan()
        agent_approval.approve_plan(p, self.boss)
        stale = AgentPlan.objects.get(pk=p.pk)  # the caller still holds an "approved" copy
        AgentPlan.objects.get(pk=p.pk).advance("running")
        with self.assertRaises(PlanRefused) as cm:
            agent_plans.revise_plan(stale, self.req, steps=[_step(LOW_T2)])
        self.assertEqual(cm.exception.key, "cannot_change")
        self.assertEqual(AgentPlan.objects.get(pk=p.pk).status, "running")


class StepUpTests(LifecycleBase):
    def two_high(self):
        p = self.plan([_step(HIGH_T), _step(HIGH_T2)], autonomy="plan_approval")
        agent_approval.approve_plan(p, self.boss)
        return p

    def test_high_risk_step_needs_step_up_even_at_plan_approval_level(self):
        p = self.two_high()
        self.assertEqual(agent_approval.step_ready(p, 0), B("b_step_not_approved"))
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
        p = self.plan([_step(LOW_T)], autonomy="step_approval")
        agent_approval.approve_plan(p, self.boss)
        row = agent_approval.approve_step(p, 0, self.boss)
        self.assertFalse(row.high_risk)
        self.assertIsNone(row.step_up_verified_at)

    # FIX 3
    def test_fix3_step_up_is_not_reusable_on_another_plan(self):
        p1 = self.two_high()
        p2 = self.plan([_step(HIGH_T)], autonomy="plan_approval")
        agent_approval.approve_plan(p2, self.boss)
        _stepup(self.boss)
        agent_approval.approve_step(p1, 0, self.boss, _req())
        with self.assertRaises(StepUpNeeded) as cm:
            agent_approval.approve_step(p2, 0, self.boss, _req())  # same verification, other plan
        self.assertEqual(cm.exception.key, "stepup_used")
        _stepup(self.boss, when=timezone.now() + timedelta(seconds=1))
        agent_approval.approve_step(p2, 0, self.boss, _req())

    def test_fix3_step_up_is_bound_to_the_step_it_approved(self):
        p = self.two_high()
        _stepup(self.boss)
        agent_approval.approve_step(p, 0, self.boss, _req())
        row = AgentStepApproval.objects.get(step_index=0)
        self.assertEqual((row.plan_id, row.step_index), (p.pk, 0))
        self.assertIsNotNone(row.step_up_verified_at)
        AgentStepApproval.objects.filter(pk=row.pk).update(step_up_verified_at=None)  # a high-risk approval without one
        self.assertEqual(agent_approval.step_ready(p, 0), B("b_step_not_approved"))

    # FIX 5
    def test_fix5_empty_session_key_never_matches(self):
        p = self.two_high()
        _stepup(self.boss, sid="")  # a stored row with an empty key
        for request in (RequestFactory().post("/"), _req("")):  # no token, and an empty sid
            with self.assertRaises(StepUpNeeded):
                agent_approval.approve_step(p, 0, self.boss, request)
        self.assertEqual(AgentStepApproval.objects.count(), 0)

    # FIX 6
    def test_fix6_refused_approvals_write_an_audit_row(self):
        p = self.two_high()
        with self.assertRaises(StepUpNeeded):
            agent_approval.approve_step(p, 0, self.boss, _req())
        row = AdminAuditLog.objects.get(action="agent_step_approve_refused")
        self.assertEqual((row.user_id, row.changes["reason"], row.changes["step"]), (self.boss.pk, "stepup_needed", 0))
        q = self.plan()
        with self.assertRaises(PlanRefused):
            agent_approval.approve_plan(q, self.req)  # own plan
        row = AdminAuditLog.objects.get(action="agent_plan_approve_refused")
        self.assertEqual((row.user_id, row.changes["reason"]), (self.req.pk, "own_plan"))
        self.assertEqual(AdminAuditLog.objects.filter(action="agent_step_approve").count(), 0)


class RightsIntersectionTests(LifecycleBase):
    def test_approver_with_more_rights_cannot_grant_beyond_requester(self):
        p = self.plan([_step(HIGH_T)])
        Grant.objects.filter(user=self.req, code=HIGH).delete()  # requester lost the right after planning
        with self.assertRaises(PlanRefused):
            agent_approval.approve_plan(p, self.boss)  # boss still holds HIGH
        self.assertEqual(AgentPlan.objects.get(pk=p.pk).status, "proposed")

    def test_approver_with_fewer_rights_cannot_approve(self):
        p = self.plan([_step(HIGH_T)])
        weak = _user("weak", LOW)
        with self.assertRaises(PlanRefused):
            agent_approval.approve_plan(p, weak)
        self.assertEqual(AgentPlan.objects.get(pk=p.pk).status, "proposed")

    def test_step_approval_rechecks_rights(self):
        p = self.plan([_step(LOW_T), _step(HIGH_T)], autonomy="step_approval")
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

    # FIX 4
    def test_fix4_step_ready_rechecks_rights_at_run_time(self):
        p = self.plan()
        agent_approval.approve_plan(p, self.boss)
        self.assertTrue(agent_approval.step_ready(p, 0)[0])
        Grant.objects.filter(user=self.req, code=LOW).delete()  # requester lost the right after approval
        self.assertEqual(agent_approval.step_ready(p, 0), B("b_rights"))
        Grant.objects.create(user=self.req, code=LOW)
        self.assertTrue(agent_approval.step_ready(p, 0)[0])
        Grant.objects.filter(user=self.boss, code=LOW).delete()  # approver lost it
        self.assertEqual(agent_approval.step_ready(p, 0), B("b_rights"))

    def test_fix4_step_ready_refuses_a_deactivated_approver_or_requester(self):
        p = self.plan()
        agent_approval.approve_plan(p, self.boss)
        User.objects.filter(pk=self.boss.pk).update(is_active=False)
        self.assertEqual(agent_approval.step_ready(p, 0), B("b_rights"))
        User.objects.filter(pk=self.boss.pk).update(is_active=True)
        User.objects.filter(pk=self.req.pk).update(is_staff=False)
        self.assertEqual(agent_approval.step_ready(p, 0), B("b_rights"))

    def test_fix4_step_approver_is_rechecked_too(self):
        p = self.plan([_step(LOW_T)], autonomy="step_approval")
        agent_approval.approve_plan(p, self.boss)
        other = _user("other", LOW)
        agent_approval.approve_step(p, 0, other)
        self.assertTrue(agent_approval.step_ready(p, 0)[0])
        Grant.objects.filter(user=other, code=LOW).delete()
        self.assertEqual(agent_approval.step_ready(p, 0), B("b_rights"))


@override_settings(ADMIN_COPILOT_WRITE_ENABLED=True, AGENT_PLANS_DB=True)
class ToolCallGateTests(LifecycleBase):
    # FIX 8
    def test_fix8_write_tool_needs_a_ready_step_of_the_same_tool(self):
        p = self.plan()
        self.assertIsNone(agent_plans.record_tool_call(p, LOW_T, {}, actor=self.boss, step_index=0))  # not approved
        agent_approval.approve_plan(p, self.boss)
        self.assertIsNone(agent_plans.record_tool_call(p, LOW_T, {}, actor=self.boss))  # no step named
        self.assertIsNone(agent_plans.record_tool_call(p, LOW_T2, {}, actor=self.boss, step_index=0))  # other tool
        call = agent_plans.record_tool_call(p, LOW_T, {}, actor=self.boss, step_index=0)
        self.assertIsNotNone(call)
        self.assertEqual(AgentToolCall.objects.count(), 1)

    def test_fix8_write_tool_follows_expiry_rights_and_the_write_flag(self):
        p = self.plan()
        agent_approval.approve_plan(p, self.boss)
        with override_settings(ADMIN_COPILOT_WRITE_ENABLED=False):
            self.assertIsNone(agent_plans.record_tool_call(p, LOW_T, {}, actor=self.boss, step_index=0))
        Grant.objects.filter(user=self.boss, code=LOW).delete()
        self.assertIsNone(agent_plans.record_tool_call(p, LOW_T, {}, actor=self.boss, step_index=0))
        Grant.objects.create(user=self.boss, code=LOW)
        self.expire(p)
        self.assertIsNone(agent_plans.record_tool_call(p, LOW_T, {}, actor=self.boss, step_index=0))
        self.assertEqual(AgentToolCall.objects.count(), 0)

    def test_fix8_read_tool_is_not_gated_by_a_step(self):
        p = self.plan()
        self.assertIsNotNone(agent_plans.record_tool_call(p, "list_courses", {}, actor=self.boss))
