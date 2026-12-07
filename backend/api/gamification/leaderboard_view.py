"""
Leaderboard View - Separate file for leaderboard functionality
"""

from rest_framework import generics
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from django.conf import settings
from django.http import Http404
from django.db.models import Sum
from api.core.throttles import LeaderboardNearbyThrottle
from django.utils import timezone
from django.core.cache import cache
from datetime import timedelta

from .models import XPTransaction, UserBadge
from .leaderboard_privacy import (
    display_name,
    is_staff_viewer,
    request_language,
    visible_to_others,
)


# Cache TTL constants
LEADERBOARD_CACHE_TTL = 120  # 2 minutes
LEADERBOARD_VERSION_KEY = "leaderboard:version"


NEARBY_WINDOW = 5
_PERIOD_DAYS = {"daily": 1, "weekly": 7, "monthly": 30}
_PERIODS = ("all_time", "daily", "weekly", "monthly")  # the values the main board accepts


class NearbyLeaderboardView(APIView):
    """The caller's rank with up to 5 learners above and 5 below.

    Same periods and privacy shaping as LeaderboardView. Order is total XP
    descending, then user id ascending, so ties are stable. An opted-out
    caller gets an empty window plus their own rank (as on the main board).

    shortcut: totals for every visible learner are read into memory,
    switch to a SQL window query when the learner count passes ~50k.
    """

    permission_classes = [IsAuthenticated]
    throttle_classes = [LeaderboardNearbyThrottle]

    def get(self, request):
        from api.users.models import User

        if not getattr(settings, "LEADERBOARD_NEARBY_ENABLED", False):
            raise Http404
        period = request.query_params.get("period", "all_time")
        if period not in _PERIODS:
            return Response({"error": "invalid period"}, status=400)
        lang = request_language(request)
        me = request.user

        profile = getattr(me, "profile", None)
        opted_out = bool(getattr(profile, "leaderboard_opt_out", False))
        if opted_out:
            return Response({
                "leaderboard": [],
                "user_rank": get_user_rank(me, period),
                "period": period,
                "hidden": True,
            })

        queryset = XPTransaction.objects.filter(visible_to_others())
        days = _PERIOD_DAYS.get(period)
        if days:
            queryset = queryset.filter(created_at__gte=timezone.now() - timedelta(days=days))

        totals = list(
            queryset.values("user")
            .annotate(total_xp=Sum("amount"))
            .order_by("-total_xp", "user")
            .values_list("user", "total_xp")
        )
        if not any(uid == me.id for uid, _ in totals):
            totals.append((me.id, 0))  # no XP in this period: ranked last

        idx = next(i for i, (uid, _) in enumerate(totals) if uid == me.id)
        # Equal XP shares a rank, as get_user_rank does: 1 + learners with more XP.
        first_pos = {}
        for i, (_, txp) in enumerate(totals):
            first_pos.setdefault(txp or 0, i)

        def rank_at(i):
            return first_pos[totals[i][1] or 0] + 1

        start = max(0, idx - NEARBY_WINDOW)
        window = totals[start:idx + NEARBY_WINDOW + 1]
        users_map = {u.id: u for u in User.objects.filter(id__in=[uid for uid, _ in window])}

        rows = []
        for pos, (uid, xp) in enumerate(window, start=start):
            user = users_map.get(uid)
            if not user:
                continue
            xp = xp or 0
            level = max(1, xp // 100)
            name = display_name(user, rank_at(pos), lang)
            rows.append({
                "rank": rank_at(pos),
                "user": {"display_name": name, "username": name},
                "total_xp": xp,
                "current_level": level,
                "level_title": f"Level {level}",
                "is_self": uid == me.id,
            })

        own_xp = totals[idx][1] or 0
        return Response({
            "leaderboard": rows,
            "user_rank": {
                "rank": rank_at(idx),
                "total_xp": own_xp,
                "current_level": max(1, own_xp // 100),
                "level_title": f"Level {max(1, own_xp // 100)}",
            },
            "period": period,
        })


class LeaderboardView(generics.ListAPIView):
    """View for global leaderboard with time period support"""

    permission_classes = [IsAuthenticated]

    def list(self, request, *args, **kwargs):
        """
        Get leaderboard with user rankings.

        Query params:
            period: all_time (default), weekly, monthly
            limit: max entries (default 100)
        """
        limit = int(request.query_params.get("limit", 100))
        period = request.query_params.get("period", "all_time")

        lang = request_language(request)
        staff = is_staff_viewer(request)

        # The cache holds viewer-neutral rows (with the user id, server side only).
        # Per-viewer fields (is_self, staff id) are added after the cache read.
        # The version number is bumped when a profile is saved (see signals.py),
        # so an opt-out change drops every cached board at once.
        version = cache.get(LEADERBOARD_VERSION_KEY, 0)
        cache_key = f"leaderboard:v2:{version}:{period}:{limit}:{lang}"
        rows = cache.get(cache_key)

        if rows is None:
            rows = self._build_rows(period, limit, lang)
            cache.set(cache_key, rows, LEADERBOARD_CACHE_TTL)

        leaderboard = []
        for row in rows:
            row = dict(row)
            uid = row.pop("_uid")
            row["is_self"] = bool(request.user.is_authenticated and uid == request.user.id)
            if staff:
                row["user"] = dict(row["user"], id=uid)
            leaderboard.append(row)

        user_rank = None
        if request.user.is_authenticated:
            user_rank = self._get_user_rank(request.user, period)

        return Response({
            "leaderboard": leaderboard,
            "user_rank": user_rank,
            "period": period,
        })

    def _build_rows(self, period: str, limit: int, lang: str) -> list:
        from api.users.models import User

        # Build base queryset with time filter; opted-out learners never appear
        queryset = XPTransaction.objects.filter(visible_to_others())

        if period == "daily":
            start_date = timezone.now() - timedelta(days=1)
            queryset = queryset.filter(created_at__gte=start_date)
        elif period == "weekly":
            start_date = timezone.now() - timedelta(days=7)
            queryset = queryset.filter(created_at__gte=start_date)
        elif period == "monthly":
            start_date = timezone.now() - timedelta(days=30)
            queryset = queryset.filter(created_at__gte=start_date)

        leaderboard_query = (
            queryset.values("user")
            .annotate(total_xp=Sum("amount"))
            .order_by("-total_xp")[:limit]
        )

        leaderboard = []
        user_ids = [entry["user"] for entry in leaderboard_query]
        users_map = {u.id: u for u in User.objects.filter(id__in=user_ids)}

        # Batch fetch badges count for better performance
        badges_counts = dict(
            UserBadge.objects.filter(user_id__in=user_ids)
            .values("user")
            .annotate(count=Sum("id"))
            .values_list("user", "count")
        )

        for rank, entry in enumerate(leaderboard_query, start=1):
            user = users_map.get(entry["user"])
            if not user:
                continue

            total_xp = entry["total_xp"] or 0
            level = max(1, total_xp // 100)

            name = display_name(user, rank, lang)
            leaderboard.append({
                "_uid": user.id,
                "rank": rank,
                "user": {"display_name": name, "username": name},
                "total_xp": total_xp,
                "current_level": level,
                "level_title": f"Level {level}",
                "badges_count": badges_counts.get(user.id, 0),
            })

        return leaderboard

    def _get_user_rank(self, user, period: str) -> dict:
        return get_user_rank(user, period)


def get_user_rank(user, period: str) -> dict:
    """Rank for one user. Equal XP shares a rank (1 + learners with more XP).

    Shared by LeaderboardView and NearbyLeaderboardView.
    """
    queryset = XPTransaction.objects.all()
    days = _PERIOD_DAYS.get(period)
    if days:
        queryset = queryset.filter(created_at__gte=timezone.now() - timedelta(days=days))

    user_xp = queryset.filter(user=user).aggregate(total=Sum("amount"))["total"] or 0
    user_level = max(1, user_xp // 100)

    # Rank among visible learners only (opted-out learners are not counted)
    rank_position = (
        queryset.filter(visible_to_others())
        .values("user")
        .annotate(total_xp=Sum("amount"))
        .filter(total_xp__gt=user_xp)
        .count()
        + 1
    )

    return {
        "rank": rank_position,
        "total_xp": user_xp,
        "current_level": user_level,
        "level_title": f"Level {user_level}",
    }
