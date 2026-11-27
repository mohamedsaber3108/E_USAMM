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
