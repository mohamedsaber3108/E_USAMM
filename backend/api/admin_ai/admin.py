"""
Admin AI Chat - appears in Django admin sidebar
"""
# This file registers the admin_ai app so it appears in Django admin sidebar.
# The actual AI Chat interface is at /api/v1/admin/dashboard/
from django.contrib import admin

from .models import AgentPlan, AgentStepApproval, AgentToolCall, AIProviderCredential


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
    list_display = ("id", "admin", "page", "status", "autonomy", "expires_at", "created_at")
    list_filter = ("status", "autonomy")


@admin.register(AgentStepApproval)
class AgentStepApprovalAdmin(_ReadOnlyAdmin):
    list_display = ("plan", "step_index", "approver", "high_risk", "voided_at", "created_at")
    list_filter = ("high_risk",)


@admin.register(AIProviderCredential)
class AIProviderCredentialAdmin(_ReadOnlyAdmin):
    """P18-S2-T27. Metadata only. The secret column is never shown or edited here.

    Credentials are added through /admin/ai-control, which encrypts them and writes an audit row.
    """

    list_display = ("provider", "label", "region", "fingerprint", "version", "is_active", "last_test_ok")
    list_filter = ("provider", "is_active")
    exclude = ("encrypted_secret",)


@admin.register(AgentToolCall)
class AgentToolCallAdmin(_ReadOnlyAdmin):
    list_display = ("plan", "tool", "status", "created_at")
    list_filter = ("status",)
