from django.contrib import admin
from unfold.admin import ModelAdmin
from .models import Notification, NotificationPreference, EmailLog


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
