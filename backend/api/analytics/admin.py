from django.contrib import admin
from unfold.admin import ModelAdmin
from .models import UserActivity, CourseAnalytics, UserLearningStats, PlatformMetrics


@admin.register(UserActivity)
class UserActivityAdmin(ModelAdmin):
    list_display = ["user", "activity_type", "platform", "device_type", "created_at"]
    list_filter = ["activity_type", "platform", "device_type", "created_at"]
    search_fields = ["user__email"]
    date_hierarchy = "created_at"


@admin.register(CourseAnalytics)
class CourseAnalyticsAdmin(ModelAdmin):
    list_display = [
        "course",
        "total_enrollments",
        "active_enrollments",
        "completion_rate",
        "avg_rating",
        "last_updated",
    ]
    list_filter = ["last_updated"]
    search_fields = ["course__title"]
    readonly_fields = [
        "total_enrollments",
        "active_enrollments",
        "completion_rate",
        "avg_rating",
    ]


@admin.register(UserLearningStats)
class UserLearningStatsAdmin(ModelAdmin):
    list_display = [
        "user",
        "total_learning_minutes",
        "courses_completed",
        "current_streak",
        "longest_streak",
        "total_xp",
        "current_level",
    ]
    list_filter = ["current_level"]
    search_fields = ["user__email"]


@admin.register(PlatformMetrics)
class PlatformMetricsAdmin(ModelAdmin):
    list_display = [
        "total_users",
        "active_users_today",
        "active_users_weekly",
        "total_courses",
        "total_enrollments",
        "calculated_at",
    ]
    readonly_fields = [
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
