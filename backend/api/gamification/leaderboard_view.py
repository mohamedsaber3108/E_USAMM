"""
Leaderboard View - Separate file for leaderboard functionality
"""

from rest_framework import generics
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from django.db.models import Sum
from django.utils import timezone
from datetime import timedelta

from .models import XPTransaction, UserBadge


class LeaderboardView(generics.ListAPIView):
    """View for global leaderboard with time period support"""

    permission_classes = [AllowAny]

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

        # Build base queryset with time filter
        queryset = XPTransaction.objects.all()

        if period == "weekly":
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
                "badges_count": UserBadge.objects.filter(user=user).count(),
            })

        # Get current user rank if authenticated
        user_rank = None
        if request.user.is_authenticated:
            user_xp = (
                queryset.filter(user=request.user).aggregate(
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

            user_rank = {
                "rank": rank_position,
                "total_xp": user_xp,
                "current_level": user_level,
                "level_title": f"Level {user_level}",
            }

        return Response({
            "leaderboard": leaderboard,
            "user_rank": user_rank,
            "period": period,
        })
