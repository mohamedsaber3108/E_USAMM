from django.contrib import admin
from unfold.admin import ModelAdmin
from .models import WorkspaceSession, CourseTemplate


@admin.register(CourseTemplate)
class CourseTemplateAdmin(ModelAdmin):
    list_display = ["name", "category_type", "is_active"]
    list_filter = ["category_type", "is_active"]
    search_fields = ["name"]


@admin.register(WorkspaceSession)
class WorkspaceSessionAdmin(ModelAdmin):
    list_display = ["user", "card", "course", "attempts", "best_score", "updated_at"]
    list_filter = ["course", "attempts"]
    search_fields = ["user__email", "card__title"]
    readonly_fields = ["messages", "context_snapshot"]
    raw_id_fields = ["user", "card", "course"]
