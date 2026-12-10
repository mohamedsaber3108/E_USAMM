"""
AI cost cap (T-05c): a daily cap on real model calls, for all users and per user.

Counts live in the database (AIUsageDay), so a cache flush cannot reset them. When the count
cannot be read, or a cap env value is not a number, no call is made (fail closed).

Env names: AI_DAILY_CALL_MAX (default 1500), AI_USER_DAILY_CALL_MAX (default 50). 0 blocks all.
These are a floor that is always enforced; saved limits (services.ai_limits) can only be stricter.
Failure paths: count unreadable or env value not a number -> fail closed (no call, returns None).
Saved limits unreadable -> see services.ai_limits (limits fail open with an admin alert; this floor stays).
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
        from services import ai_limits

        uid = _user_id.get()
        # Owner rule: the env caps are a floor that is ALWAYS enforced. No saved limit (any kind,
        # active or not, alert only, scheduled, feature scoped, raise or unlimited override) can
        # raise or remove it. A saved limit can only be stricter, and is checked in ai_limits.
        # This function never reads saved limits, so a cache or limits read error cannot lift it.
        keys = [(ALL_USERS, _cap("AI_DAILY_CALL_MAX", 1500))]
        if uid:
            keys.append((uid, _cap("AI_USER_DAILY_CALL_MAX", 50)))
        counts = _reserve(keys, want_counts=True)
        # Owner rule: alert at 80% of each env floor, once per day (state rows), in-app and by mail.
        ai_limits.floor_alert("AI_DAILY_CALL_MAX", keys[0][1], counts[0])
        if uid:
            ai_limits.floor_alert("AI_USER_DAILY_CALL_MAX", keys[1][1], counts[1], uid)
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


# ---- P18 T12: staff budgets (USD, tokens, calls) per scope and period ----------------------------
#
# Rows are AIBudget. scope is "global" or a task key (TaskType value). A null limit is no limit,
# and no row means unlimited, as before. Spend is counted from AIUsageLog (PR 218) since the start
# of the UTC day or month. USD = tokens x the per-1K price in services.ai_service model tables; a
# model with no listed price counts as 0 USD (its tokens and calls still count).
# Fail open: if the budget rows or counts cannot be read, the call goes ahead and the error is
# logged. The daily call cap above stays fail closed and is checked separately.

GLOBAL_SCOPE = "global"

# Shown instead of an answer when a budget is used up. English first, then Arabic.
BUDGET_REACHED_TEXT = (
    "The AI assistant has reached its usage limit for now. Please try again later. "
    "وصل المساعد الذكي إلى حد الاستخدام مؤقتا. يرجى المحاولة مرة أخرى لاحقا."
)


def _period_start(period, now=None):
    now = now or timezone.now()
    if period == "monthly":
        return now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    return now.replace(hour=0, minute=0, second=0, microsecond=0)


def _prices():
    from services import ai_service as svc

    out = {}
    for table in (svc.FRONTIER_MODELS, svc.STANDARD_MODELS, svc.CHEAP_MODELS, svc.EMBEDDING_MODELS):
        for cfg in table.values():
            out[cfg.model_id] = (cfg.cost_per_1k_input, cfg.cost_per_1k_output)
    return out


def spend(scope, period, now=None):
    """{'calls', 'tokens', 'usd'} from AIUsageLog for one scope since the period start."""
    from django.db.models import Count, Sum

    from api.core.models import AIUsageLog

    rows = AIUsageLog.objects.filter(created_at__gte=_period_start(period, now))
    if scope != GLOBAL_SCOPE:
        rows = rows.filter(feature=scope)
    calls = tokens = 0
    usd = 0.0
    prices = _prices()
    for r in rows.values("model_id").annotate(
        n=Count("id"), tin=Sum("input_tokens"), tout=Sum("output_tokens"), tot=Sum("total_tokens")
    ):
        calls += r["n"]
        tokens += r["tot"] or 0
        p_in, p_out = prices.get(r["model_id"], (0.0, 0.0))
        usd += (r["tin"] or 0) / 1000 * p_in + (r["tout"] or 0) / 1000 * p_out
    return {"calls": calls, "tokens": tokens, "usd": round(usd, 6)}


def _status(budget, used):
    """Per limit: pct used. State: ok, alert (at or past alert_pct) or breached (at or past 100)."""
    pcts = {}
    for key, limit in (("calls", budget.max_calls), ("tokens", budget.max_tokens), ("usd", budget.max_usd)):
        if limit is not None and float(limit) > 0:
            pcts[key] = round(used[key] / float(limit) * 100, 1)
        elif limit is not None:  # a limit of 0 blocks everything
            pcts[key] = 100.0
    top = max(pcts.values(), default=0.0)
    state = "breached" if top >= 100 else "alert" if top >= budget.alert_pct else "ok"
    return {"pct": pcts, "state": state}


def report(now=None):
    """One entry per enabled or disabled budget, with spend and state, for the staff page."""
    from api.admin_ai.models import AIBudget

    out = []
    for b in AIBudget.objects.all():
        used = spend(b.scope, b.period, now)
        out.append(
            {
                "id": b.pk,
                "scope": b.scope,
                "period": b.period,
                "max_calls": b.max_calls,
                "max_tokens": b.max_tokens,
                "max_usd": str(b.max_usd) if b.max_usd is not None else None,
                "alert_pct": b.alert_pct,
                "enabled": b.enabled,
                "used": used,
                **(_status(b, used) if b.enabled else {"pct": {}, "state": "off"}),
            }
        )
    return out


def breach(task=None, now=None):
    """Why this call must not be made (older budgets, then the AI cost control engine), else None.

    The engine part blocks on pause-all, a switched-off feature group and any hard_stop limit at 100%.
    A fallback_cheaper limit does not block here; invoke_model swaps the model.
    """
    hit = legacy_breach(task, now)
    if hit:
        return hit
    from services import ai_limits

    d = ai_limits.blocked_decision(task)
    return {"scope": d.level or d.action, "period": d.reason, "action": d.action} if d else None


def refusal_text(task=None):
    """The EN/AR text to return instead of an answer when the call must not be made, else None.

    A used-up limit gives BUDGET_REACHED_TEXT. Pause-all and a switched-off feature give
    ai_switches.SWITCHED_OFF_TEXT. Views already turn both into the friendly message.
    """
    hit = breach(task)
    if not hit:
        return None
    if isinstance(hit, dict) and hit.get("action") in ("off", "paused"):
        from services import ai_switches

        return ai_switches.SWITCHED_OFF_TEXT
    return BUDGET_REACHED_TEXT


def legacy_breach(task=None, now=None):
    """The first enabled AIBudget (P18 T12) that is used up for this call (global, or this task), else None."""
    try:
        from api.admin_ai.models import AIBudget

        scopes = [GLOBAL_SCOPE] + ([task] if task else [])
        for b in AIBudget.objects.filter(enabled=True, scope__in=scopes):
            if _status(b, spend(b.scope, b.period, now))["state"] == "breached":
                return {"scope": b.scope, "period": b.period}
    except Exception:
        logger.exception("ai_budget: cannot read the staff budgets, call goes ahead")
    return None


def floor_status():
    """The env floors and today's usage against each, for the limits API (read only).

    daily: calls today by everyone against AI_DAILY_CALL_MAX. user: the busiest single user today
    against AI_USER_DAILY_CALL_MAX. Agent counters (ids above AGENT_ADMIN_BASE) are not users.
    """
    from api.admin_ai.models import AIUsageDay

    day = timezone.now().date()
    row = AIUsageDay.objects.filter(day=day, user_id=ALL_USERS).first()
    top = (
        AIUsageDay.objects.filter(day=day, user_id__gt=ALL_USERS, user_id__lt=AGENT_ADMIN_BASE)
        .order_by("-calls").first()
    )
    g_cap, u_cap = _cap("AI_DAILY_CALL_MAX", 1500), _cap("AI_USER_DAILY_CALL_MAX", 50)
    g_used, u_used = (row.calls if row else 0), (top.calls if top else 0)

    def pct(used, cap):
        return 100.0 if cap <= 0 else round(used / cap * 100, 1)

    return {
        "day": day.isoformat(),
        "daily": {"env": "AI_DAILY_CALL_MAX", "cap": g_cap, "used_today": g_used, "pct": pct(g_used, g_cap)},
        "user": {"env": "AI_USER_DAILY_CALL_MAX", "cap": u_cap, "highest_used_today": u_used,
                 "highest_user_id": top.user_id if top else None, "pct": pct(u_used, u_cap)},
        "alert_pct": 80,
    }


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
