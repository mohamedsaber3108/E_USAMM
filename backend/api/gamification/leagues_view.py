"""GET /gamification/leagues/me/ : the caller's tier and this week's standings."""

from django.http import Http404
from django.utils import timezone
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .leaderboard_privacy import display_name, request_language
from .leagues import MAX_TIER, TIER_NAMES, current_tiers, ranked, week_bounds, week_start_of, week_totals
from .leagues_flags import leagues_enabled
from .models import LeagueResult

TOP_ROWS = 30


class MyLeagueView(APIView):
    """Names only, no ids or emails. 404 while LEAGUES_ENABLED is off.

    An opted-out caller gets hidden=True and no standings.
    """

    permission_classes = [IsAuthenticated]

    def get(self, request):
        from api.users.models import User

        if not leagues_enabled():
            raise Http404
        me = request.user
        week = week_start_of(timezone.now())
        end = week_bounds(week)[1]
        base = {"week_start": week.isoformat(), "week_end": end.isoformat(), "max_tier": MAX_TIER}
        profile = getattr(me, "profile", None)
        if bool(getattr(profile, "leaderboard_opt_out", False)):
            tier = current_tiers([me.id])[me.id]
            return Response({**base, "hidden": True, "tier": tier, "tier_name": TIER_NAMES[tier - 1],
                             "standings": [], "last_result": None})

        totals = week_totals(week)
        totals.setdefault(me.id, 0)  # shown even with no XP yet
        tiers = current_tiers(totals.keys())
        my_tier = tiers[me.id]
        pool = ranked({uid: xp for uid, xp in totals.items() if tiers[uid] == my_tier})
        pos_of_me = next(i for i, (uid, _) in enumerate(pool) if uid == me.id)
        shown = pool[:TOP_ROWS]
        if pos_of_me >= TOP_ROWS:
            shown.append(pool[pos_of_me])
        users = {u.id: u for u in User.objects.filter(id__in=[uid for uid, _ in shown])}
        lang = request_language(request)
        standings = []
        for uid, xp in shown:
            rank = pool.index((uid, xp)) + 1
            standings.append({
                "rank": rank,
                "display_name": display_name(users[uid], rank, lang) if uid in users else "",
                "xp": xp,
                "is_self": uid == me.id,
            })
        last = LeagueResult.objects.filter(user=me).order_by("-week_start").first()
        return Response({
            **base,
            "hidden": False,
            "tier": my_tier,
            "tier_name": TIER_NAMES[my_tier - 1],
            "standings": standings,
            "last_result": None if last is None else {
                "week_start": last.week_start.isoformat(),
                "rank": last.rank,
                "outcome": last.outcome,
            },
        })
