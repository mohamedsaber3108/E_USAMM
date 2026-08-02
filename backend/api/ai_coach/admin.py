from django.contrib import admin
from unfold.admin import ModelAdmin
from .models import (
    CoachSession,
    TutorSession,
    AIInsight,
    UserLearningPattern,
    StudySession,
    SmartNudge,
)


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


@admin.register(UserLearningPattern)
class UserLearningPatternAdmin(ModelAdmin):
    list_display = [
        "user",
        "best_study_hour",
        "learning_style",
        "consecutive_study_days",
        "completion_rate",
        "at_risk_of_dropout",
        "burnout_risk",
        "updated_at",
    ]
    list_filter = ["learning_style", "at_risk_of_dropout", "burnout_risk"]
    search_fields = ["user__email"]
    readonly_fields = [
        "total_study_minutes",
        "study_sessions_count",
        "average_session_minutes",
        "study_time_distribution",
        "weak_skills",
    ]


@admin.register(StudySession)
class StudySessionAdmin(ModelAdmin):
    list_display = [
        "user",
        "course",
        "started_at",
        "duration_minutes",
        "cards_completed",
        "quizzes_passed",
        "focus_score",
    ]
    list_filter = ["started_at"]
    search_fields = ["user__email", "course__title"]
    date_hierarchy = "started_at"
    readonly_fields = ["started_at", "ended_at", "duration_minutes"]


@admin.register(SmartNudge)
class SmartNudgeAdmin(ModelAdmin):
    list_display = [
        "user",
        "nudge_type",
        "title",
        "priority",
        "is_dismissed",
        "is_actioned",
        "created_at",
        "expires_at",
    ]
    list_filter = ["nudge_type", "priority", "is_dismissed", "is_actioned", "created_at"]
    search_fields = ["user__email", "title", "message"]
    date_hierarchy = "created_at"
    readonly_fields = ["created_at"]
