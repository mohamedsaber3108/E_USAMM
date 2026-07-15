from django.contrib import admin
from unfold.admin import ModelAdmin, TabularInline
from .models import Badge, UserBadge, XPTransaction, Challenge, UserChallenge, DailyStreak


@admin.register(Badge)
class BadgeAdmin(ModelAdmin):
    list_display = [
        "title",
        "badge_type",
        "criteria_type",
        "criteria_value",
        "xp_reward",
        "active",
    ]
    list_filter = ["badge_type", "criteria_type", "active"]
    search_fields = ["title", "description"]
    ordering = ["badge_type", "title"]


@admin.register(UserBadge)
class UserBadgeAdmin(ModelAdmin):
    list_display = ["user", "badge", "earned_at"]
    list_filter = ["badge__badge_type", "earned_at"]
    search_fields = ["user__email", "badge__title"]
    date_hierarchy = "earned_at"


@admin.register(XPTransaction)
class XPTransactionAdmin(ModelAdmin):
    list_display = ["user", "amount", "source", "description", "created_at"]
    list_filter = ["source", "created_at"]
    search_fields = ["user__email", "description"]
    date_hierarchy = "created_at"


@admin.register(Challenge)
class ChallengeAdmin(ModelAdmin):
    list_display = [
        "title",
        "challenge_type",
        "target_count",
        "xp_reward",
        "starts_at",
        "ends_at",
        "active",
    ]
    list_filter = ["challenge_type", "active", "starts_at"]
    search_fields = ["title", "description"]
    date_hierarchy = "starts_at"


@admin.register(UserChallenge)
class UserChallengeAdmin(ModelAdmin):
    list_display = ["user", "challenge", "progress", "status", "started_at"]
    list_filter = ["status", "challenge__challenge_type"]
    search_fields = ["user__email", "challenge__title"]


@admin.register(DailyStreak)
class DailyStreakAdmin(ModelAdmin):
    list_display = ["user", "current_streak", "longest_streak", "last_activity_date"]
    list_filter = ["last_activity_date"]
    search_fields = ["user__email"]
    ordering = ["-current_streak"]
    readonly_fields = ["user", "current_streak", "longest_streak", "last_activity_date"]
