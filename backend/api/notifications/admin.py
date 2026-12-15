from django.contrib import admin
from unfold.admin import ModelAdmin
from .models import Notification, NotificationPreference, EmailLog
from .models_campaign import Campaign, CampaignRecipient, CampaignSchedule


@admin.register(Notification)
class NotificationAdmin(ModelAdmin):
    list_display = [
        "user",
        "notif_type",
        "title",
        "is_read",
        "email_sent",
        "created_at",
    ]
    list_filter = ["notif_type", "is_read", "email_sent", "created_at"]
    search_fields = ["user__email", "title", "body"]
    date_hierarchy = "created_at"


@admin.register(NotificationPreference)
class NotificationPreferenceAdmin(ModelAdmin):
    list_display = [
        "user",
        "email_course_updates",
        "email_achievements",
        "push_enabled",
        "digest_enabled",
    ]
    list_filter = ["email_course_updates", "push_enabled", "digest_enabled"]
    search_fields = ["user__email"]


class ReadOnlyAdmin(ModelAdmin):
    """C4a: campaign rows are viewed here only. Writes go through the C4c API."""

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Campaign)
class CampaignAdmin(ReadOnlyAdmin):
    list_display = ["id", "name", "status", "send_mode", "created_at"]
    list_filter = ["status", "send_mode"]


@admin.register(CampaignRecipient)
class CampaignRecipientAdmin(ReadOnlyAdmin):
    # No email or token hash is shown.
    list_display = ["id", "campaign", "status", "sent_at"]
    list_filter = ["status"]
    exclude = ["unsubscribe_token_hash"]


@admin.register(CampaignSchedule)
class CampaignScheduleAdmin(ReadOnlyAdmin):
    list_display = ["id", "campaign", "send_at", "timezone"]


@admin.register(EmailLog)
class EmailLogAdmin(ModelAdmin):
    list_display = [
        "recipient_email",
        "email_type",
        "subject",
        "status",
        "sent_at",
        "opened_at",
    ]
    list_filter = ["email_type", "status", "sent_at"]
    search_fields = ["recipient_email", "subject"]
    date_hierarchy = "sent_at"
