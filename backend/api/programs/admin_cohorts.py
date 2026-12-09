"""P19-A4: staff edit cohort signup mode and capacity in Django admin."""
from django.contrib import admin

from .models import Cohort, CohortSignup


@admin.register(Cohort)
class CohortAdmin(admin.ModelAdmin):
    list_display = ("name", "program", "status", "signup_mode", "capacity")
    list_filter = ("status", "signup_mode")
    raw_id_fields = ("program", "default_mailbox")


@admin.register(CohortSignup)
class CohortSignupAdmin(admin.ModelAdmin):
    list_display = ("cohort", "user", "status", "decided_by", "decided_at")
    list_filter = ("status",)
    raw_id_fields = ("cohort", "user", "decided_by")
    # Decisions go through the audited staff API, not this page.
    readonly_fields = ("status", "decided_by", "decided_at", "queued_at")

    def has_add_permission(self, request):
        return False
