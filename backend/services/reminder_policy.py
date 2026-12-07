"""Reminder policy (ADR-P03-007, P03-S2-T12).

One place that decides whether a reminder may go to a learner. Every reminder
job calls can_send() first. Nothing in this PR calls it yet (the review
reminder job is P03-S2-T13).

Kill switch: the `reminder_policy` flag. While it is off, can_send() refuses
every reminder (fail closed): reason "disabled".

Rules, checked in this order:
  1. the learner turned reminders off (e-mail channel: email_reminders)
  2. quiet hours (NotificationPreference.quiet_hours_start/end, server time zone)
  3. nothing is due (only when the caller passes due_count)
  4. the learner was active in the last 12 hours
  5. pause: the last 3 reminders were all unopened and the newest is under 14 days old
  6. cap: at most 1 e-mail a day and 3 a week, counted from EmailLog across
     all reminder types (notification, digest, reengagement)

The numbers below are owner inputs. Change them here only.

shortcut: quiet hours use the server time zone, not a per-learner zone. Upgrade
when the profile stores a time zone.
"""

from collections import namedtuple
from datetime import timedelta

from django.utils import timezone

MAX_PER_DAY = 1
MAX_PER_WEEK = 3
ACTIVE_WINDOW = timedelta(hours=12)
UNOPENED_LIMIT = 3
PAUSE = timedelta(days=14)
# Transactional and promotional mail are not reminders and are not counted.
COUNTED_TYPES = ("notification", "digest", "reengagement")
SENT_STATUSES = ("sent", "delivered", "opened", "clicked")

Decision = namedtuple("Decision", "allowed reason")


def _enabled():
    from api.admin_ai.flags import is_enabled

    return is_enabled("reminder_policy")


def in_quiet_hours(prefs, now):
    """True if `now` (aware) falls inside the stored quiet hours. A window may cross midnight."""
    start = getattr(prefs, "quiet_hours_start", None)
    end = getattr(prefs, "quiet_hours_end", None)
    if start is None or end is None or start == end:
        return False
    t = timezone.localtime(now).time()
    if start < end:
        return start <= t < end
    return t >= start or t < end


def _sent_logs(user):
    from api.notifications.models import EmailLog

    return EmailLog.objects.filter(
        user=user, email_type__in=COUNTED_TYPES, status__in=SENT_STATUSES
    )


def _when(log):
    return log.sent_at or log.created_at


def _last_activity(user):
    from api.analytics.models import UserActivity

    row = UserActivity.objects.filter(user=user).order_by("-created_at").first()
    return row.created_at if row else None


def can_send(user, channel="email", due_count=None, now=None):
    """Return Decision(allowed, reason). Never raises for a missing preference row."""
    now = now or timezone.now()
    if not _enabled():
        return Decision(False, "disabled")

    from api.notifications.models import NotificationPreference

    prefs = NotificationPreference.objects.filter(user=user).first()
    if channel == "email" and prefs is not None and not prefs.email_reminders:
        return Decision(False, "learner_opted_out")
    if prefs is not None and in_quiet_hours(prefs, now):
        return Decision(False, "quiet_hours")
    if due_count is not None and due_count <= 0:
        return Decision(False, "nothing_due")
    last = _last_activity(user)
    if last is not None and now - last < ACTIVE_WINDOW:
        return Decision(False, "recently_active")

    if channel != "email":
        return Decision(True, "ok")  # caps below count e-mail only

    logs = _sent_logs(user)
    recent = sorted(logs.filter(created_at__gte=now - timedelta(days=60)), key=_when, reverse=True)
    if len(recent) >= UNOPENED_LIMIT:
        newest = recent[:UNOPENED_LIMIT]
        if all(log.opened_at is None and log.clicked_at is None for log in newest):
            if now - _when(newest[0]) < PAUSE:
                return Decision(False, "paused_unopened")
    day_ago, week_ago = now - timedelta(days=1), now - timedelta(days=7)
    if sum(1 for log in recent if _when(log) >= day_ago) >= MAX_PER_DAY:
        return Decision(False, "daily_cap")
    if sum(1 for log in recent if _when(log) >= week_ago) >= MAX_PER_WEEK:
        return Decision(False, "weekly_cap")
    return Decision(True, "ok")
