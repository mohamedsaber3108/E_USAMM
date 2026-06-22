"""
Leaderboard View - Separate file for leaderboard functionality
"""

from rest_framework import generics
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from django.db.models import Sum

from .models import XPTransaction, UserBadge


class LeaderboardView(generics.ListAPIView):
    """View for global leaderboard"""

    permission_classes = [AllowAny]

    def list(self, request, *args, **kwargs):
        """Get leaderboard with user rankings"""
        from api.users.models import User

        limit = int(request.query_params.get("limit", 100))

        # Get total XP for all users
        leaderboard_query = (
            XPTransaction.objects.values("user")
            .annotate(total_xp=Sum("amount"))
            .order_by("-total_xp")[:limit]
        )

        leaderboard = []
        for rank, entry in enumerate(leaderboard_query, start=1):
            user = User.objects.get(id=entry["user"])

            # Calculate level (simple calculation: level = total_xp // 100)
            total_xp = entry["total_xp"] or 0
            level = max(1, total_xp // 100)

            leaderboard.append({
                "rank": rank,
                "user": {
                    "id": user.id,
                    "username": user.email.split("@")[0],
                },
                "total_xp": total_xp,
                "current_level": level,
                "level_title": f"Level {level}",
                "badges_count": UserBadge.objects.filter(user=user).count(),
                "courses_completed": 0,
            })

        # Get current user rank if authenticated
        user_rank = None
        if request.user.is_authenticated:
            user_xp = (
                XPTransaction.objects.filter(user=request.user).aggregate(
                    total=Sum("amount")
                )["total"]
                or 0
            )
            user_level = max(1, user_xp // 100)

            rank_position = (
                XPTransaction.objects.values("user")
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

        return Response({"leaderboard": leaderboard, "user_rank": user_rank})
