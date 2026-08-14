"""
Gamification Views - ViewSets for XP, Badges, Levels, Streaks, Challenges
"""

from rest_framework import viewsets, status, generics
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from django.db.models import Sum

from .models import Badge, UserBadge, XPTransaction, Challenge, UserChallenge, DailyStreak, WeeklyGoal
from .serializers import (
    BadgeSerializer,
    BadgeListSerializer,
    UserBadgeSerializer,
    XPTransactionSerializer,
    ChallengeSerializer,
    ChallengeListSerializer,
    UserChallengeSerializer,
    UserChallengeCreateSerializer,
    DailyStreakSerializer,
    WeeklyGoalSerializer,
    WeeklyGoalSetSerializer,
)


class BadgeViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet for viewing badges.
    """

    queryset = Badge.objects.filter(active=True)

    def get_serializer_class(self):
        if self.action == "retrieve":
            return BadgeSerializer
        return BadgeListSerializer

    def get_permissions(self):
        """Allow anyone to view badges"""
        return [AllowAny()]

    def get_queryset(self):
        """Filter badges by type"""
        queryset = super().get_queryset()
        badge_type = self.request.query_params.get("badge_type")
        if badge_type:
            queryset = queryset.filter(badge_type=badge_type)
        return queryset


class UserBadgeViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet for viewing user's earned badges.
    """

    serializer_class = UserBadgeSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        """Only return the current user's badges"""
        if getattr(self, "swagger_fake_view", False):
            return UserBadge.objects.none()
        return UserBadge.objects.filter(user=self.request.user)

    @action(detail=False, methods=["get"], url_path="recent")
    def recent_badges(self, request):
        """Get user's most recent badges"""
        recent = self.get_queryset()[:5]
        serializer = self.get_serializer(recent, many=True)
        return Response(serializer.data)


class XPTransactionViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet for viewing user's XP transaction history.
    """

    serializer_class = XPTransactionSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        """Only return the current user's XP transactions"""
        if getattr(self, "swagger_fake_view", False):
            return XPTransaction.objects.none()
        queryset = XPTransaction.objects.filter(user=self.request.user)

        # Filter by source
        source = self.request.query_params.get("source")
        if source:
            queryset = queryset.filter(source=source)

        # Filter by date range
        start_date = self.request.query_params.get("start_date")
        end_date = self.request.query_params.get("end_date")
        if start_date:
            queryset = queryset.filter(created_at__date__gte=start_date)
        if end_date:
            queryset = queryset.filter(created_at__date__lte=end_date)

        return queryset

    @action(detail=False, methods=["get"], url_path="summary")
    def summary(self, request):
        """Get XP summary for the user"""
        user = request.user
        total_xp = (
            XPTransaction.objects.filter(user=user).aggregate(total=Sum("amount"))[
                "total"
            ]
            or 0
        )

        # XP earned this week
        week_start = timezone.now() - timezone.timedelta(days=7)
        weekly_xp = (
            XPTransaction.objects.filter(
                user=user, created_at__gte=week_start
            ).aggregate(total=Sum("amount"))["total"]
            or 0
        )

        # XP earned this month
        month_start = timezone.now() - timezone.timedelta(days=30)
        monthly_xp = (
            XPTransaction.objects.filter(
                user=user, created_at__gte=month_start
            ).aggregate(total=Sum("amount"))["total"]
            or 0
        )

        return Response(
            {
                "total_xp": total_xp,
                "weekly_xp": weekly_xp,
                "monthly_xp": monthly_xp,
            }
        )


class ChallengeViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet for viewing challenges.
    """

    queryset = Challenge.objects.filter(active=True)

    def get_serializer_class(self):
        if self.action == "retrieve":
            return ChallengeSerializer
        return ChallengeListSerializer

    def get_permissions(self):
        """Allow anyone to view challenges"""
        return [AllowAny()]

    def get_queryset(self):
        """Filter challenges by type and availability"""
        queryset = super().get_queryset()

        challenge_type = self.request.query_params.get("challenge_type")
        if challenge_type:
            queryset = queryset.filter(challenge_type=challenge_type)

        # Filter by availability
        now = timezone.now()
        available_only = self.request.query_params.get("available_only", "true")
        if available_only.lower() == "true":
            queryset = queryset.filter(starts_at__lte=now, ends_at__gte=now)

        return queryset


class UserChallengeViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing user's challenge progress.
    """

    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        """Only return the current user's challenges"""
        if getattr(self, "swagger_fake_view", False):
            return UserChallenge.objects.none()
        return UserChallenge.objects.filter(user=self.request.user)

    def get_serializer_class(self):
        if self.action in ["create", "join"]:
            return UserChallengeCreateSerializer
        return UserChallengeSerializer

    def create(self, request, *args, **kwargs):
        """Join a challenge"""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        challenge_id = serializer.validated_data["challenge_id"]

        try:
            challenge = Challenge.objects.get(id=challenge_id, active=True)
        except Challenge.DoesNotExist:
            return Response(
                {"detail": _("Challenge not found or inactive.")},
                status=status.HTTP_404_NOT_FOUND,
            )

        # Check if challenge is available
        now = timezone.now()
        if challenge.starts_at > now or challenge.ends_at < now:
            return Response(
                {"detail": _("Challenge is not currently available.")},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Check if already joined
        if UserChallenge.objects.filter(
            user=request.user, challenge=challenge
        ).exists():
            return Response(
                {"detail": _("Already joined this challenge.")},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Create user challenge
        user_challenge = UserChallenge.objects.create(
            user=request.user, challenge=challenge
        )

        result_serializer = UserChallengeSerializer(user_challenge)
        return Response(result_serializer.data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"], url_path="progress")
    def update_progress(self, request, pk=None):
        """Update challenge progress"""
        user_challenge = self.get_object()

        if user_challenge.status != "active":
            return Response(
                {"detail": _("Challenge is not active.")},
                status=status.HTTP_400_BAD_REQUEST,
            )

        increment = request.data.get("increment", 1)
        user_challenge.progress += increment

        # Check if completed
        if user_challenge.progress >= user_challenge.challenge.target_count:
            user_challenge.status = "completed"
            user_challenge.completed_at = timezone.now()

            # Award XP
            from services.gamification_service import GamificationService

            GamificationService.award_xp(
                user=request.user,
                amount=user_challenge.challenge.xp_reward,
                source="challenge_complete",
                description=f"Completed challenge: {user_challenge.challenge.title}",
            )

        user_challenge.save()

        serializer = self.get_serializer(user_challenge)
        return Response(serializer.data)

    @action(detail=False, methods=["get"], url_path="active")
    def get_active(self, request):
        """Get user's active challenges"""
        active = self.get_queryset().filter(status="active")
        serializer = self.get_serializer(active, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=["get"], url_path="completed")
    def get_completed(self, request):
        """Get user's completed challenges"""
        completed = self.get_queryset().filter(status="completed")
        serializer = self.get_serializer(completed, many=True)
        return Response(serializer.data)


class DailyStreakView(generics.RetrieveAPIView):
    """Get user's daily streak"""

    serializer_class = DailyStreakSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        streak, _ = DailyStreak.objects.get_or_create(user=self.request.user)
        return streak

    def retrieve(self, request, *args, **kwargs):
        """Get streak data with additional computed fields"""
        instance = self.get_object()
        serializer = self.get_serializer(instance)
        
        data = serializer.data
        
        # Add computed fields
        today = timezone.now().date()
        
        # Check if streak is active today
        data["active_today"] = instance.last_activity_date == today
        
        # Check if streak is at risk (last activity was yesterday)
        yesterday = today - timezone.timedelta(days=1)
        data["at_risk"] = instance.last_activity_date == yesterday
        
        # Days until next milestone
        milestones = [7, 14, 30, 60, 100]
        next_milestone = None
        for m in milestones:
            if instance.current_streak < m:
                next_milestone = m
                break
        
        if next_milestone:
            data["next_milestone"] = next_milestone
            data["days_to_milestone"] = next_milestone - instance.current_streak
        else:
            data["next_milestone"] = None
            data["days_to_milestone"] = 0
        
        return Response(data)


class DailyStreakUpdateView(generics.GenericAPIView):
    """Update user's daily streak (called on learning activity)"""

    serializer_class = DailyStreakSerializer
    permission_classes = [IsAuthenticated]

    def post(self, request):
        """Update streak for current user"""
        from tasks.gamification_tasks import update_daily_streak
        
        result = update_daily_streak(request.user.id)
        
        if result.get("success"):
            # Return updated streak data
            streak = DailyStreak.objects.get(user=request.user)
            serializer = self.get_serializer(streak)
            
            response_data = serializer.data
            response_data["streak_extended"] = result.get("streak_extended", False)
            response_data["milestone_reached"] = result.get("milestone_reached")
            
            return Response(response_data, status=status.HTTP_200_OK)
        else:
            return Response(
                {"detail": result.get("error", "Failed to update streak")},
                status=status.HTTP_400_BAD_REQUEST
            )


class WeeklyGoalView(generics.RetrieveAPIView):
    """Get user's current weekly goal"""

    serializer_class = WeeklyGoalSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        """Get or create current week's goal"""
        week_start = WeeklyGoal.get_current_week_start()
        goal, _ = WeeklyGoal.objects.get_or_create(
            user=self.request.user,
            week_start=week_start,
            defaults={"goal_cards": 7}
        )
        return goal

    def retrieve(self, request, *args, **kwargs):
        """Get weekly goal with additional stats"""
        instance = self.get_object()
        serializer = self.get_serializer(instance)
        
        data = serializer.data
        
        # Add weekly stats
        week_start = instance.week_start
        week_end = week_start + timezone.timedelta(days=6)
        
        # XP earned this week
        weekly_xp = XPTransaction.objects.filter(
            user=request.user,
            created_at__date__gte=week_start,
            created_at__date__lte=week_end
        ).aggregate(total=Sum("amount"))["total"] or 0
        
        data["weekly_xp"] = weekly_xp
        
        return Response(data)


class WeeklyGoalSetView(generics.GenericAPIView):
    """Set user's weekly goal"""

    serializer_class = WeeklyGoalSetSerializer
    permission_classes = [IsAuthenticated]

    def post(self, request):
        """Set or update weekly goal"""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        goal_cards = serializer.validated_data["goal_cards"]
        week_start = WeeklyGoal.get_current_week_start()
        
        goal, created = WeeklyGoal.objects.update_or_create(
            user=request.user,
            week_start=week_start,
            defaults={"goal_cards": goal_cards}
        )
        
        result_serializer = WeeklyGoalSerializer(goal)
        return Response(
            result_serializer.data,
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK
        )


class OnboardingTourCompleteView(generics.GenericAPIView):
    """
    POST /api/v1/gamification/onboarding/complete/
    Award XP and badge for completing the platform tour
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        """Award tour completion rewards"""
        from services.gamification_service import get_gamification_service
        from api.gamification.models import Badge, UserBadge

        user = request.user
        gamification = get_gamification_service()

        # Check if user already completed tour (prevent duplicate rewards)
        already_completed = UserBadge.objects.filter(
            user=user,
            badge__badge_type='achievement',
            badge__name__icontains='Explorer'
        ).exists()

        if already_completed:
            return Response({
                'message': 'Tour completion reward already claimed',
                'already_claimed': True
            }, status=status.HTTP_200_OK)

        # Award XP for completing tour
        xp_result = gamification.award_xp(
            user=user,
            source='onboarding_tour_complete',
            amount=50,
            description='Completed platform tour'
        )

        # Try to award "Platform Explorer" badge
        explorer_badge = Badge.objects.filter(
            badge_type='achievement',
            name__icontains='Explorer',
            active=True
        ).first()

        badge_awarded = False
        if explorer_badge:
            badge_result = gamification.award_badge(user, explorer_badge, send_notification=True)
            badge_awarded = badge_result.get('awarded', False)

        return Response({
            'message': 'Tour completion rewards granted!',
            'xp_awarded': xp_result.get('xp_awarded', 50),
            'new_total_xp': xp_result.get('new_total', 0),
            'leveled_up': xp_result.get('leveled_up', False),
            'new_level': xp_result.get('new_level'),
            'badge_awarded': badge_awarded,
            'badge_name': explorer_badge.name if explorer_badge and badge_awarded else None
        }, status=status.HTTP_201_CREATED)