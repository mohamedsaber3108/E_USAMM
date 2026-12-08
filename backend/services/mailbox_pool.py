"""P24-A3-T1: pick the mailbox for one send. Pure function, no database.

Candidate is a plain value built from a GmailAccount row (see to_candidate).
A mailbox is eligible when it is active, healthy, in the asked pool, matches
the scope, has daily and hourly quota left, and its schedule is open now.
Choice order: sticky thread mailbox if still eligible, else round robin.

Round robin is stateless: the caller passes `last_used_id` (the mailbox that
sent most recently). The pick is the next eligible id above it, wrapping.

scope (GmailAccount.scope JSON): {"categories": ["transactional", ...]}.
Empty scope or no "categories" key matches every category.
"""
from dataclasses import dataclass
from typing import Optional

from services.mailbox_schedule import evaluate, quota_day


@dataclass(frozen=True)
class Candidate:
    id: int
    pool: str = ""
    categories: tuple = ()  # empty = all
    active: bool = True
    healthy: bool = True
    daily_left: int = 0
    hourly_left: Optional[int] = None  # None = no hourly limit
    schedule: Optional[dict] = None
    paused_until: object = None


def why_not(c, *, category, now, pool="", global_pause=False):
    """Reason this candidate is not eligible, or "" when it is."""
    if not c.active:
        return "inactive"
    if not c.healthy:
        return "unhealthy"
    if pool and c.pool != pool:
        return "other_pool"
    if c.categories and category not in c.categories:
        return "scope"
    if c.daily_left <= 0:
        return "daily_quota"
    if c.hourly_left is not None and c.hourly_left <= 0:
        return "hourly_quota"
    is_open, reason = evaluate(c.schedule, now, c.paused_until, global_pause)
    return "" if is_open else reason


def select(candidates, *, category, now, pool="", global_pause=False,
           sticky_id=None, last_used_id=None):
    """Return the chosen mailbox id, or None when nobody can send."""
    ok = sorted(
        (c for c in candidates
         if not why_not(c, category=category, now=now, pool=pool, global_pause=global_pause)),
        key=lambda c: c.id,
    )
    if not ok:
        return None
    if sticky_id is not None and any(c.id == sticky_id for c in ok):
        return sticky_id
    if last_used_id is not None:
        for c in ok:
            if c.id > last_used_id:
                return c.id
    return ok[0].id


def to_candidate(box, now):
    """Build a Candidate from a GmailAccount row. Reads the row only; saves nothing."""
    health = box.health or {}
    sent_today = box.sent_today if box.last_sent_date == quota_day(box.schedule, now) else 0
    # shortcut: no per-hour sent counter exists yet, so the hourly limit is not enforced
    # here (select() does honour Candidate.hourly_left). Add the counter with the outbox PR.
    hourly_left = None
    return Candidate(
        id=box.pk,
        pool=box.pool or "",
        categories=tuple((box.scope or {}).get("categories", ())),
        active=box.is_active,
        healthy=health.get("ok", True) is not False,
        daily_left=box.daily_send_limit - sent_today,
        hourly_left=hourly_left,
        schedule=box.schedule or None,
        paused_until=box.paused_until,
    )
