"""P22-A4-T2: enforce the per-cohort Masar settings in the coach paths.

Off (default): every function here lets the call through and touches nothing. It is on only when
PROGRAMS_ENABLED, PROGRAMS_COHORTS_ENABLED and the module flag masar.programs are all on. A kill switch
on masar.programs (FeatureFlag row) turns it off again.

Which settings apply is decided only from the server: the learner's own cohort memberships.
Nothing in the request chooses a cohort or a role, so a request cannot step around them.
A learner in several cohorts is allowed when any open or running cohort allows the call.
The daily cap counts in MasarDailyUsage, one row per user, cohort and Cairo day.
"""
import logging

from django.db import transaction
from django.db.models import F
from rest_framework import status
from rest_framework.exceptions import APIException

from datetime import datetime, timezone as dt_timezone
from zoneinfo import ZoneInfo

from .flags import cohorts_enabled
from .models import Cohort, CohortMember, MasarDailyUsage, MasarProgramSettings

logger = logging.getLogger(__name__)

FLAG = "masar.programs"
STAFF_FLAG = "masar.staff_assistant"
ROLES = ("guide", "tutor", "coach")
CAIRO = ZoneInfo("Africa/Cairo")


MESSAGES = {
    "masar_disabled": ("Masar is turned off for your program.", "مسار متوقف في برنامجك."),
    "masar_role_disabled": ("This Masar role is turned off for your program.", "هذا الدور في مسار متوقف في برنامجك."),
    "masar_daily_cap": ("You reached today's Masar message limit.", "وصلت إلى حد رسائل مسار لليوم."),
}


class MasarRefused(APIException):
    """Body: stable code (the frontend maps it), detail (English, kept for old clients), detail_en, detail_ar."""

    def __init__(self, code, status_code):
        en, ar = MESSAGES[code]
        super().__init__({"code": code, "detail": en, "detail_en": en, "detail_ar": ar})
        self.status_code = status_code


def _flag_on(key, user):
    from api.admin_ai.flags import is_enabled

    try:
        return is_enabled(key, user)
    except Exception:
        logger.exception("masar flag read failed; settings not enforced")
        return False


def enforcing(user):
    return bool(
        getattr(user, "is_authenticated", False)
        and cohorts_enabled()  # includes PROGRAMS_ENABLED
        and _flag_on(FLAG, user)
    )


def applicable(user):
    """The settings rows of the learner's open or running cohorts, ordered by cohort id. Empty when off."""
    if not enforcing(user):
        return []
    return list(
        MasarProgramSettings.objects.filter(
            cohort__status__in=Cohort.JOINABLE,
            cohort__members__user=user,
            cohort__members__role=CohortMember.ROLE_LEARNER,
        ).distinct().order_by("cohort_id")
    )


def _role_ok(row, role):
    return row.masar_enabled and getattr(row, f"{role}_enabled")


def enter(user, role, count=True):
    """Check the settings and count one message. Returns a ticket for refund(), or None when nothing applies.
    count=False only checks (used by hints, which the package does not count as messages).

    Raises MasarRefused: 403 masar_disabled / masar_role_disabled, 429 masar_daily_cap.
    """
    if role not in ROLES:
        raise ValueError(role)
    rows = applicable(user)
    if not rows:
        return None
    allowed = [r for r in rows if _role_ok(r, role)]
    if not allowed:
        if all(not r.masar_enabled for r in rows):
            raise MasarRefused("masar_disabled", status.HTTP_403_FORBIDDEN)
        raise MasarRefused("masar_role_disabled", status.HTTP_403_FORBIDDEN)
    if not count:
        return None
    day = datetime.now(dt_timezone.utc).astimezone(CAIRO).date().isoformat()  # same day as the package counter
    for row in allowed:
        if row.daily_message_cap is None:
            return None  # no cohort cap on this path
        with transaction.atomic():
            counter, _ = MasarDailyUsage.objects.get_or_create(user=user, cohort_id=row.cohort_id, day=day)
            took = MasarDailyUsage.objects.filter(pk=counter.pk, used__lt=row.daily_message_cap).update(
                used=F("used") + 1
            )
        if took:
            return (row.cohort_id, day)
    raise MasarRefused("masar_daily_cap", status.HTTP_429_TOO_MANY_REQUESTS)


def refund(user, ticket):
    """Give back the message counted by enter(), when no answer was given."""
    if not ticket:
        return
    cohort_id, day = ticket
    MasarDailyUsage.objects.filter(user=user, cohort_id=cohort_id, day=day, used__gt=0).update(used=F("used") - 1)


def max_hint_level(user, level):
    """The tutor hint level after the cohort limit. The most generous allowed cohort wins."""
    rows = [r for r in applicable(user) if _role_ok(r, "tutor")]
    if not rows:
        return level
    return min(level, max(r.tutor_max_hint_level for r in rows))


def nudges_allowed(user):
    """False only when every applicable cohort turns proactive nudges (or Masar) off."""
    rows = applicable(user)
    return not rows or any(r.masar_enabled and r.proactive_nudges for r in rows)


def staff_assistant_allowed(user, cohort):
    """For the staff assistant views (P22-A2-T4, not built yet): flag, feature key and cohort setting."""
    if not (enforcing(user) and _flag_on(STAFF_FLAG, user)):
        return False
    row = MasarProgramSettings.objects.filter(cohort=cohort).first()
    return bool(row and row.masar_enabled and row.staff_assistant_enabled)
