"""I1c (A2-T3): approval of agent plans and of single steps.

Rules, all fail closed:
- Behind ADMIN_COPILOT_WRITE_ENABLED (default off). Flag off: nothing is written, functions return None.
- suggest_only plans cannot be approved and no step of one is ever ready.
- The requester never approves their own plan or steps.
- Rights are the intersection of what the requester and the approver hold now. A step whose
  permission code is outside that intersection cannot be approved. So an approver with more
  rights cannot grant beyond the requester, and an approver with fewer cannot approve it.
- A step that is high risk needs its own fresh second factor (step-up) at the moment of its approval.
  One step-up time is accepted once per plan, so one code cannot cover two high-risk steps.
- Changing the plan (agent_plans.revise_plan) voids every approval. An expired plan approves nothing.
- Every approval write also writes an audit row (core.audit.record, strict).
This module never runs a step. The executor (I2a) must check step_ready before each step.
"""
from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from api.users import staff_mfa
from api.users.models import StaffStepUp

from .agent_plans import PlanRefused, _audit, compute_hash, effective_autonomy, expire_if_due, lifecycle_enabled
from .models import AgentPlan, AgentStepApproval


class StepUpNeeded(PlanRefused):
    """A high-risk step needs a fresh, unused second factor."""

    code = "mfa_step_up_required"


def effective_rights(requester, approver):
    """Permission codes both people hold right now. Nobody can grant what is outside this set."""
    from api.access.roles import held_codes

    return held_codes(requester) & held_codes(approver)


def _check_rights(plan, approver, steps):
    allowed = effective_rights(plan.admin, approver)
    lacking = sorted({s["permission"] for s in steps if s["permission"] not in allowed})
    if lacking:
        raise PlanRefused("Outside the shared rights of requester and approver: " + ", ".join(lacking[:10]))


def _hash_matches(plan):
    """The stored hash, the live steps and (when approved) the approved hash all agree."""
    live = compute_hash(plan.steps, plan.autonomy, plan.tool_autonomy)
    return live == plan.plan_hash and (not plan.approved_hash or plan.approved_hash == live)


def _check_open(plan, approver):
    if approver is None or not (approver.pk and approver.is_active and approver.is_staff):
        raise PlanRefused("The approver must be active staff.")
    if approver.pk == plan.admin_id:
        raise PlanRefused("The requester cannot approve their own plan.")
    if expire_if_due(plan):
        raise PlanRefused("This plan has expired.")
    if not _hash_matches(plan):
        raise PlanRefused("The plan changed outside the approval flow. It needs a new approval.")


def approve_plan(plan, approver, request=None):
    """Approve the whole plan (not its high-risk steps). Returns the plan, or None when the flag is off."""
    if not lifecycle_enabled():
        return None
    expire_if_due(AgentPlan.objects.get(pk=plan.pk))  # persist expiry before any refusal rolls back
    with transaction.atomic():
        plan = AgentPlan.objects.select_for_update().get(pk=plan.pk)
        if plan.status != AgentPlan.STATUS_PROPOSED:
            raise PlanRefused(f"A {plan.status} plan cannot be approved.")
        if plan.autonomy == AgentPlan.AUTONOMY_SUGGEST_ONLY:
            raise PlanRefused("A suggest-only plan cannot be approved. Raise its autonomy first.")
        _check_open(plan, approver)
        _check_rights(plan, approver, plan.steps)
        plan.approved_hash = plan.plan_hash
        plan.approved_at = timezone.now()
        plan.save(update_fields=["approved_hash", "approved_at", "updated_at"])
        plan.advance(AgentPlan.STATUS_APPROVED, approver=approver)  # sets approved_by
        _audit(approver, "agent_plan_approve", plan, request, plan_hash=plan.plan_hash, steps=len(plan.steps))
    return plan


def step_needs_approval(plan, step):
    """High risk always needs a step approval. Otherwise only the step_approval level does.

    auto_drafts skips it only for a low-risk step that makes a draft.
    """
    if step.get("risk") == "high":
        return True
    level = effective_autonomy(plan, step)
    if level == AgentPlan.AUTONOMY_STEP_APPROVAL:
        return True
    if level == AgentPlan.AUTONOMY_AUTO_DRAFTS:
        return not (step.get("creates_draft") and step.get("risk") == "low")
    return False


def _fresh_unused_step_up(plan, approver, request):
    row = StaffStepUp.objects.filter(user=approver, session_key=staff_mfa.session_key(request)).first()
    window = timedelta(minutes=staff_mfa.STEP_UP_MINUTES)
    if row is None or timezone.now() - row.verified_at > window:
        raise StepUpNeeded("This high-risk step needs a fresh second factor.")
    if AgentStepApproval.objects.filter(plan=plan, step_up_verified_at=row.verified_at).exists():
        raise StepUpNeeded("That second factor was already used on this plan. Verify again for this step.")
    return row.verified_at


def approve_step(plan, step_index, approver, request=None):
    """Approve one step. Returns the AgentStepApproval, or None when the flag is off."""
    if not lifecycle_enabled():
        return None
    expire_if_due(AgentPlan.objects.get(pk=plan.pk))
    with transaction.atomic():
        plan = AgentPlan.objects.select_for_update().get(pk=plan.pk)
        if plan.status not in (AgentPlan.STATUS_APPROVED, AgentPlan.STATUS_RUNNING):
            raise PlanRefused("Approve the plan first.")
        _check_open(plan, approver)
        if not isinstance(step_index, int) or not 0 <= step_index < len(plan.steps):
            raise PlanRefused("There is no such step.")
        step = plan.steps[step_index]
        if effective_autonomy(plan, step) == AgentPlan.AUTONOMY_SUGGEST_ONLY:
            raise PlanRefused("A suggest-only step cannot be approved.")
        if plan.approved_hash != plan.plan_hash:
            raise PlanRefused("The plan changed after it was approved.")
        _check_rights(plan, approver, [step])
        existing = plan.step_approvals.filter(step_index=step_index, voided_at__isnull=True).first()
        if existing:
            return existing
        high = step.get("risk") == "high"
        stepped = _fresh_unused_step_up(plan, approver, request) if high else None
        approval = AgentStepApproval.objects.create(
            plan=plan, step_index=step_index, approver=approver, plan_hash=plan.plan_hash,
            high_risk=high, step_up_verified_at=stepped,
        )
        _audit(approver, "agent_step_approve", plan, request, step=step_index, tool=step.get("tool"),
               risk=step.get("risk"), high_risk=high, plan_hash=plan.plan_hash)
    return approval


def step_ready(plan, step_index):
    """(True, "") when a step may run now, else (False, reason). Re-checks every rule at call time."""
    if not lifecycle_enabled():
        return False, "write path is off"
    plan = AgentPlan.objects.get(pk=plan.pk)
    if expire_if_due(plan):
        return False, "plan expired"
    if plan.status not in (AgentPlan.STATUS_APPROVED, AgentPlan.STATUS_RUNNING):
        return False, "plan is not approved"
    if not isinstance(step_index, int) or not 0 <= step_index < len(plan.steps):
        return False, "no such step"
    if plan.approved_hash != plan.plan_hash or not _hash_matches(plan):
        return False, "plan changed since approval"
    step = plan.steps[step_index]
    if effective_autonomy(plan, step) == AgentPlan.AUTONOMY_SUGGEST_ONLY:
        return False, "suggest only"
    if step_needs_approval(plan, step):
        ok = plan.step_approvals.filter(step_index=step_index, voided_at__isnull=True, plan_hash=plan.plan_hash).exists()
        if not ok:
            return False, "step not approved"
    return True, ""
