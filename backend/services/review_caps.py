"""Daily caps and the learner's day for the review queue (J02 / P27-02).

A "day" is the learner's own calendar day (User.timezone, UTC when it is unknown). Caps: at most
REVIEW_NEW_PER_DAY new cards (default 10) and REVIEW_REVIEWS_PER_DAY repeat reviews (default 30). Usage is
counted from ReviewLog rows, so it survives restarts and needs no counter table.
"""

from datetime import datetime, time, timedelta, timezone as dt_timezone
from zoneinfo import ZoneInfo

from django.conf import settings

DEFAULT_NEW, DEFAULT_REVIEWS = 10, 30


def _cap(name, default):
    value = getattr(settings, name, default)
    return value if isinstance(value, int) and not isinstance(value, bool) and value > 0 else default


def new_cap():
    return _cap("REVIEW_NEW_PER_DAY", DEFAULT_NEW)


def review_cap():
    return _cap("REVIEW_REVIEWS_PER_DAY", DEFAULT_REVIEWS)


def _zone(user):
    try:
        return ZoneInfo(getattr(user, "timezone", "") or "UTC")
    except Exception:  # noqa: BLE001 - unknown zone name: use UTC
        return ZoneInfo("UTC")


def day_bounds(user, now):
    """(start, end) of the learner's day containing `now`, as aware UTC datetimes."""
    zone = _zone(user)
    local = now.astimezone(zone)
    start = datetime.combine(local.date(), time.min, tzinfo=zone)
    end = datetime.combine(local.date() + timedelta(days=1), time.min, tzinfo=zone)
    return start.astimezone(dt_timezone.utc), end.astimezone(dt_timezone.utc)


def day_start_after(user, now, days):
    """Start of the learner's day `days` days after the day of `now` (UTC)."""
    zone = _zone(user)
    local = now.astimezone(zone)
    return datetime.combine(local.date() + timedelta(days=days), time.min, tzinfo=zone).astimezone(dt_timezone.utc)


def used_today(user, now):
    """(new_used, reviews_used) from ReviewLog rows inside the learner's day."""
    from django.db.models import Count, Q

    from api.learning.models import ReviewLog

    start, end = day_bounds(user, now)
    row = ReviewLog.objects.filter(user=user, reviewed_at__gte=start, reviewed_at__lt=end).aggregate(
        new=Count("id", filter=Q(was_new=True)), reviews=Count("id", filter=Q(was_new=False)),
    )
    return row["new"], row["reviews"]


def remaining(user, now):
    """Dict with caps, remaining counts and the start of the next day (for the client)."""
    new_used, reviews_used = used_today(user, now)
    return {
        "new_cap": new_cap(), "review_cap": review_cap(),
        "new_remaining": max(new_cap() - new_used, 0), "reviews_remaining": max(review_cap() - reviews_used, 0),
        "next_available_at": day_bounds(user, now)[1],
    }
