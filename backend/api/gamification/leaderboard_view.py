"""
Leaderboard View - Separate file for leaderboard functionality
"""

from rest_framework import generics
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.db.models import Sum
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
        """Get rank for a specific user"""
        queryset = XPTransaction.objects.all()

        if period == "daily":
            start_date = timezone.now() - timedelta(days=1)
            queryset = queryset.filter(created_at__gte=start_date)
        elif period == "weekly":
            start_date = timezone.now() - timedelta(days=7)
            queryset = queryset.filter(created_at__gte=start_date)
        elif period == "monthly":
            start_date = timezone.now() - timedelta(days=30)
            queryset = queryset.filter(created_at__gte=start_date)

        user_xp = (
            queryset.filter(user=user).aggregate(
                total=Sum("amount")
            )["total"]
            or 0
        )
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
