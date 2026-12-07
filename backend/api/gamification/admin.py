from django.contrib import admin
from unfold.admin import ModelAdmin, TabularInline
from .models import Badge, UserBadge, XPTransaction, Challenge, UserChallenge, DailyStreak, GlobalChallenge, ChallengeParticipant, XPRule, AchievementRule


@admin.register(XPRule)
class XPRuleAdmin(ModelAdmin):
    list_display = ["verb", "conditions", "xp", "active", "order"]
    list_filter = ["active"]
    search_fields = ["verb"]
    ordering = ["order", "id"]


@admin.register(AchievementRule)
class AchievementRuleAdmin(ModelAdmin):
    list_display = ["badge", "verb", "object_type", "success_only", "min_count", "active"]
    list_filter = ["active", "verb"]
    autocomplete_fields = ["badge"]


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


class ChallengeParticipantInline(TabularInline):
    model = ChallengeParticipant
    extra = 0
    readonly_fields = ["user", "progress", "status", "joined_at", "completed_at"]


@admin.register(GlobalChallenge)
class GlobalChallengeAdmin(ModelAdmin):
    list_display = [
        "title", "action_type", "target_count", "status",
        "starts_at", "ends_at", "xp_reward", "featured",
    ]
    list_filter = ["status", "action_type", "featured", "visibility", "recurrence"]
    search_fields = ["title", "description"]
    date_hierarchy = "starts_at"
    inlines = [ChallengeParticipantInline]
    fieldsets = (
        (None, {"fields": ("title", "title_ar", "description", "description_ar", "icon", "cover_color")}),
        ("Challenge Goal", {"fields": ("action_type", "target_count", "custom_rule")}),
        ("Scheduling", {"fields": ("starts_at", "ends_at", "timezone", "registration_opens_at", "registration_closes_at", "recurrence")}),
        ("Status & Visibility", {"fields": ("status", "visibility", "min_level", "max_participants", "featured")}),
        ("Rewards", {"fields": ("xp_reward", "badge_reward", "reward_title", "reward_description")}),
    )

    def save_model(self, request, obj, form, change):
        if not change:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)
