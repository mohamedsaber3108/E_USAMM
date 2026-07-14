from django.contrib import admin
from unfold.admin import ModelAdmin
from .models import OnboardingQuiz, LearningPath, CourseRelationship


@admin.register(OnboardingQuiz)
class OnboardingQuizAdmin(ModelAdmin):
    list_display = ["user", "skill_level", "primary_goal", "selected_domain", "is_completed", "completed_at"]
    list_filter = ["skill_level", "primary_goal", "selected_domain", "is_completed"]
    search_fields = ["user__email"]
    readonly_fields = ["responses"]


@admin.register(LearningPath)
class LearningPathAdmin(ModelAdmin):
    list_display = ["user", "title", "total_courses", "estimated_weeks", "progress_percentage", "is_active", "is_accepted"]
    list_filter = ["is_active", "is_accepted", "path_type"]
    search_fields = ["user__email", "title"]
    readonly_fields = ["path_data"]


@admin.register(CourseRelationship)
class CourseRelationshipAdmin(ModelAdmin):
    list_display = ["source_course", "relationship_type", "target_course", "strength"]
    list_filter = ["relationship_type"]
    raw_id_fields = ["source_course", "target_course"]
