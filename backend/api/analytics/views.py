"""
Analytics Views - ViewSets for user behavior and platform analytics
"""

from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, IsAdminUser
from django.utils import timezone
from django.db.models import Count, Sum, Avg
from django.db.models.functions import TruncDate, TruncHour
from datetime import timedelta

from .models import UserActivity, CourseAnalytics, UserLearningStats
from .serializers import (
    UserActivitySerializer,
    UserActivityCreateSerializer,
    CourseAnalyticsSerializer,
    UserLearningStatsSerializer,
    ActivitySummarySerializer,
    LearningProgressSerializer,
)


class UserActivityViewSet(viewsets.ModelViewSet):
    """
    ViewSet for tracking user activities.
    """

    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        """Only return the current user's activities"""
        if getattr(self, "swagger_fake_view", False):
            return UserActivity.objects.none()
        return UserActivity.objects.filter(user=self.request.user)

    def get_serializer_class(self):
        if self.action == "create":
            return UserActivityCreateSerializer
        return UserActivitySerializer

    def create(self, request, *args, **kwargs):
        """Create a new activity record"""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        activity = UserActivity.objects.create(
            user=request.user,
            activity_type=serializer.validated_data["activity_type"],
            related_type=serializer.validated_data.get("related_type", ""),
            related_id=serializer.validated_data.get("related_id"),
            metadata=serializer.validated_data.get("metadata", {}),
            session_id=serializer.validated_data.get("session_id", ""),
            platform=serializer.validated_data.get("platform", ""),
            device_type=serializer.validated_data.get("device_type", ""),
        )

        result_serializer = UserActivitySerializer(activity)
        return Response(result_serializer.data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=["get"], url_path="summary")
    def get_summary(self, request):
        """Get activity summary for the user"""
        user = request.user

        # Get date range
        days = int(request.query_params.get("days", 30))
        start_date = timezone.now() - timedelta(days=days)

        activities = UserActivity.objects.filter(user=user, created_at__gte=start_date)

        # Total activities
        total = activities.count()

        # Activities by type
        by_type = (
            activities.values("activity_type")
            .annotate(count=Count("id"))
            .order_by("-count")
        )

        activities_by_type = {item["activity_type"]: item["count"] for item in by_type}

        # Most active day
        most_active_day_data = (
            activities.annotate(date=TruncDate("created_at"))
            .values("date")
            .annotate(count=Count("id"))
            .order_by("-count")
            .first()
        )

        most_active_day = most_active_day_data["date"] if most_active_day_data else None

        # Most active hour
        most_active_hour_data = (
            activities.annotate(hour=TruncHour("created_at"))
            .values("hour")
            .annotate(count=Count("id"))
            .order_by("-count")
            .first()
        )

        most_active_hour = (
            most_active_hour_data["hour"].hour if most_active_hour_data else 0
        )

        summary = {
            "total_activities": total,
            "activities_by_type": activities_by_type,
            "most_active_day": most_active_day,
            "most_active_hour": most_active_hour,
        }

        serializer = ActivitySummarySerializer(summary)
        return Response(serializer.data)

    @action(detail=False, methods=["get"], url_path="timeline")
    def get_timeline(self, request):
        """Get activity timeline"""
        days = int(request.query_params.get("days", 7))
        start_date = timezone.now() - timedelta(days=days)

        activities = (
            self.get_queryset()
            .filter(created_at__gte=start_date)
            .order_by("-created_at")[:100]
        )

        serializer = self.get_serializer(activities, many=True)
        return Response(serializer.data)


class CourseAnalyticsViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet for viewing course analytics.
    Admin only for full access, users can see basic stats.
    """

    serializer_class = CourseAnalyticsSerializer
    queryset = CourseAnalytics.objects.all()

    def get_permissions(self):
        """Admin users have full access"""
        if self.action in ["update", "partial_update", "refresh"]:
            return [IsAdminUser()]
        return [IsAuthenticated()]

    def get_queryset(self):
        """Filter queryset based on user role"""
        queryset = super().get_queryset()

        # Non-admin users can only see analytics for courses they're enrolled in
        if not self.request.user.is_staff:
            from api.courses.models import CourseEnrollment

            enrolled_course_ids = CourseEnrollment.objects.filter(
                user=self.request.user
            ).values_list("course_id", flat=True)
            queryset = queryset.filter(course_id__in=enrolled_course_ids)

        return queryset

    @action(detail=True, methods=["post"], url_path="refresh")
    def refresh_analytics(self, request, pk=None):
        """Refresh course analytics (admin only)"""
        analytics = self.get_object()

        # Recalculate analytics
        from api.courses.models import CourseEnrollment, CardProgress, CourseReview

        course = analytics.course

        # Enrollment stats
        enrollments = CourseEnrollment.objects.filter(course=course)
        analytics.total_enrollments = enrollments.count()
        analytics.active_enrollments = enrollments.filter(is_active=True).count()

        # Completion rate
        completed = enrollments.filter(status="completed").count()
        if analytics.total_enrollments > 0:
            analytics.completion_rate = (completed / analytics.total_enrollments) * 100

        # Card stats
        card_progress = CardProgress.objects.filter(card__course=course)
        analytics.total_cards_revealed = card_progress.filter(revealed=True).count()
        analytics.total_cards_completed = card_progress.filter(completed=True).count()

        # Quiz score
        quiz_scores = card_progress.filter(quiz_score__isnull=False).values_list(
            "quiz_score", flat=True
        )
        if quiz_scores:
            analytics.avg_quiz_score = sum(quiz_scores) / len(quiz_scores)

        # Rating stats
        reviews = CourseReview.objects.filter(course=course)
        analytics.total_reviews = reviews.count()
        if analytics.total_reviews > 0:
            analytics.avg_rating = reviews.aggregate(Avg("rating"))["rating__avg"]

        analytics.save()

        serializer = self.get_serializer(analytics)
        return Response(serializer.data)


class UserLearningStatsViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet for viewing user learning stats.
    Users can only see their own stats.
    """

    serializer_class = UserLearningStatsSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        """Only return the current user's stats"""
        if getattr(self, "swagger_fake_view", False):
            return UserLearningStats.objects.none()
        return UserLearningStats.objects.filter(user=self.request.user)

    def list(self, request, *args, **kwargs):
        """Return the user's stats (single object)"""
        stats, created = UserLearningStats.objects.get_or_create(user=request.user)
        serializer = self.get_serializer(stats)
        return Response(serializer.data)

    @action(detail=False, methods=["get"], url_path="progress")
    def get_progress(self, request):
        """Get learning progress over time"""
        period = request.query_params.get("period", "week")

        if period == "week":
            days = 7
        elif period == "month":
            days = 30
        elif period == "year":
            days = 365
        else:
            days = 7

        start_date = timezone.now() - timedelta(days=days)

        activities = UserActivity.objects.filter(
            user=request.user,
            activity_type__in=["card_complete", "course_complete"],
            created_at__gte=start_date,
        )

        # Calculate progress
        cards_completed = activities.filter(activity_type="card_complete").count()
        _ = activities.filter(activity_type="course_complete").count()  # noqa: F841

        # Get learning time (approximate based on activities)
        learning_activities = UserActivity.objects.filter(
            user=request.user,
            activity_type__in=["card_reveal", "card_complete", "course_view"],
            created_at__gte=start_date,
        )

        # Estimate learning minutes (rough approximation)
        total_minutes = (
            learning_activities.count() * 2
        )  # 2 minutes per activity on average

        progress = {
            "period": period,
            "total_minutes": total_minutes,
            "cards_completed": cards_completed,
            "courses_progress": [{"course_id": None, "progress": 0}],  # Placeholder
        }

        serializer = LearningProgressSerializer(progress)
        return Response(serializer.data)

    @action(detail=False, methods=["get"], url_path="heatmap")
    def get_heatmap(self, request):
        """Get activity heatmap data"""
        stats, created = UserLearningStats.objects.get_or_create(user=request.user)

        return Response(
            {
                "heatmap": stats.activity_heatmap,
                "preferred_hours": stats.preferred_hours,
            }
        )

    @action(detail=False, methods=["post"], url_path="refresh")
    def refresh_stats(self, request):
        """Refresh user learning stats"""
        stats, created = UserLearningStats.objects.get_or_create(user=request.user)

        # Recalculate stats
        from api.courses.models import CourseEnrollment, CardProgress
        from api.gamification.models import XPTransaction

        # Course stats
        enrollments = CourseEnrollment.objects.filter(user=request.user)
        stats.courses_enrolled = enrollments.count()
        stats.courses_completed = enrollments.filter(status="completed").count()
        stats.courses_in_progress = enrollments.filter(status="in_progress").count()

        # Card stats
        card_progress = CardProgress.objects.filter(user=request.user)
        stats.total_cards_revealed = card_progress.filter(revealed=True).count()
        stats.total_cards_completed = card_progress.filter(completed=True).count()
        stats.total_quizzes_passed = card_progress.filter(quiz_score__gte=70).count()

        # XP stats
        xp_total = (
            XPTransaction.objects.filter(user=request.user).aggregate(
                total=Sum("amount")
            )["total"]
            or 0
        )
        stats.total_xp = xp_total

        # Calculate level based on XP
        levels = [
            (1, 0),
            (2, 500),
            (3, 1500),
            (4, 3500),
            (5, 7000),
            (6, 12000),
            (7, 20000),
            (8, 32000),
            (9, 50000),
            (10, 75000),
        ]
        for level, xp_threshold in reversed(levels):
            if stats.total_xp >= xp_threshold:
                stats.current_level = level
                break

        # Streak stats (from user profile if available)
        if hasattr(request.user, "profile"):
            stats.current_streak = request.user.profile.current_streak
            stats.longest_streak = request.user.profile.longest_streak

        stats.save()

        serializer = self.get_serializer(stats)
        return Response(serializer.data)
