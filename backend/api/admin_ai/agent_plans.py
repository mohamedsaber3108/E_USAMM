"""P08 T5: write and read admin agent plans in the database, behind settings.AGENT_PLANS_DB.

Flag off (default): every function here writes nothing and returns None. The old cache
path in services.admin_ai_service stays the only store.
Kept out of views.py on purpose (another PR edits that file).
"""
import logging
import re

from django.conf import settings
from django.core.exceptions import ValidationError

from services.log_scrub import MASK, scrub

from .models import AgentPlan, AgentToolCall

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


def record_tool_call(plan, tool, args, result_summary="", ids=None, status=AgentToolCall.STATUS_OK):
    """Write one tool call with redacted args. Does nothing (returns None) when the flag is off."""
    if not enabled():
        return None
    return AgentToolCall.objects.create(
        plan=plan,
        tool=str(tool)[:80],
        args=redact(args or {}),
        result_summary=scrub(str(result_summary))[:500],
        ids=redact(ids or []),
        status=status,
    )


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
