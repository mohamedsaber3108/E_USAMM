from django.contrib import admin
from unfold.admin import ModelAdmin
from .models import CoachSession, TutorSession, AIInsight


@admin.register(CoachSession)
class CoachSessionAdmin(ModelAdmin):
    list_display = [
        "user",
        "session_type",
        "title",
        "message_count",
        "active",
        "created_at",
    ]
    list_filter = ["session_type", "active", "created_at"]
    search_fields = ["user__email", "title"]
    date_hierarchy = "created_at"
    readonly_fields = ["message_count"]


@admin.register(TutorSession)
class TutorSessionAdmin(ModelAdmin):
    list_display = [
        "user",
        "course",
        "card",
        "current_topic",
        "message_count",
        "active",
        "created_at",
    ]
    list_filter = ["active", "created_at"]
    search_fields = ["user__email", "course__title", "current_topic"]
    date_hierarchy = "created_at"
    readonly_fields = ["message_count"]


@admin.register(AIInsight)
class AIInsightAdmin(ModelAdmin):
    list_display = [
        "user",
        "insight_type",
        "title",
        "confidence",
        "is_dismissed",
        "is_actioned",
        "created_at",
    ]
    list_filter = ["insight_type", "is_dismissed", "is_actioned", "created_at"]
    search_fields = ["user__email", "title", "description"]
    date_hierarchy = "created_at"
