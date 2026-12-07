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


def reserve_call():
    """Count one real call. True = allowed, False = cap reached, None = count unknown (do not call)."""
    try:
        from api.admin_ai.models import AIUsageDay

        day = timezone.now().date()
        keys = [(ALL_USERS, _cap("AI_DAILY_CALL_MAX", 1500))]
        uid = _user_id.get()
        if uid:
            keys.append((uid, _cap("AI_USER_DAILY_CALL_MAX", 50)))
        with transaction.atomic():  # a capped user rolls the all-users count back
            for user_id, cap in keys:
                AIUsageDay.objects.get_or_create(day=day, user_id=user_id)
                if not AIUsageDay.objects.filter(day=day, user_id=user_id, calls__lt=cap).update(
                    calls=F("calls") + 1
                ):
                    raise _Capped()
        return True
    except _Capped:
        return False
    except Exception:
        logger.exception("ai_budget: cannot read the daily count, no call made")
        return None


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
    """The first enabled budget that is used up for this call (global, or this task), else None."""
    try:
        from api.admin_ai.models import AIBudget

        scopes = [GLOBAL_SCOPE] + ([task] if task else [])
        for b in AIBudget.objects.filter(enabled=True, scope__in=scopes):
            if _status(b, spend(b.scope, b.period, now))["state"] == "breached":
                return {"scope": b.scope, "period": b.period}
    except Exception:
        logger.exception("ai_budget: cannot read the staff budgets, call goes ahead")
    return None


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
