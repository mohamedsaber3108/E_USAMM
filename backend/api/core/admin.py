"""
Admin configuration for the core app.
"""

from django.contrib import admin
from django.utils import timezone
from .models import GmailAccount


@admin.register(GmailAccount)
class GmailAccountAdmin(admin.ModelAdmin):
    """
    Admin interface for managing Gmail OAuth2 accounts.
    """

    list_display = (
        "name",
        "email",
        "is_active",
        "is_primary",
        "sent_today",
        "daily_send_limit",
        "last_used",
    )
    list_filter = ("is_active", "is_primary")
    search_fields = ("name", "email")
    readonly_fields = ("sent_today", "last_sent_date", "last_used", "created_at", "updated_at")
    
    fieldsets = (
        ("Account Information", {
            "fields": ("name", "email", "credentials_file", "notes")
        }),
        ("Status", {
            "fields": ("is_active", "is_primary")
        }),
        ("Send Limits", {
            "fields": ("daily_send_limit", "sent_today", "last_sent_date")
        }),
        ("Timestamps", {
            "fields": ("last_used", "created_at", "updated_at"),
            "classes": ("collapse",)
        }),
    )

    actions = ["activate_accounts", "deactivate_accounts", "reset_daily_counters", "set_as_primary"]

    def activate_accounts(self, request, queryset):
        """Activate selected accounts."""
        count = queryset.update(is_active=True)
        self.message_user(request, f"{count} account(s) activated.")
    activate_accounts.short_description = "Activate selected accounts"

    def deactivate_accounts(self, request, queryset):
        """Deactivate selected accounts."""
        count = queryset.update(is_active=False)
        self.message_user(request, f"{count} account(s) deactivated.")
    deactivate_accounts.short_description = "Deactivate selected accounts"

    def reset_daily_counters(self, request, queryset):
        """Reset daily sent counters for selected accounts."""
        today = timezone.now().date()
        count = queryset.update(sent_today=0, last_sent_date=today)
        self.message_user(request, f"Reset counters for {count} account(s).")
    reset_daily_counters.short_description = "Reset daily counters"

    def set_as_primary(self, request, queryset):
        """Set selected account as primary (only one can be primary)."""
        if queryset.count() > 1:
            self.message_user(request, "Please select only one account to set as primary.", level="ERROR")
            return
        
        # Unset primary on all accounts
        GmailAccount.objects.update(is_primary=False)
        # Set primary on selected
        account = queryset.first()
        if account:
            account.is_primary = True
            account.save()
            self.message_user(request, f"{account.name} is now the primary account.")
    set_as_primary.short_description = "Set as primary account"