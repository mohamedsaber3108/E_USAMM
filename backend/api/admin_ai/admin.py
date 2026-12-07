"""
Admin AI Chat - appears in Django admin sidebar
"""
# This file registers the admin_ai app so it appears in Django admin sidebar.
# The actual AI Chat interface is at /api/v1/admin/dashboard/
from django.contrib import admin

from .models import AgentPlan, AgentToolCall


class _ReadOnlyAdmin(admin.ModelAdmin):
    """List and view only. No add, change or delete."""

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(AgentPlan)
class AgentPlanAdmin(_ReadOnlyAdmin):
    list_display = ("id", "admin", "page", "status", "created_at")
    list_filter = ("status",)


@admin.register(AgentToolCall)
class AgentToolCallAdmin(_ReadOnlyAdmin):
    list_display = ("plan", "tool", "status", "created_at")
    list_filter = ("status",)
