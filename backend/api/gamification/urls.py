from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    BadgeViewSet,
    UserBadgeViewSet,
    XPTransactionViewSet,
    ChallengeViewSet,
    UserChallengeViewSet,
    DailyStreakView,
    DailyStreakUpdateView,
    WeeklyGoalView,
    WeeklyGoalSetView,
)
from .leaderboard_view import LeaderboardView

router = DefaultRouter()
router.register(r"badges", BadgeViewSet, basename="badge")
router.register(r"my-badges", UserBadgeViewSet, basename="user-badge")
router.register(r"xp-history", XPTransactionViewSet, basename="xp-transaction")
router.register(r"challenges", ChallengeViewSet, basename="challenge")
router.register(r"my-challenges", UserChallengeViewSet, basename="user-challenge")

urlpatterns = [
    path("", include(router.urls)),
    path("leaderboard/", LeaderboardView.as_view(), name="leaderboard"),
    path("streak/", DailyStreakView.as_view(), name="daily-streak"),
    path("streak/update/", DailyStreakUpdateView.as_view(), name="daily-streak-update"),
    path("weekly-goal/", WeeklyGoalView.as_view(), name="weekly-goal"),
    path("weekly-goal/set/", WeeklyGoalSetView.as_view(), name="weekly-goal-set"),
]