from django.contrib import admin
from unfold.admin import ModelAdmin, TabularInline
from .models import CareerGoal, Roadmap, RoadmapStage, RoadmapMilestone, UserCareerGoal


class RoadmapMilestoneInline(TabularInline):
    model = RoadmapMilestone
    extra = 1
    fields = ["title", "position", "course", "xp_reward"]


class RoadmapStageInline(TabularInline):
    model = RoadmapStage
    extra = 1
    fields = ["title", "position", "estimated_weeks"]


@admin.register(CareerGoal)
class CareerGoalAdmin(ModelAdmin):
    list_display = [
        "title",
        "difficulty_level",
        "avg_timeline_months",
        "user_count",
        "active",
    ]
    list_filter = ["difficulty_level", "active"]
    search_fields = ["title", "description"]
    prepopulated_fields = {"slug": ("title",)}
    ordering = ["title"]


@admin.register(Roadmap)
class RoadmapAdmin(ModelAdmin):
    list_display = ["title", "career_goal", "total_estimated_hours"]
    search_fields = ["title", "career_goal__title"]
    inlines = [RoadmapStageInline]


@admin.register(RoadmapStage)
class RoadmapStageAdmin(ModelAdmin):
    list_display = ["roadmap", "position", "title", "estimated_weeks"]
    list_filter = ["roadmap"]
    search_fields = ["title", "roadmap__title"]
    inlines = [RoadmapMilestoneInline]


@admin.register(RoadmapMilestone)
class RoadmapMilestoneAdmin(ModelAdmin):
    list_display = ["title", "stage", "position", "course", "xp_reward"]
    list_filter = ["stage__roadmap"]
    search_fields = ["title", "stage__title"]


@admin.register(UserCareerGoal)
class UserCareerGoalAdmin(ModelAdmin):
    list_display = ["user", "career_goal", "current_stage", "is_active", "started_at"]
    list_filter = ["is_active", "started_at", "career_goal"]
    search_fields = ["user__email", "career_goal__title"]
    readonly_fields = ["progress_percentage"]
