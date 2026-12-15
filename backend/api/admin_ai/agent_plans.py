"""P08 T5: write and read admin agent plans in the database, behind settings.AGENT_PLANS_DB.

Flag off (default): every function here writes nothing and returns None. The old cache
path in services.admin_ai_service stays the only store.
Kept out of views.py on purpose (another PR edits that file).
"""
import hashlib
import json
import logging
import re
from datetime import timedelta
from decimal import Decimal, InvalidOperation

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from services.log_scrub import MASK, scrub

from .models import AgentPlan, AgentToolCall
from .operator_policy import COPILOT_READ_TOOLS, READ_ONLY_ACTIONS

logger = logging.getLogger(__name__)

# Any key whose name contains one of these is masked whatever its value.
_SECRET_KEY_NAME = re.compile(r"(?i)secret|token|password|passwd|api[_-]?key|access[_-]?key|private|credential|authorization|auth|cookie")
_MAX_STR = 500
_MAX_DEPTH = 6


def enabled():
    return bool(getattr(settings, "AGENT_PLANS_DB", False))


def redact(value, _depth=0):
    """Return a copy of value with secrets masked: by key name, and by value pattern (log_scrub)."""
    if _depth > _MAX_DEPTH:
        return MASK
    if isinstance(value, dict):
        return {
            str(k): (MASK if _SECRET_KEY_NAME.search(str(k)) else redact(v, _depth + 1))
            for k, v in value.items()
        }
    if isinstance(value, (list, tuple)):
        return [redact(v, _depth + 1) for v in value]
    if isinstance(value, str):
        return scrub(value)[:_MAX_STR]
    if value is None or isinstance(value, (bool, int, float)):
        return value
    return scrub(str(value))[:_MAX_STR]


def record_plan(user_id, action, params, plan_data, plan_id=None, page="chat"):
    """Write one proposed plan. Returns the AgentPlan, or None when the flag is off or the write fails."""
    if not enabled():
        return None
    try:
        data = plan_data if isinstance(plan_data, dict) else {}
        kwargs = {"id": plan_id} if plan_id else {}
        with transaction.atomic():  # savepoint, same as record_tool_call
            return AgentPlan.objects.create(
                admin_id=user_id,
                page=str(page)[:60],
                steps=[{"action": str(action)[:80], "params": redact(params), "plan": redact(data)}],
                assumptions=redact(data.get("assumptions") or []),
                risks=redact(data.get("risks") or []),
                rollback_note=scrub(str(data.get("rollback") or ""))[:1000],
                **kwargs,
            )
    except Exception:  # the cache path must keep working
        logger.warning("agent plan DB write failed", exc_info=True)
        return None


MAX_ARGS_BYTES = 8192
MAX_IDS = 200
# A write tool may only be logged while its plan is in one of these states.
_WRITE_OK_STATUSES = (AgentPlan.STATUS_APPROVED, AgentPlan.STATUS_RUNNING)


def _cap_args(args):
    """Redacted args, or a marker dict when the JSON is over MAX_ARGS_BYTES (truncate, never refuse)."""
    raw = json.dumps(args, default=str)
    size = len(raw.encode("utf-8"))
    if size <= MAX_ARGS_BYTES:
        return args
    return {"_truncated": True, "_original_bytes": size, "preview": raw[:1000]}


def _cap_ids(ids):
    """First MAX_IDS ids; a trailing marker string says how many were cut."""
    if not isinstance(ids, list) or len(ids) <= MAX_IDS:
        return ids
    return ids[:MAX_IDS] + [f"...truncated {len(ids) - MAX_IDS} more"]


def record_tool_call(plan, tool, args, result_summary="", ids=None, status=AgentToolCall.STATUS_OK, actor=None):
    """Write one tool call with redacted, size-capped args.

    Returns the AgentToolCall, or None when the flag is off, the call is refused, or the write fails.
    Never raises. Refused: no plan, no active staff actor, or a write-class tool (anything not in
    operator_policy.READ_ONLY_ACTIONS) while the plan is not approved or running.
    """
    if not enabled():
        return None
    try:
        tool = str(tool)[:80]
        if plan is None or not (getattr(actor, "pk", None) and actor.is_active and actor.is_staff):
            logger.warning("agent tool call refused: no plan or no active staff actor")
            return None
        if tool not in READ_ONLY_ACTIONS and tool not in COPILOT_READ_TOOLS and plan.status not in _WRITE_OK_STATUSES:
            logger.warning("agent tool call refused: write tool %s on a %s plan", tool, plan.status)
            return None
        with transaction.atomic():  # savepoint: a failed insert must not poison the caller's transaction
            return AgentToolCall.objects.create(
                plan=plan,
                actor=actor,
                tool=tool,
                args=_cap_args(redact(args or {})),
                result_summary=scrub(str(result_summary))[:500],
                ids=_cap_ids(redact(ids or [])),
                status=status,
            )
    except Exception:  # the caller must keep working
        logger.warning("agent tool call DB write failed", exc_info=True)
        return None


# ---------------------------------------------------------------------------
# I1b: plan lifecycle (A2-T1, A2-T2). Behind ADMIN_COPILOT_WRITE_ENABLED (default off).
# Flag off: every function here writes nothing and returns None. Nothing here runs a step:
# the executor (I2a) is a later item and must call agent_approval.step_ready first.
# shortcut: one flag for the whole write path; per-tier flags come with I6.
# ---------------------------------------------------------------------------
COPILOT_WRITE_FLAG = "ADMIN_COPILOT_WRITE_ENABLED"
PLAN_TTL = timedelta(hours=2)
RISK_LEVELS = ("low", "medium", "high")
MAX_STEPS = 50
_MAX_STEP_COST = Decimal("100000")


class PlanRefused(ValueError):
    """A plan or a plan change that the rules do not allow."""


def lifecycle_enabled():
    from services.pack_flags import flag_on

    return flag_on(COPILOT_WRITE_FLAG)


def _audit(user, action, plan, request=None, **changes):
    """One AdminAuditLog row, strict: if it cannot be written, the surrounding change is rolled back."""
    from api.core.audit import record

    record(user, action, "AgentPlan", object_id=str(plan.pk), object_repr=f"plan {plan.pk}",
           changes=changes, request=request, strict=True)


def clean_steps(raw):
    """Validate and redact steps. Each step needs tool, permission code, risk, est_cost and est_seconds."""
    if not isinstance(raw, (list, tuple)) or not raw:
        raise PlanRefused("A plan needs at least one step.")
    if len(raw) > MAX_STEPS:
        raise PlanRefused(f"A plan can have at most {MAX_STEPS} steps.")
    out = []
    for i, s in enumerate(raw):
        if not isinstance(s, dict):
            raise PlanRefused(f"Step {i} must be an object.")
        tool = str(s.get("tool") or "").strip()
        permission = str(s.get("permission") or "").strip()
        risk = s.get("risk")
        if not tool or len(tool) > 80:
            raise PlanRefused(f"Step {i} needs a tool name.")
        if not permission:
            raise PlanRefused(f"Step {i} needs a permission code.")
        if risk not in RISK_LEVELS:
            raise PlanRefused(f"Step {i} risk must be one of {', '.join(RISK_LEVELS)}.")
        try:
            cost = Decimal(str(s.get("est_cost", "")))
            seconds = int(s.get("est_seconds"))
        except (InvalidOperation, TypeError, ValueError):
            raise PlanRefused(f"Step {i} needs a numeric est_cost and est_seconds.")
        if not cost.is_finite() or cost < 0 or cost > _MAX_STEP_COST or seconds < 0:
            raise PlanRefused(f"Step {i} has an estimate out of range.")
        out.append({
            "tool": tool,
            "summary": scrub(str(s.get("summary") or ""))[:200],
            "params": redact(s.get("params") or {}),
            "risk": risk,
            "est_cost": str(cost.quantize(Decimal("0.0001"))),
            "est_seconds": seconds,
            "permission": permission[:80],
            "creates_draft": bool(s.get("creates_draft")),
        })
    return out


def clean_autonomy(autonomy, tool_autonomy):
    """The plan level and a per-tool map. A tool may only be at or below the plan level."""
    order = AgentPlan.AUTONOMY_ORDER
    if autonomy not in order:
        raise PlanRefused("Unknown autonomy level.")
    tools = {}
    for tool, level in (tool_autonomy or {}).items():
        if level not in order:
            raise PlanRefused(f"Unknown autonomy level for {tool}.")
        if order.index(level) > order.index(autonomy):
            raise PlanRefused(f"The level for {tool} is above the plan level.")
        tools[str(tool)[:80]] = level
    return tools


def compute_hash(steps, autonomy, tool_autonomy):
    raw = json.dumps({"steps": steps, "autonomy": autonomy, "tool_autonomy": tool_autonomy}, sort_keys=True, default=str)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def effective_autonomy(plan, step):
    """The level for one step: the tool's own level if set, else the plan level."""
    return (plan.tool_autonomy or {}).get(step.get("tool"), plan.autonomy)


def _total_cost(steps):
    total = sum((Decimal(s["est_cost"]) for s in steps), Decimal("0"))
    if total > Decimal("999999.9999"):
        raise PlanRefused("The plan cost estimate is too large.")
    return total


def plan_totals(plan):
    """Estimated cost, seconds and highest risk of the whole plan."""
    steps = plan.steps or []
    return {
        "est_cost": str(_total_cost(steps)),
        "est_seconds": sum(int(s.get("est_seconds", 0)) for s in steps),
        "highest_risk": max((s.get("risk", "low") for s in steps), key=RISK_LEVELS.index, default="low"),
    }


def _check_requester_rights(admin, steps):
    from api.access.roles import held_codes

    held = held_codes(admin)
    lacking = sorted({s["permission"] for s in steps if s["permission"] not in held})
    if lacking:
        raise PlanRefused("The requester does not hold: " + ", ".join(lacking[:10]))


def create_lifecycle_plan(admin, steps, autonomy=AgentPlan.AUTONOMY_SUGGEST_ONLY, tool_autonomy=None, page="chat",
                          assumptions=None, risks=None, rollback_note="", request=None, ttl=PLAN_TTL):
    """Store a proposed plan. Default autonomy is suggest_only (can never run). Returns None when the flag is off."""
    if not lifecycle_enabled():
        return None
    steps = clean_steps(steps)
    tools = clean_autonomy(autonomy, tool_autonomy)
    _check_requester_rights(admin, steps)
    with transaction.atomic():
        plan = AgentPlan.objects.create(
            admin=admin, page=str(page)[:60], steps=steps, autonomy=autonomy, tool_autonomy=tools,
            assumptions=redact(assumptions or []), risks=redact(risks or []),
            rollback_note=scrub(str(rollback_note))[:1000], cost_estimate=_total_cost(steps),
            expires_at=timezone.now() + ttl, plan_hash=compute_hash(steps, autonomy, tools),
        )
        _audit(admin, "agent_plan_create", plan, request, autonomy=autonomy, steps=len(steps))
    return plan


def expire_if_due(plan, now=None):
    """Move a proposed or approved plan past its expiry to expired. Returns True when it is expired."""
    if plan.status == AgentPlan.STATUS_EXPIRED:
        return True
    if plan.expires_at and (now or timezone.now()) >= plan.expires_at and plan.status in (
            AgentPlan.STATUS_PROPOSED, AgentPlan.STATUS_APPROVED):
        with transaction.atomic():
            plan.advance(AgentPlan.STATUS_EXPIRED)
            _audit(None, "agent_plan_expire", plan)
        return True
    return False


def revise_plan(plan, editor, steps=None, autonomy=None, tool_autonomy=None, request=None):
    """Change a proposed or approved plan. A change that alters the plan hash voids every approval.

    The plan goes back to proposed and needs a new plan approval and new step approvals.
    A running or final plan cannot be changed. Only the requester can change it.
    """
    if not lifecycle_enabled():
        return None
    if editor is None or editor.pk != plan.admin_id:
        raise PlanRefused("Only the requester can change a plan.")
    plan.refresh_from_db()  # never decide on a stale copy
    if expire_if_due(plan) or plan.status not in (AgentPlan.STATUS_PROPOSED, AgentPlan.STATUS_APPROVED):
        raise PlanRefused("This plan can no longer be changed.")
    new_steps = clean_steps(steps) if steps is not None else plan.steps
    new_autonomy = autonomy if autonomy is not None else plan.autonomy
    new_tools = clean_autonomy(new_autonomy, tool_autonomy if tool_autonomy is not None else plan.tool_autonomy)
    _check_requester_rights(editor, new_steps)
    new_hash = compute_hash(new_steps, new_autonomy, new_tools)
    if new_hash == plan.plan_hash:
        return plan
    with transaction.atomic():
        was_approved = plan.status == AgentPlan.STATUS_APPROVED
        voided = plan.step_approvals.filter(voided_at__isnull=True).update(voided_at=timezone.now())
        plan.steps, plan.autonomy, plan.tool_autonomy = new_steps, new_autonomy, new_tools
        plan.plan_hash, plan.cost_estimate = new_hash, _total_cost(new_steps)
        plan.status, plan.approved_by, plan.approved_at, plan.approved_hash = AgentPlan.STATUS_PROPOSED, None, None, ""
        plan.save()
        _audit(editor, "agent_plan_revise", plan, request, was_approved=was_approved, approvals_voided=voided)
    return plan


def get_plan_for(user, plan_id):
    """The plan if user owns it or is a superuser, else None. Same answer for missing and not yours."""
    if not getattr(user, "is_authenticated", False) or not getattr(user, "is_active", False):
        return None
    try:
        plan = AgentPlan.objects.filter(pk=plan_id).first()
    except (ValueError, TypeError, ValidationError):  # bad uuid text
        return None
    if plan is None:
        return None
    if plan.admin_id == user.pk or getattr(user, "is_superuser", False):
        return plan
    return None
