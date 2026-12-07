"""Weekly leagues (P03 slice 2).

A week runs Monday 00:00 UTC to the next Monday. Learners earn league XP from
the existing XPTransaction rows. Learners who set leaderboard_opt_out are never
ranked, never shown, and never move.

Tiers are 1..MAX_TIER. At rollover, within each tier the top 20% (rounded
down) move up and the bottom 20% move down. Rollover is idempotent: a week
that already has results is skipped.

shortcut: one pool per tier, not cohorts of 30, and totals are read into
memory. Split into cohorts and use SQL when a tier passes ~50k learners.
"""

from collections import defaultdict
from datetime import datetime, time, timedelta, timezone as dt_timezone

from django.db import transaction
from django.db.models import Sum

from .leaderboard_privacy import visible_to_others
from .models import LeagueResult, XPTransaction

MAX_TIER = 5
TIER_NAMES = ["bronze", "silver", "gold", "platinum", "diamond"]
MOVE_SHARE = 5  # top and bottom 1/5 move


def week_start_of(day):
    """Monday of the week holding this date or datetime (UTC)."""
    if isinstance(day, datetime):
        day = day.astimezone(dt_timezone.utc).date()
    return day - timedelta(days=day.weekday())


def week_bounds(week_start):
    start = datetime.combine(week_start, time.min, tzinfo=dt_timezone.utc)
    return start, start + timedelta(days=7)


def week_totals(week_start):
    """{user_id: xp} for visible learners with positive XP in the week."""
    start, end = week_bounds(week_start)
    rows = (
        XPTransaction.objects.filter(visible_to_others(), created_at__gte=start, created_at__lt=end)
        .values("user")
        .annotate(total=Sum("amount"))
    )
    return {r["user"]: r["total"] for r in rows if (r["total"] or 0) > 0}


def current_tiers(user_ids):
    """{user_id: tier}. The latest result's new_tier, else 1."""
    tiers = {uid: 1 for uid in user_ids}
    for r in LeagueResult.objects.filter(user_id__in=list(user_ids)).order_by("week_start").values(
        "user_id", "new_tier"
    ):
        tiers[r["user_id"]] = r["new_tier"]
    return tiers


def ranked(totals):
    """[(user_id, xp)] by XP desc, then user id asc."""
    return sorted(totals.items(), key=lambda kv: (-kv[1], kv[0]))


def roll_week(week_start):
    """Write results for a finished week. Returns the number of rows created."""
    if LeagueResult.objects.filter(week_start=week_start).exists():
        return 0
    totals = week_totals(week_start)
    tiers = current_tiers(totals.keys())
    pools = defaultdict(dict)
    for uid, xp in totals.items():
        pools[tiers[uid]][uid] = xp
    rows = []
    for tier, pool in pools.items():
        order = ranked(pool)
        n = len(order)
        k = n // MOVE_SHARE
        for pos, (uid, xp) in enumerate(order, start=1):
            outcome, new_tier = "stayed", tier
            if k and pos <= k and tier < MAX_TIER:
                outcome, new_tier = "promoted", tier + 1
            elif k and pos > n - k and tier > 1:
                outcome, new_tier = "demoted", tier - 1
            rows.append(
                LeagueResult(
                    user_id=uid, week_start=week_start, tier=tier, xp=xp,
                    rank=pos, cohort_size=n, outcome=outcome, new_tier=new_tier,
                )
            )
    with transaction.atomic():
        LeagueResult.objects.bulk_create(rows, ignore_conflicts=True)
    return len(rows)
