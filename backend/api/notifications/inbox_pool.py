"""Mailbox pools for the inbox: hand a fetched message to one member mailbox of a pool.

Only called while MAILBOX_POOLS_ENABLED is on (see inbox_fetch.store). Off: nothing here runs.
The first active pool (lowest id) that holds the landing mailbox is used. Members that are
inactive or paused are skipped. No eligible member leaves the message unassigned.
Rules: round_robin (a cursor on the pool, advanced under a row lock) and least_open
(fewest messages not yet handled, rejected or sent; ties go to the lowest mailbox id).
"""
from django.db import transaction
from django.db.models import Count, Q
from django.utils import timezone

from .models_inbox import InboxMessage, MailboxPool


def pools_enabled():
    from django.conf import settings

    return getattr(settings, "MAILBOX_POOLS_ENABLED", False) is True


def _eligible(pool):
    now = timezone.now()
    return [m for m in pool.members.filter(is_active=True).order_by("id")
            if not (m.paused_until and m.paused_until > now)]


def _pick(pool, members):
    if pool.routing == "least_open":
        rows = (InboxMessage.objects.filter(handler_mailbox__in=members)
                .exclude(status="handled").exclude(review_state__in=("sent", "rejected"))
                .order_by().values("handler_mailbox").annotate(n=Count("id")))
        counts = {r["handler_mailbox"]: r["n"] for r in rows}
        return min(members, key=lambda m: (counts.get(m.pk, 0), m.pk))
    chosen = members[pool.rr_cursor % len(members)]
    pool.rr_cursor = (pool.rr_cursor + 1) % 1_000_000
    pool.save(update_fields=["rr_cursor", "updated_at"])
    return chosen


def assign(message):
    """Set message.pool and message.handler_mailbox. Returns the chosen mailbox or None."""
    with transaction.atomic():
        pool_ids = list(MailboxPool.objects.filter(is_active=True, members=message.mailbox_id)
                        .order_by("id").values_list("id", flat=True)[:1])
        if not pool_ids:
            return None
        pool = MailboxPool.objects.select_for_update().get(pk=pool_ids[0])
        members = _eligible(pool)
        if not members:
            return None
        chosen = _pick(pool, members)
        message.pool = pool
        message.handler_mailbox = chosen
        message.save(update_fields=["pool", "handler_mailbox"])
        return chosen


def open_counts(pool):
    """{mailbox_id: open messages} for the admin list."""
    q = ~Q(status="handled") & ~Q(review_state__in=("sent", "rejected"))
    rows = InboxMessage.objects.filter(q, pool=pool).order_by().values("handler_mailbox").annotate(n=Count("id"))
    return {r["handler_mailbox"]: r["n"] for r in rows}
