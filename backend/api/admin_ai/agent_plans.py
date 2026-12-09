"""P08 T5: write and read admin agent plans in the database, behind settings.AGENT_PLANS_DB.

Flag off (default): every function here writes nothing and returns None. The old cache
path in services.admin_ai_service stays the only store.
Kept out of views.py on purpose (another PR edits that file).
"""
import json
import logging
import re

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import transaction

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
