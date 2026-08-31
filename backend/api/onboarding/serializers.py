"""
Onboarding & Tour Configuration Serializers
"""

from rest_framework import serializers
from .models import OnboardingStep, TourAnalytics, TourConfig, LearningPath


class OnboardingStepSerializer(serializers.ModelSerializer):
    """Serializer for OnboardingStep model."""

    class Meta:
        model = OnboardingStep
        fields = [
            "id",
            "tour_name",
            "order",
            "variant",
            "is_active",
            "title",
            "title_ar",
            "description",
            "description_ar",
            "target_selector",
            "masar_expression",
            "masar_gesture",
            "next_trigger",
            "auto_advance_delay",
            "spotlight_padding",
            "tooltip_position",
            "action_hint",
            "media_type",
            "media_url",
            "views_count",
            "completions_count",
            "skips_count",
            "notes",
            "tags",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "views_count",
            "completions_count",
            "skips_count",
            "created_at",
            "updated_at",
        ]


class TourAnalyticsSerializer(serializers.ModelSerializer):
    """Serializer for TourAnalytics model."""

    class Meta:
        model = TourAnalytics
        fields = [
            "id",
            "tour_name",
            "variant",
            "user",
            "session_id",
            "started_at",
            "completed_at",
            "last_step_index",
            "total_steps",
            "status",
            "total_duration_seconds",
            "avg_time_per_step",
            "step_progress",
            "device_type",
            "platform",
            "language",
            "created_at",
        ]
        read_only_fields = [
            "started_at",
            "completed_at",
            "total_duration_seconds",
            "avg_time_per_step",
            "step_progress",
            "created_at",
        ]


class TourConfigSerializer(serializers.ModelSerializer):
    """Serializer for TourConfig model."""

    class Meta:
        model = TourConfig
        fields = [
            "id",
            "tours_enabled",
            "first_login_tour_enabled",
            "periodic_tour_enabled",
            "days_between_tours",
            "ab_test_enabled",
            "ab_test_variant",
            "default_auto_advance_delay",
            "default_spotlight_padding",
            "track_tour_analytics",
            "track_step_interactions",
            "notes",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["created_at", "updated_at"]


class TourStepOrderSerializer(serializers.Serializer):
    """Serializer for reordering tour steps."""

    step_id = serializers.IntegerField()
    new_order = serializers.IntegerField()
    tour_name = serializers.CharField()


class TourAnalyticsSummarySerializer(serializers.Serializer):
    """Serializer for tour analytics summary."""

    tour_name = serializers.CharField()
    variant = serializers.CharField()
    total_starts = serializers.IntegerField()
    total_completions = serializers.IntegerField()
    completion_rate = serializers.FloatField()
    avg_duration_seconds = serializers.FloatField()
    dropped_at_step = serializers.IntegerField()
    device_breakdown = serializers.DictField()
    language_breakdown = serializers.DictField()


class LearningPathAdminSerializer(serializers.ModelSerializer):
    """Admin serializer for LearningPath with full fields."""

    user_email = serializers.EmailField(source='user.email', read_only=True)

    class Meta:
        model = LearningPath
        fields = [
            'id', 'user', 'user_email', 'title', 'title_ar',
            'description', 'description_ar', 'goal_summary', 'goal_summary_ar',
            'path_data', 'estimated_weeks', 'total_courses', 'total_hours',
            'is_active', 'is_accepted', 'progress_percentage', 'path_type',
            'created_at', 'updated_at',
        ]
        read_only_fields = ['created_at', 'updated_at', 'user_email']