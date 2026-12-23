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


def record_tool_call(plan, tool, args, result_summary="", ids=None, status=AgentToolCall.STATUS_OK, actor=None,
                     step_index=None):
    """Write one tool call with redacted, size-capped args.

    Returns the AgentToolCall, or None when the flag is off, the call is refused, or the write fails.
    Never raises. Refused: no plan, no active staff actor, or a write-class tool (anything not in
    operator_policy.READ_ONLY_ACTIONS or COPILOT_READ_TOOLS) unless step_index names a step of this
    plan with the same tool and agent_approval.step_ready says it may run (that reads
    ADMIN_COPILOT_WRITE_ENABLED, plan status, expiry, hash, approvals and rights).
    """
    if not enabled():
        return None
    try:
        tool = str(tool)[:80]
        if plan is None or not (getattr(actor, "pk", None) and actor.is_active and actor.is_staff):
            logger.warning("agent tool call refused: no plan or no active staff actor")
            return None
        if tool not in READ_ONLY_ACTIONS and tool not in COPILOT_READ_TOOLS:
            from .agent_approval import step_ready  # local import: agent_approval imports this module

            ok, why = step_ready(plan, step_index)
            steps = (AgentPlan.objects.get(pk=plan.pk).steps or []) if ok else []
            if not ok or steps[step_index].get("tool") != tool:
                logger.warning("agent tool call refused: write tool %s (%s)", tool, why or "tool differs from step")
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


# Server-side step registry: tool name -> (permission code, risk, creates_draft). A client cannot set
# these: clean_steps takes them from here and ignores any client value. An unknown tool is refused.
# shortcut: a small fixed table for the tools the plan model knows today; the executor items (I2a+)
# replace it with the shared services.agent_tools registry once write tools exist there.
STEP_TOOLS = {
    **{name: ("ai_agent.use", "low", False) for name in sorted(COPILOT_READ_TOOLS)},
    "view_pricing": ("pricing.view", "low", False),
    "list_packages": ("pricing.view", "low", False),
    "draft_course_outline": ("ai_agent.plan", "low", True),
    "create_course": ("ai_agent.plan", "medium", True),
    "create_bundle": ("ai_agent.plan", "medium", True),
    "edit_package": ("pricing.package.edit", "high", False),
    "edit_package_price": ("pricing.package.edit", "high", False),
    # P26 execute v2 (agent_executors.EXECUTORS): real executors. Each always needs its own step approval.
    "publish_course": ("courses.course.publish", "medium", False),
    "unpublish_course": ("courses.course.unpublish", "medium", False),
    "send_notification": ("notifications.message.create", "medium", False),
    "add_course_to_bundle": ("courses.bundle.edit", "medium", False),
}

# key -> (English, Arabic). Every refusal and every "why is this step blocked" text lives here.
MSG = {
    "need_step": ("A plan needs at least one step.", "تحتاج الخطة إلى خطوة واحدة على الأقل."),
    "too_many_steps": ("A plan can have at most {n} steps.", "أقصى عدد للخطوات في الخطة هو {n}."),
    "step_not_object": ("Step {i} is not written correctly.", "الخطوة {i} غير مكتوبة بشكل صحيح."),
    "tool_unknown": ("Step {i}: the tool '{tool}' is not allowed.", "الخطوة {i}: الأداة '{tool}' غير مسموح بها."),
    "est_invalid": ("Step {i}: cost and time must be numbers, or left empty with a reason.",
                    "الخطوة {i}: التكلفة والوقت يجب أن يكونا أرقاما، أو يُتركا فارغين مع ذكر السبب."),
    "est_range": ("Step {i}: the cost or time is out of range.", "الخطوة {i}: التكلفة أو الوقت خارج الحد المسموح."),
    "est_reason": ("Step {i}: say why the cost or time is not known.", "الخطوة {i}: اذكر سبب عدم معرفة التكلفة أو الوقت."),
    "autonomy_unknown": ("Unknown autonomy level.", "مستوى الاستقلالية غير معروف."),
    "tool_autonomy_unknown": ("Unknown autonomy level for {tool}.", "مستوى الاستقلالية للأداة {tool} غير معروف."),
    "tool_autonomy_above": ("The level for {tool} is above the plan level.",
                            "مستوى الأداة {tool} أعلى من مستوى الخطة."),
    "cost_too_large": ("The plan cost estimate is too large.", "تقدير تكلفة الخطة كبير جدا."),
    "requester_lacks": ("You do not hold the rights this plan needs: {codes}", "لا تملك الصلاحيات التي تحتاجها الخطة: {codes}"),
    "only_requester": ("Only the person who made the plan can change it.", "فقط من أنشأ الخطة يمكنه تعديلها."),
    "cannot_change": ("This plan can no longer be changed.", "لا يمكن تعديل هذه الخطة بعد الآن."),
    "approver_not_staff": ("The approver must be an active staff member.", "يجب أن يكون المعتمد موظفا نشطا."),
    "own_plan": ("You cannot approve your own plan.", "لا يمكنك اعتماد خطتك بنفسك."),
    "expired": ("This plan has expired. Make a new one.", "انتهت صلاحية هذه الخطة. أنشئ خطة جديدة."),
    "changed_outside": ("The plan was changed outside the approval flow. It needs a new approval.",
                        "تم تغيير الخطة خارج مسار الاعتماد. تحتاج إلى اعتماد جديد."),
    "plan_status": ("A plan that is {status} cannot be approved.", "لا يمكن اعتماد خطة حالتها {status}."),
    "suggest_only_plan": ("A suggest-only plan cannot be approved. Raise its autonomy first.",
                          "لا يمكن اعتماد خطة للاقتراح فقط. ارفع مستوى استقلاليتها أولا."),
    "outside_rights": ("The requester and the approver do not both hold: {codes}",
                       "صاحب الخطة والمعتمد لا يملكان معا الصلاحيات: {codes}"),
    "approve_first": ("Approve the plan first.", "اعتمد الخطة أولا."),
    "no_such_step": ("There is no such step.", "لا توجد هذه الخطوة."),
    "suggest_only_step": ("A suggest-only step cannot be approved.", "لا يمكن اعتماد خطوة للاقتراح فقط."),
    "changed_after_approval": ("The plan changed after it was approved.", "تغيرت الخطة بعد اعتمادها."),
    "stepup_needed": ("This high-risk step needs a fresh second-factor check.",
                      "هذه الخطوة عالية الخطورة وتحتاج إلى تحقق ثنائي جديد."),
    "stepup_used": ("That second-factor check was already used for another step. Verify again.",
                    "تم استخدام التحقق الثنائي هذا لخطوة أخرى. تحقق مرة أخرى."),
    # Why a step is blocked (agent_approval.step_ready). Written for the owner, not for a developer.
    "b_off": ("Agent actions are switched off.", "إجراءات الوكيل متوقفة."),
    "b_expired": ("The plan has expired, so nothing will run.", "انتهت صلاحية الخطة، لذلك لن يتم تنفيذ شيء."),
    "b_not_approved": ("The plan is not approved yet.", "لم يتم اعتماد الخطة بعد."),
    "b_no_step": ("There is no such step in this plan.", "لا توجد هذه الخطوة في الخطة."),
    "b_changed": ("The plan was changed after approval. It needs a new approval.",
                  "تم تغيير الخطة بعد اعتمادها. تحتاج إلى اعتماد جديد."),
    "b_suggest_only": ("This step is for suggestion only. It will not run.",
                       "هذه الخطوة للاقتراح فقط ولن يتم تنفيذها."),
    "b_step_not_approved": ("This step still needs its own approval.", "هذه الخطوة تحتاج إلى اعتماد خاص بها."),
    "b_rights": ("The requester or the approver no longer has the right for this step.",
                 "صاحب الخطة أو المعتمد لم يعد يملك صلاحية هذه الخطوة."),
    "b_tool": ("This tool is not on the allowed list.", "هذه الأداة ليست ضمن القائمة المسموح بها."),
    # P26 execute v2
    "bad_params": ("The value '{field}' is missing or not valid.", "القيمة '{field}' مفقودة أو غير صالحة."),
    "no_target": ("The item in '{field}' does not exist.", "العنصر في '{field}' غير موجود."),
    "already_run": ("This step already ran. It cannot run twice.", "تم تنفيذ هذه الخطوة من قبل ولا يمكن تنفيذها مرتين."),
    "exec_blocked": ("The step could not run: {why}", "تعذر تنفيذ الخطوة: {why}"),
    "hash_mismatch": ("The plan changed since you looked at it. Read it again.",
                      "تغيرت الخطة منذ اطلعت عليها. اقرأها مرة أخرى."),
}


def message(key, lang="en", **fmt):
    en, ar = MSG[key]
    return (ar if lang == "ar" else en).format(**fmt)


class PlanRefused(ValueError):
    """A plan or a plan change that the rules do not allow. str() is English; .en and .ar are both set."""

    def __init__(self, key, **fmt):
        self.key = key
        self.en, self.ar = message(key, "en", **fmt), message(key, "ar", **fmt)
        super().__init__(self.en)


def lifecycle_enabled():
    from services.pack_flags import flag_on

    return flag_on(COPILOT_WRITE_FLAG)


def _audit(user, action, plan, request=None, **changes):
    """One AdminAuditLog row, strict: if it cannot be written, the surrounding change is rolled back."""
    from api.core.audit import record

    record(user, action, "AgentPlan", object_id=str(plan.pk), object_repr=f"plan {plan.pk}",
           changes=changes, request=request, strict=True)


def clean_steps(raw):
    """Validate and redact steps.

    The permission code, risk and creates_draft of a step come from STEP_TOOLS by tool name. Any client
    value for them is ignored, and an unknown tool is refused. est_cost and est_seconds may be empty
    (stored as null) only with an est_reason; a number is never invented.
    """
    if not isinstance(raw, (list, tuple)) or not raw:
        raise PlanRefused("need_step")
    if len(raw) > MAX_STEPS:
        raise PlanRefused("too_many_steps", n=MAX_STEPS)
    out = []
    for i, s in enumerate(raw):
        if not isinstance(s, dict):
            raise PlanRefused("step_not_object", i=i)
        tool = str(s.get("tool") or "").strip()
        spec = STEP_TOOLS.get(tool)
        if spec is None:
            raise PlanRefused("tool_unknown", i=i, tool=tool[:40])
        permission, risk, creates_draft = spec
        cost, seconds = s.get("est_cost"), s.get("est_seconds")
        try:
            cost = None if cost in (None, "") else Decimal(str(cost))
            seconds = None if seconds in (None, "") else int(seconds)
        except (InvalidOperation, TypeError, ValueError):
            raise PlanRefused("est_invalid", i=i)
        if (cost is not None and (not cost.is_finite() or cost < 0 or cost > _MAX_STEP_COST)) or (
                seconds is not None and seconds < 0):
            raise PlanRefused("est_range", i=i)
        reason = scrub(str(s.get("est_reason") or ""))[:200].strip()
        if (cost is None or seconds is None) and not reason:
            raise PlanRefused("est_reason", i=i)
        out.append({
            "tool": tool,
            "summary": scrub(str(s.get("summary") or ""))[:200],
            "params": redact(s.get("params") or {}),
            "risk": risk,
            "est_cost": None if cost is None else str(cost.quantize(Decimal("0.0001"))),
            "est_seconds": seconds,
            "est_reason": reason if (cost is None or seconds is None) else "",
            "permission": permission,
            "creates_draft": creates_draft,
        })
    return out


def clean_autonomy(autonomy, tool_autonomy):
    """The plan level and a per-tool map. A tool may only be at or below the plan level."""
    order = AgentPlan.AUTONOMY_ORDER
    if autonomy not in order:
        raise PlanRefused("autonomy_unknown")
    tools = {}
    for tool, level in (tool_autonomy or {}).items():
        if level not in order:
            raise PlanRefused("tool_autonomy_unknown", tool=str(tool)[:40])
        if order.index(level) > order.index(autonomy):
            raise PlanRefused("tool_autonomy_above", tool=str(tool)[:40])
        tools[str(tool)[:80]] = level
    return tools


def compute_hash(steps, autonomy, tool_autonomy):
    raw = json.dumps({"steps": steps, "autonomy": autonomy, "tool_autonomy": tool_autonomy}, sort_keys=True, default=str)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def effective_autonomy(plan, step):
    """The level for one step: the tool's own level if set, else the plan level."""
    return (plan.tool_autonomy or {}).get(step.get("tool"), plan.autonomy)


def _total_cost(steps):
    """Sum of step costs, or None when any step has no estimate (an unknown part makes the total unknown)."""
    if any(s.get("est_cost") is None for s in steps):
        return None
    total = sum((Decimal(s["est_cost"]) for s in steps), Decimal("0"))
    if total > Decimal("999999.9999"):
        raise PlanRefused("cost_too_large")
    return total


def plan_totals(plan):
    """Estimated cost, seconds and highest risk of the whole plan. cost and seconds are None if any step lacks one."""
    steps = plan.steps or []
    cost = _total_cost(steps)
    unknown = sum(1 for s in steps if s.get("est_cost") is None or s.get("est_seconds") is None)
    return {
        "est_cost": None if cost is None else str(cost),
        "est_seconds": None if any(s.get("est_seconds") is None for s in steps) else sum(int(s["est_seconds"]) for s in steps),
        "unknown_steps": unknown,
        "highest_risk": max((s.get("risk", "low") for s in steps), key=RISK_LEVELS.index, default="low"),
    }


def _check_requester_rights(admin, steps):
    from api.access.roles import held_codes

    held = held_codes(admin)
    lacking = sorted({s["permission"] for s in steps if s["permission"] not in held})
    if lacking:
        raise PlanRefused("requester_lacks", codes=", ".join(lacking[:10]))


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
    """Move a proposed, approved or running plan past its expiry to expired, under a row lock.

    Returns True when the plan is expired. A final plan (done, failed, cancelled) is left alone.
    """
    if plan.status == AgentPlan.STATUS_EXPIRED:
        return True
    if not past_expiry(plan, now):
        return False
    with transaction.atomic():
        locked = AgentPlan.objects.select_for_update().get(pk=plan.pk)
        if locked.status == AgentPlan.STATUS_EXPIRED:
            plan.status = locked.status
            return True
        if locked.status not in (AgentPlan.STATUS_PROPOSED, AgentPlan.STATUS_APPROVED, AgentPlan.STATUS_RUNNING):
            return False
        locked.advance(AgentPlan.STATUS_EXPIRED)
        _audit(None, "agent_plan_expire", locked)
        plan.status = locked.status
    return True


def past_expiry(plan, now=None):
    """True when the plan has an expiry time and it has come, whatever the status."""
    return bool(plan.expires_at and (now or timezone.now()) >= plan.expires_at)


def revise_plan(plan, editor, steps=None, autonomy=None, tool_autonomy=None, request=None):
    """Change a proposed or approved plan. A change that alters the plan hash voids every approval.

    The plan goes back to proposed and needs a new plan approval and new step approvals.
    A running or final plan cannot be changed. Only the requester can change it.
    """
    if not lifecycle_enabled():
        return None
    if editor is None or editor.pk != plan.admin_id:
        raise PlanRefused("only_requester")
    expire_if_due(AgentPlan.objects.get(pk=plan.pk))  # persist expiry first: a refusal below rolls back
    with transaction.atomic():
        plan = AgentPlan.objects.select_for_update().get(pk=plan.pk)  # lock; never decide on a stale copy
        if past_expiry(plan) or plan.status not in (AgentPlan.STATUS_PROPOSED, AgentPlan.STATUS_APPROVED):
            raise PlanRefused("cannot_change")
        new_steps = clean_steps(steps) if steps is not None else plan.steps
        new_autonomy = autonomy if autonomy is not None else plan.autonomy
        new_tools = clean_autonomy(new_autonomy, tool_autonomy if tool_autonomy is not None else plan.tool_autonomy)
        _check_requester_rights(editor, new_steps)
        new_hash = compute_hash(new_steps, new_autonomy, new_tools)
        if new_hash == plan.plan_hash:
            return plan
        was_approved = plan.status == AgentPlan.STATUS_APPROVED
        voided = plan.step_approvals.filter(voided_at__isnull=True).update(voided_at=timezone.now())
        if was_approved:
            plan.advance(AgentPlan.STATUS_PROPOSED)  # approved -> proposed is in TRANSITIONS
        plan.steps, plan.autonomy, plan.tool_autonomy = new_steps, new_autonomy, new_tools
        plan.plan_hash, plan.cost_estimate = new_hash, _total_cost(new_steps)
        plan.approved_by, plan.approved_at, plan.approved_hash = None, None, ""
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
