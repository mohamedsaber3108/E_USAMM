"""P08-S2-T11: search-query log. Counts cleaned search texts per day, never who searched.

Switch: settings.SEARCH_QUERY_LOG (env SEARCH_QUERY_LOG). Off (default): record() stores nothing.
A text that looks personal (an email, a link, a long number) is dropped, not stored.
Logging must never break a search: every error is swallowed and logged.
"""
import logging
import re
from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.db.models import F, Sum
from django.utils import timezone

from services.log_scrub import scrub

from .models import SearchQueryDay

logger = logging.getLogger(__name__)

MIN_LEN = 2
MAX_LEN = 80
RETENTION_DAYS = 90
_PERSONAL = re.compile(r"@|https?:|www\.|\d{5,}", re.IGNORECASE)


def enabled():
    return bool(getattr(settings, "SEARCH_QUERY_LOG", False))


def clean(text):
    """Return the text to store, or None when it must not be stored."""
    if not isinstance(text, str):
        return None
    value = re.sub(r"\s+", " ", scrub(text)).strip().lower()
    if len(value) < MIN_LEN or len(value) > MAX_LEN or _PERSONAL.search(value) or "[" in value:
        return None
    return value


def record(text):
    """Count one search. Returns True when a count was added."""
    if not enabled():
        return False
    value = clean(text)
    if value is None:
        return False
    try:
        with transaction.atomic():
            row, _ = SearchQueryDay.objects.get_or_create(day=timezone.now().date(), query=value)
            SearchQueryDay.objects.filter(pk=row.pk).update(count=F("count") + 1)
        return True
    except Exception:
        logger.warning("search query log write failed", exc_info=True)
        return False


def top(days=30, limit=50):
    """[{query, count}] for the last `days` days, most used first."""
    since = timezone.now().date() - timedelta(days=days - 1)
    rows = (
        SearchQueryDay.objects.filter(day__gte=since)
        .values("query")
        .annotate(total=Sum("count"))
        .order_by("-total", "query")[:limit]
    )
    return [{"query": r["query"], "count": r["total"]} for r in rows]


def prune(days=RETENTION_DAYS):
    """Remove rows older than `days` days. Returns how many."""
    cutoff = timezone.now().date() - timedelta(days=days)
    return SearchQueryDay.objects.filter(day__lt=cutoff).delete()[0]
