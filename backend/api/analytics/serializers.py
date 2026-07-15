"""
Analytics Serializers - User behavior and platform analytics
"""

from rest_framework import serializers
from .models import UserActivity, CourseAnalytics, UserLearningStats, PlatformMetrics


class UserActivitySerializer(serializers.ModelSerializer):
    """Serializer for UserActivity"""

    class Meta:
        model = UserActivity
        fields = [
            "id",
            "activity_type",
            "related_type",
            "related_id",
            "metadata",
            "session_id",
            "platform",
            "device_type",
            "created_at",
        ]
        read_only_fields = ["user"]


class UserActivityCreateSerializer(serializers.Serializer):
    """Serializer for creating a user activity"""

    activity_type = serializers.CharField()
    related_type = serializers.CharField(required=False, allow_blank=True)
    related_id = serializers.IntegerField(required=False, allow_null=True)
    metadata = serializers.DictField(required=False, default=dict)
    session_id = serializers.CharField(required=False, allow_blank=True)
    platform = serializers.CharField(required=False, allow_blank=True)
    device_type = serializers.CharField(required=False, allow_blank=True)


class CourseAnalyticsSerializer(serializers.ModelSerializer):
    """Serializer for CourseAnalytics"""

    course_title = serializers.CharField(source="course.title", read_only=True)

    class Meta:
        model = CourseAnalytics
        fields = [
            "id",
            "course",
            "course_title",
            "total_enrollments",
            "active_enrollments",
            "completion_rate",
            "avg_time_to_complete",
            "avg_progress_percentage",
            "total_cards_revealed",
            "total_cards_completed",
            "avg_quiz_score",
            "total_reviews",
            "avg_rating",
            "last_updated",
        ]


class UserLearningStatsSerializer(serializers.ModelSerializer):
    """Serializer for UserLearningStats"""

    class Meta:
        model = UserLearningStats
        fields = [
            "id",
            "total_learning_minutes",
            "weekly_learning_minutes",
            "monthly_learning_minutes",
            "courses_enrolled",
            "courses_completed",
            "courses_in_progress",
            "total_cards_revealed",
            "total_cards_completed",
            "total_quizzes_passed",
            "current_streak",
            "longest_streak",
            "total_xp",
            "current_level",
            "activity_heatmap",
            "preferred_hours",
            "last_updated",
        ]


class PlatformMetricsSerializer(serializers.ModelSerializer):
    """Serializer for PlatformMetrics"""

    class Meta:
        model = PlatformMetrics
        fields = [
            "id",
            "total_users",
            "active_users_today",
            "active_users_weekly",
            "active_users_monthly",
            "total_courses",
            "total_enrollments",
            "total_completions",
            "total_xp_awarded",
            "total_badges_earned",
            "total_cards_revealed",
            "total_revenue",
            "calculated_at",
        ]


class ActivitySummarySerializer(serializers.Serializer):
    """Serializer for activity summary"""

    total_activities = serializers.IntegerField()
    activities_by_type = serializers.DictField()
    most_active_day = serializers.DateField()
    most_active_hour = serializers.IntegerField()


class LearningProgressSerializer(serializers.Serializer):
    """Serializer for learning progress"""

    period = serializers.CharField()
    total_minutes = serializers.IntegerField()
    cards_completed = serializers.IntegerField()
    courses_progress = serializers.ListField()


# ============================================================
# Admin Analytics Serializers
# ============================================================

class AdminOverviewSerializer(serializers.Serializer):
    """Serializer for admin dashboard overview stats"""

    total_users = serializers.IntegerField()
    active_users_today = serializers.IntegerField()
    active_users_weekly = serializers.IntegerField()
    active_users_monthly = serializers.IntegerField()
    new_users_today = serializers.IntegerField()
    new_users_weekly = serializers.IntegerField()
    new_users_monthly = serializers.IntegerField()
    total_courses = serializers.IntegerField()
    total_enrollments = serializers.IntegerField()
    active_enrollments = serializers.IntegerField()
    total_completions = serializers.IntegerField()
    overall_completion_rate = serializers.FloatField()
    total_xp_awarded = serializers.IntegerField()
    total_badges_earned = serializers.IntegerField()


class UserGrowthSerializer(serializers.Serializer):
    """Serializer for user growth data point"""

    date = serializers.CharField()
    new_users = serializers.IntegerField()
    total_users = serializers.IntegerField()


class CoursePerformanceSerializer(serializers.Serializer):
    """Serializer for course performance data"""

    course_id = serializers.IntegerField()
    course_title = serializers.CharField()
    course_slug = serializers.CharField()
    total_enrollments = serializers.IntegerField()
    active_enrollments = serializers.IntegerField()
    completion_rate = serializers.FloatField()
    avg_rating = serializers.FloatField()
    total_reviews = serializers.IntegerField()
    avg_quiz_score = serializers.FloatField()
