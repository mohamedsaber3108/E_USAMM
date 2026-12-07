"""
AI cost cap (T-05c): a daily cap on real model calls, for all users and per user.

Counts live in the database (AIUsageDay), so a cache flush cannot reset them. When the count
cannot be read, or a cap env value is not a number, no call is made (fail closed).

Env names: AI_DAILY_CALL_MAX (default 1500), AI_USER_DAILY_CALL_MAX (default 50). 0 blocks all.
Counts calls, not tokens or money; add token counts when the Converse usage field is read.
"""

import contextlib
import contextvars
import logging
import os

from django.db import transaction
from django.db.models import F
from django.utils import timezone

logger = logging.getLogger(__name__)

ALL_USERS = 0
_user_id = contextvars.ContextVar("ai_budget_user_id", default=None)


@contextlib.contextmanager
def for_user(user_id):
    """Count AI calls made inside this block against this user's daily cap too."""
    token = _user_id.set(user_id)
    try:
        yield
    finally:
        _user_id.reset(token)


def _cap(name, default):
    return int(os.environ.get(name, default))


class _Capped(Exception):
    pass


def _reserve(keys, want_counts=False):
    """Add one to each (AIUsageDay user_id, cap) for today, all or nothing.

    Returns the new counts in key order (zeros when want_counts is False). Raises _Capped(user_id)
    for the first key at its cap; the whole step rolls back. Other errors propagate.
    """
    from api.admin_ai.models import AIUsageDay

    day = timezone.now().date()
    counts = []
    with transaction.atomic():  # a capped key rolls the earlier counts back
        for user_id, cap in keys:
            AIUsageDay.objects.get_or_create(day=day, user_id=user_id)
            if not AIUsageDay.objects.filter(day=day, user_id=user_id, calls__lt=cap).update(calls=F("calls") + 1):
                raise _Capped(user_id)
            counts.append(
                AIUsageDay.objects.values_list("calls", flat=True).get(day=day, user_id=user_id) if want_counts else 0
            )
    return counts


def reserve_call():
    """Count one real call. True = allowed, False = cap reached, None = count unknown (do not call)."""
    try:
        keys = [(ALL_USERS, _cap("AI_DAILY_CALL_MAX", 1500))]
        uid = _user_id.get()
        if uid:
            keys.append((uid, _cap("AI_USER_DAILY_CALL_MAX", 50)))
        _reserve(keys)
        return True
    except _Capped:
        return False
    except Exception:
        logger.exception("ai_budget: cannot read the daily count, no call made")
        return None


# ---- P08 T6: admin agent caps (per admin and per tool, per UTC day) --------------------------
#
# Same table as the model-call cap (AIUsageDay), so a cache flush cannot reset them. No migration:
# the counter id is kept in two ranges far above any user id.
# shortcut: ids are namespaced (admin = 2**40 + user id, tool = 2**41 + crc32 of the tool name)
# instead of a new column; move to a scope column if more counter kinds appear.
# Caps (env, default taken, owner may change): AI_AGENT_ADMIN_DAILY_MAX 100, AI_AGENT_TOOL_DAILY_MAX 300.
# The warning level is AIBudget.alert_pct of the row with scope "agent" (daily), else 80.

AGENT_ADMIN_BASE = 2**40
AGENT_TOOL_BASE = 2**41
AGENT_SCOPE = "agent"
AGENT_CAP_TEXT = (
    "The AI agent has reached its daily limit. Please try again tomorrow. "
    "وصل الوكيل الذكي إلى حده اليومي. يرجى المحاولة مرة أخرى غدا."
)


def _tool_id(tool):
    import zlib

    return AGENT_TOOL_BASE + zlib.crc32(str(tool).encode("utf-8"))


def agent_caps():
    return {
        "admin": _cap("AI_AGENT_ADMIN_DAILY_MAX", 100),
        "tool": _cap("AI_AGENT_TOOL_DAILY_MAX", 300),
    }


def agent_alert_pct():
    try:
        from api.admin_ai.models import AIBudget

        row = AIBudget.objects.filter(scope=AGENT_SCOPE, period="daily", enabled=True).first()
        return row.alert_pct if row else 80
    except Exception:
        return 80


def reserve_agent_call(admin_id, tool):
    """Count one agent tool run for this admin and this tool.

    Returns a dict: {"ok": True, "warn": None or {...}} when allowed, {"ok": False, "capped": "admin"|"tool",
    "cap": n, "used": n} at a hard stop, or {"ok": None} when the count cannot be read (do not run).
    "warn" is set once, on the call that reaches the alert level.
    """
    caps = agent_caps()
    keys = [(AGENT_ADMIN_BASE + int(admin_id), caps["admin"]), (_tool_id(tool), caps["tool"])]
    try:
        counts = _reserve(keys, want_counts=True)
    except _Capped as hit:
        kind = "admin" if hit.args[0] == keys[0][0] else "tool"
        return {"ok": False, "capped": kind, "cap": caps[kind], "used": caps[kind]}
    except Exception:
        logger.exception("ai_budget: cannot read the agent count, no tool run")
        return {"ok": None}
    pct = agent_alert_pct()
    for kind, count in zip(("admin", "tool"), counts):
        cap = caps[kind]
        if cap > 0 and count * 100 >= cap * pct and (count - 1) * 100 < cap * pct:
            return {"ok": True, "warn": {"scope": kind, "cap": cap, "used": count, "alert_pct": pct}}
    return {"ok": True, "warn": None}


def agent_usage_today():
    """For staff: caps, the alert level, today's count per admin and per tool (as the id range allows)."""
    from api.admin_ai.models import AIUsageDay

    day = timezone.now().date()
    caps, pct = agent_caps(), agent_alert_pct()

    def state(used, cap):
        return "breached" if used >= cap else "alert" if cap > 0 and used * 100 >= cap * pct else "ok"

    admins = [
        {"admin_id": r.user_id - AGENT_ADMIN_BASE, "used": r.calls, "state": state(r.calls, caps["admin"])}
        for r in AIUsageDay.objects.filter(day=day, user_id__gte=AGENT_ADMIN_BASE, user_id__lt=AGENT_TOOL_BASE)
        .order_by("-calls")[:20]
    ]
    from api.admin_ai.operator_policy import READ_ONLY_ACTIONS

    names = {_tool_id(n): n for n in READ_ONLY_ACTIONS}
    tools = [
        {"tool": names.get(r.user_id, f"id:{r.user_id - AGENT_TOOL_BASE}"), "used": r.calls,
         "state": state(r.calls, caps["tool"])}
        for r in AIUsageDay.objects.filter(day=day, user_id__gte=AGENT_TOOL_BASE).order_by("-calls")[:20]
    ]
    return {"day": day.isoformat(), "caps": caps, "alert_pct": pct, "admins": admins, "tools": tools}


def usage_today():
    """For staff: today's count, the caps, and the 5 busiest users."""
    from api.admin_ai.models import AIUsageDay

    day = timezone.now().date()
    row = AIUsageDay.objects.filter(day=day, user_id=ALL_USERS).first()
    top = AIUsageDay.objects.filter(day=day).exclude(user_id=ALL_USERS).order_by("-calls")[:5]
    return {
        "day": day.isoformat(),
        "calls": row.calls if row else 0,
        "daily_cap": _cap("AI_DAILY_CALL_MAX", 1500),
        "user_cap": _cap("AI_USER_DAILY_CALL_MAX", 50),
        "top_users": [{"user_id": r.user_id, "calls": r.calls} for r in top],
    }
