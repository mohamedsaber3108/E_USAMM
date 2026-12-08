"""Learner presence (P20-A1): a short-lived cache key plus one daily row.

record_heartbeat() is called by the heartbeat endpoint. The cache key lives
PRESENCE_TTL seconds and only decides whether the database write can be
skipped. When the cache is down the write always happens, so presence still
works, just with more writes. Every function takes `now` so tests can use a
fake clock.
"""

import logging
from datetime import timedelta

from django.conf import settings
from django.core.cache import cache
from django.db import IntegrityError, transaction
from django.utils import timezone

logger = logging.getLogger(__name__)

PRESENCE_TTL = 120  # seconds a learner counts as online after the last beat
MIN_GAP = 30  # beats closer than this change nothing
_KEY = "presence:u:{}"


def is_enabled() -> bool:
    return bool(getattr(settings, "OPS_LIVE_TRACKING_ENABLED", False))


def _cache_get(key):
    try:
        return cache.get(key)
    except Exception:  # cache down: carry on without it
        logger.warning("presence cache read failed")
        return None


def _cache_set(key, value):
    try:
        cache.set(key, value, PRESENCE_TTL)
    except Exception:
        logger.warning("presence cache write failed")


def last_beat(user_id, now=None):
    """Cached time of the last beat, or None when expired, unknown or cache down."""
    now = now or timezone.now()
    ts = _cache_get(_KEY.format(user_id))
    if ts is None or (now - ts).total_seconds() > PRESENCE_TTL:
        return None
    return ts


def record_heartbeat(user, now=None):
    """Note that `user` is online now. Returns the daily row, or None when skipped."""
    from api.analytics.models import LearnerDailyPresence

    now = now or timezone.now()
    cached = last_beat(user.pk, now)
    if cached is not None and (now - cached).total_seconds() < MIN_GAP:
        return None
    today = timezone.localtime(now).date()
    with transaction.atomic():
        row = (
            LearnerDailyPresence.objects.select_for_update()
            .filter(user=user, date=today)
            .first()
        )
        if row is None:
            try:
                with transaction.atomic():
                    row = LearnerDailyPresence.objects.create(
                        user=user, date=today, minutes=0, first_seen=now, last_seen=now, sessions=1
                    )
            except IntegrityError:  # a parallel beat made the row first
                row = LearnerDailyPresence.objects.select_for_update().get(user=user, date=today)
        else:
            gap = (now - row.last_seen).total_seconds()
            if gap < MIN_GAP:
                _cache_set(_KEY.format(user.pk), now)
                return None
            if gap <= PRESENCE_TTL:
                row.minutes += round(gap / 60)
            else:
                row.sessions += 1
            row.last_seen = now
            row.save(update_fields=["minutes", "sessions", "last_seen"])
    _cache_set(_KEY.format(user.pk), now)
    return row


def online_now(now=None):
    """Queryset of today's rows whose last beat is within the TTL."""
    from api.analytics.models import LearnerDailyPresence

    now = now or timezone.now()
    return LearnerDailyPresence.objects.filter(
        last_seen__gte=now - timedelta(seconds=PRESENCE_TTL), last_seen__lte=now
    ).select_related("user")
