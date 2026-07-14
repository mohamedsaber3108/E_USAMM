"""
Career Goals & Learning Paths Admin - Full roadmap management.
"""

from django.contrib import admin
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _
from unfold.admin import ModelAdmin, TabularInline
from unfold.decorators import action
from .models import CareerGoal, Roadmap, RoadmapStage, RoadmapMilestone, UserCareerGoal


class RoadmapMilestoneInline(TabularInline):
    model = RoadmapMilestone
    extra = 1
    fields = ["title", "position", "course", "xp_reward", "estimated_hours"]
    ordering = ["position"]


class RoadmapStageInline(TabularInline):
    model = RoadmapStage
    extra = 1
    fields = ["title", "position", "estimated_weeks", "description"]
    ordering = ["position"]


@admin.register(CareerGoal)
class CareerGoalAdmin(ModelAdmin):
    list_display = [
        "title",
        "difficulty_level",
        "avg_timeline_months",
        "user_count",
        "roadmap_count",
        "active",
    ]
    list_filter = ["difficulty_level", "active"]
    search_fields = ["title", "description"]
    prepopulated_fields = {"slug": ("title",)}
    ordering = ["title"]

    fieldsets = [
        (_("Basic Info"), {"fields": ["title", "slug", "description", "icon"]}),
        (_("Settings"), {"fields": ["difficulty_level", "avg_timeline_months", "active"]}),
    ]

    def roadmap_count(self, obj):
        return obj.roadmaps.count()
    roadmap_count.short_description = _("Roadmaps")


@admin.register(Roadmap)
class RoadmapAdmin(ModelAdmin):
    list_display = ["title", "career_goal", "stage_count", "total_estimated_hours", "total_courses"]
    search_fields = ["title", "career_goal__title"]
    list_filter = ["career_goal"]
    inlines = [RoadmapStageInline]

    def stage_count(self, obj):
        return obj.stages.count()
    stage_count.short_description = _("Stages")

    def total_courses(self, obj):
        return RoadmapMilestone.objects.filter(stage__roadmap=obj, course__isnull=False).count()
    total_courses.short_description = _("Courses")


@admin.register(RoadmapStage)
class RoadmapStageAdmin(ModelAdmin):
    list_display = ["roadmap", "position", "title", "estimated_weeks", "milestone_count"]
    list_filter = ["roadmap", "roadmap__career_goal"]
    search_fields = ["title", "roadmap__title"]
    ordering = ["roadmap", "position"]
    inlines = [RoadmapMilestoneInline]

    def milestone_count(self, obj):
        return obj.milestones.count()
    milestone_count.short_description = _("Milestones")


@admin.register(RoadmapMilestone)
class RoadmapMilestoneAdmin(ModelAdmin):
    list_display = ["title", "stage", "position", "course", "xp_reward"]
    list_filter = ["stage__roadmap", "stage__roadmap__career_goal"]
    search_fields = ["title", "stage__title", "course__title"]
    ordering = ["stage__roadmap", "stage__position", "position"]


@admin.register(UserCareerGoal)
class UserCareerGoalAdmin(ModelAdmin):
    list_display = ["user", "career_goal", "current_stage", "progress_display", "is_active", "started_at"]
    list_filter = ["is_active", "career_goal", "started_at"]
    search_fields = ["user__email", "career_goal__title"]
    readonly_fields = ["progress_percentage", "started_at"]

    actions = ["assign_next_stage", "deactivate_goals"]

    def progress_display(self, obj):
        pct = obj.progress_percentage or 0
        color = "#10B981" if pct >= 100 else "#3B82F6"
        return format_html(
            '<div style="width:80px;background:#e5e7eb;border-radius:4px;overflow:hidden;">'
            '<div style="width:{}%;background:{};height:16px;text-align:center;color:white;font-size:10px;line-height:16px;">{:.0f}%</div></div>',
            pct, color, pct,
        )
    progress_display.short_description = _("Progress")

    @action(description="Deactivate selected career goals")
    def deactivate_goals(self, request, queryset):
        count = queryset.update(is_active=False)
        self.message_user(request, f"{count} goals deactivated.")

    @action(description="Advance to next stage")
    def assign_next_stage(self, request, queryset):
        advanced = 0
        for ucg in queryset.filter(is_active=True):
            if ucg.current_stage:
                next_stage = RoadmapStage.objects.filter(
                    roadmap=ucg.current_stage.roadmap,
                    position__gt=ucg.current_stage.position
                ).order_by("position").first()
                if next_stage:
                    ucg.current_stage = next_stage
                    ucg.save(update_fields=["current_stage"])
                    advanced += 1
        self.message_user(request, f"{advanced} users advanced to next stage.")
