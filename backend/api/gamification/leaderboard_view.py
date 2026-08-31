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


# Cache TTL constants
LEADERBOARD_CACHE_TTL = 120  # 2 minutes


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
        from api.users.models import User

        limit = int(request.query_params.get("limit", 100))
        period = request.query_params.get("period", "all_time")

        # Try to get cached leaderboard
        cache_key = f"leaderboard:{period}:{limit}"
        cached_data = cache.get(cache_key)
        
        if cached_data is not None:
            # Still need to compute user rank for authenticated users
            user_rank = None
            if request.user.is_authenticated:
                user_rank = self._get_user_rank(request.user, period)
            cached_data["user_rank"] = user_rank
            return Response(cached_data)

        # Build base queryset with time filter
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

            leaderboard.append({
                "rank": rank,
                "user": {
                    "id": user.id,
                    "username": user.email.split("@")[0],
                    "first_name": user.first_name or "",
                },
                "total_xp": total_xp,
                "current_level": level,
                "level_title": f"Level {level}",
                "badges_count": badges_counts.get(user.id, 0),
            })

        # Get current user rank if authenticated
        user_rank = None
        if request.user.is_authenticated:
            user_rank = self._get_user_rank(request.user, period)

        response_data = {
            "leaderboard": leaderboard,
            "user_rank": user_rank,
            "period": period,
        }
        
        # Cache the leaderboard (without user-specific data)
        cache_data = {
            "leaderboard": leaderboard,
            "period": period,
        }
        cache.set(cache_key, cache_data, LEADERBOARD_CACHE_TTL)

        return Response(response_data)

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

        rank_position = (
            queryset.values("user")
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
