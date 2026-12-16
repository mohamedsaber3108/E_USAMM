"""I1c (A2-T3): approval of agent plans and of single steps.

Rules, all fail closed:
- Behind ADMIN_COPILOT_WRITE_ENABLED (default off). Flag off: nothing is written, functions return None.
- suggest_only plans cannot be approved and no step of one is ever ready.
- The requester never approves their own plan or steps.
- Rights are the intersection of what the requester and the approver hold now. A step whose
  permission code is outside that intersection cannot be approved, and step_ready checks it again
  at run time (both people must still be active staff and still hold the code).
- A step's permission, risk and creates_draft come from agent_plans.STEP_TOOLS, never from the client.
- A step that is high risk needs its own fresh second factor (step-up) at the moment of its approval.
  One step-up time is accepted once for that approver across all plans, and is stored on the approval
  of the step it was used for. It needs a real session key: an empty one never matches.
- Changing the plan (agent_plans.revise_plan) voids every approval. An expired plan approves and runs
  nothing, whatever its status (a running plan too).
- Every approval write also writes an audit row (core.audit.record, strict). A refused approval
  writes a refusal audit row too.
This module never runs a step. The executor (I2a) must check step_ready before each step.
"""
import logging
from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from api.users import staff_mfa
from api.users.models import StaffStepUp

from .agent_plans import (STEP_TOOLS, PlanRefused, _audit, compute_hash, effective_autonomy, expire_if_due,
                          lifecycle_enabled, message, past_expiry)
from .models import AgentPlan, AgentStepApproval

logger = logging.getLogger(__name__)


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
        raise PlanRefused("outside_rights", codes=", ".join(lacking[:10]))


def _hash_matches(plan):
    """The stored hash, the live steps and (when approved) the approved hash all agree."""
    live = compute_hash(plan.steps, plan.autonomy, plan.tool_autonomy)
    return live == plan.plan_hash and (not plan.approved_hash or plan.approved_hash == live)


def _check_open(plan, approver):
    if approver is None or not (approver.pk and approver.is_active and approver.is_staff):
        raise PlanRefused("approver_not_staff")
    if approver.pk == plan.admin_id:
        raise PlanRefused("own_plan")
    if expire_if_due(plan) or past_expiry(plan):
        raise PlanRefused("expired")
    if not _hash_matches(plan):
        raise PlanRefused("changed_outside")


def _audit_refusal(approver, action, plan, exc, request, **extra):
    """Write the refusal after the failed change rolled back. A failure here is logged, never hides the refusal."""
    try:
        with transaction.atomic():
            _audit(approver if getattr(approver, "pk", None) else None, action, plan, request,
                   refused=True, reason=exc.key, **extra)
    except Exception:
        logger.warning("agent approval refusal audit failed", exc_info=True)


def approve_plan(plan, approver, request=None):
    """Approve the whole plan (not its high-risk steps). Returns the plan, or None when the flag is off."""
    if not lifecycle_enabled():
        return None
    expire_if_due(AgentPlan.objects.get(pk=plan.pk))  # persist expiry before any refusal rolls back
    try:
        with transaction.atomic():
            plan = AgentPlan.objects.select_for_update().get(pk=plan.pk)
            if plan.status != AgentPlan.STATUS_PROPOSED:
                raise PlanRefused("plan_status", status=plan.status)
            if plan.autonomy == AgentPlan.AUTONOMY_SUGGEST_ONLY:
                raise PlanRefused("suggest_only_plan")
            _check_open(plan, approver)
            _check_rights(plan, approver, plan.steps)
            plan.approved_hash = plan.plan_hash
            plan.approved_at = timezone.now()
            plan.save(update_fields=["approved_hash", "approved_at", "updated_at"])
            plan.advance(AgentPlan.STATUS_APPROVED, approver=approver)  # sets approved_by
            _audit(approver, "agent_plan_approve", plan, request, plan_hash=plan.plan_hash, steps=len(plan.steps))
    except PlanRefused as exc:
        _audit_refusal(approver, "agent_plan_approve_refused", plan, exc, request)
        raise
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


def _fresh_unused_step_up(approver, request):
    """The verified_at of a fresh step-up of this session that no approval (any plan, any step) used yet.

    The StaffStepUp row is locked, so two approvals cannot spend the same step-up at once.
    """
    key = staff_mfa.session_key(request)
    if not key:  # no session, no step-up: an empty key must never match a stored empty key
        raise StepUpNeeded("stepup_needed")
    row = StaffStepUp.objects.select_for_update().filter(user=approver, session_key=key).first()
    window = timedelta(minutes=staff_mfa.STEP_UP_MINUTES)
    if row is None or timezone.now() - row.verified_at > window:
        raise StepUpNeeded("stepup_needed")
    if AgentStepApproval.objects.filter(approver=approver, step_up_verified_at=row.verified_at).exists():
        raise StepUpNeeded("stepup_used")
    return row.verified_at


def approve_step(plan, step_index, approver, request=None):
    """Approve one step. Returns the AgentStepApproval, or None when the flag is off."""
    if not lifecycle_enabled():
        return None
    expire_if_due(AgentPlan.objects.get(pk=plan.pk))
    try:
        with transaction.atomic():
            plan = AgentPlan.objects.select_for_update().get(pk=plan.pk)
            if past_expiry(plan):
                raise PlanRefused("expired")  # whatever the status
            if plan.status not in (AgentPlan.STATUS_APPROVED, AgentPlan.STATUS_RUNNING):
                raise PlanRefused("approve_first")
            _check_open(plan, approver)
            if not isinstance(step_index, int) or not 0 <= step_index < len(plan.steps):
                raise PlanRefused("no_such_step")
            step = plan.steps[step_index]
            if step.get("tool") not in STEP_TOOLS:
                raise PlanRefused("tool_unknown", i=step_index, tool=str(step.get("tool"))[:40])
            if effective_autonomy(plan, step) == AgentPlan.AUTONOMY_SUGGEST_ONLY:
                raise PlanRefused("suggest_only_step")
            if plan.approved_hash != plan.plan_hash:
                raise PlanRefused("changed_after_approval")
            _check_rights(plan, approver, [step])
            existing = plan.step_approvals.filter(step_index=step_index, voided_at__isnull=True).first()
            if existing:
                return existing
            high = step.get("risk") == "high"
            stepped = _fresh_unused_step_up(approver, request) if high else None
            approval = AgentStepApproval.objects.create(
                plan=plan, step_index=step_index, approver=approver, plan_hash=plan.plan_hash,
                high_risk=high, step_up_verified_at=stepped,
            )
            _audit(approver, "agent_step_approve", plan, request, step=step_index, tool=step.get("tool"),
                   risk=step.get("risk"), high_risk=high, plan_hash=plan.plan_hash)
    except PlanRefused as exc:
        _audit_refusal(approver, "agent_step_approve_refused", plan, exc, request,
                       step=step_index if isinstance(step_index, int) else None)
        raise
    return approval


def step_check(plan, step_index):
    """(True, "") when a step may run now, else (False, key). key is a MSG key starting with b_.

    Re-checks every rule at call time, from the database, never from the object passed in.
    """
    from api.access.roles import held_codes

    if not lifecycle_enabled():
        return False, "b_off"
    plan = AgentPlan.objects.get(pk=plan.pk)
    if expire_if_due(plan) or past_expiry(plan):
        return False, "b_expired"
    if plan.status not in (AgentPlan.STATUS_APPROVED, AgentPlan.STATUS_RUNNING):
        return False, "b_not_approved"
    if not isinstance(step_index, int) or not 0 <= step_index < len(plan.steps):
        return False, "b_no_step"
    if plan.approved_hash != plan.plan_hash or not _hash_matches(plan):
        return False, "b_changed"
    step = plan.steps[step_index]
    spec = STEP_TOOLS.get(step.get("tool"))
    if spec is None or spec != (step.get("permission"), step.get("risk"), bool(step.get("creates_draft"))):
        return False, "b_tool"
    if effective_autonomy(plan, step) == AgentPlan.AUTONOMY_SUGGEST_ONLY:
        return False, "b_suggest_only"
    people = [plan.admin, plan.approved_by]
    if step_needs_approval(plan, step):
        row = plan.step_approvals.filter(
            step_index=step_index, voided_at__isnull=True, plan_hash=plan.plan_hash).select_related("approver").first()
        high = step.get("risk") == "high"
        if row is None or (high and not (row.high_risk and row.step_up_verified_at)):
            return False, "b_step_not_approved"
        people.append(row.approver)
    held = None
    for person in people:  # requester and every approver must still be active staff and still hold the code
        codes = held_codes(person)
        held = codes if held is None else held & codes
    if step["permission"] not in held:
        return False, "b_rights"
    return True, ""


def step_ready(plan, step_index):
    """(True, "") when a step may run now, else (False, plain English reason). Arabic: blocked_reason(key, "ar")."""
    ok, key = step_check(plan, step_index)
    return (True, "") if ok else (False, message(key, "en"))


def blocked_reason(key, lang="en"):
    """The owner-readable reason for a step_check key, in English or Arabic."""
    return message(key, lang)
