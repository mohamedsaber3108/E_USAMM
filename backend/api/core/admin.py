from django.contrib import admin
from solo.admin import SingletonModelAdmin
from .models import AIConfiguration, RateLimitConfiguration, EmailConfiguration


@admin.register(AIConfiguration)
class AIConfigurationAdmin(SingletonModelAdmin):
    """
    Admin interface for AI Configuration singleton model.
    """

    fieldsets = (
        (
            "AI Provider Settings",
            {
                "fields": ("ai_provider", "api_key", "model_name"),
                "description": "Configure the AI provider and authentication.",
            },
        ),
        (
            "AI Coach Settings",
            {
                "fields": (
                    "max_tokens",
                    "temperature",
                    "enable_tutor",
                    "enable_assessment",
                    "enable_recommendations",
                ),
                "description": "Configure AI Coach behavior and features.",
            },
        ),
        (
            "Rate Limiting",
            {
                "fields": ("max_requests_per_hour", "max_requests_per_day"),
                "description": "Set limits on AI requests to control costs.",
            },
        ),
    )

    list_display = (
        "__str__",
        "ai_provider",
        "model_name",
        "enable_tutor",
        "enable_assessment",
    )

    def has_delete_permission(self, request, obj=None):
        """Prevent deletion of the singleton instance."""
        return False


@admin.register(RateLimitConfiguration)
class RateLimitConfigurationAdmin(SingletonModelAdmin):
    """
    Admin interface for Rate Limit Configuration singleton model.
    """

    fieldsets = (
        (
            "Global Rate Limits",
            {
                "fields": ("global_requests_per_minute", "global_requests_per_hour"),
                "description": "System-wide rate limits across all users.",
            },
        ),
        (
            "Per-User Rate Limits",
            {
                "fields": (
                    "user_requests_per_minute",
                    "user_requests_per_hour",
                    "user_requests_per_day",
                ),
                "description": "Rate limits applied to individual users.",
            },
        ),
        (
            "API-Specific Rate Limits",
            {
                "fields": ("api_requests_per_minute", "auth_requests_per_minute"),
                "description": "Rate limits for specific API endpoints.",
            },
        ),
        (
            "Burst Settings",
            {
                "fields": ("burst_size", "burst_window_seconds"),
                "description": "Allow temporary bursts above rate limits.",
            },
        ),
        (
            "General Settings",
            {
                "fields": ("rate_limiting_enabled", "log_rate_limit_events"),
                "description": "Enable/disable rate limiting and logging.",
            },
        ),
    )

    list_display = (
        "__str__",
        "rate_limiting_enabled",
        "user_requests_per_minute",
        "user_requests_per_hour",
    )

    def has_delete_permission(self, request, obj=None):
        """Prevent deletion of the singleton instance."""
        return False


@admin.register(EmailConfiguration)
class EmailConfigurationAdmin(SingletonModelAdmin):
    """
    Admin interface for Email Configuration singleton model.
    """

    fieldsets = (
        (
            "Email Provider",
            {
                "fields": ("email_provider", "api_key", "sender_email", "sender_name"),
                "description": "Configure the email service provider.",
            },
        ),
        (
            "SMTP Fallback",
            {
                "fields": (
                    "smtp_host",
                    "smtp_port",
                    "smtp_username",
                    "smtp_password",
                    "smtp_use_tls",
                ),
                "description": "SMTP settings as fallback option.",
                "classes": ("collapse",),
            },
        ),
        (
            "Email Settings",
            {
                "fields": ("default_reply_to",),
                "description": "Additional email settings.",
            },
        ),
        (
            "Feature Flags",
            {
                "fields": (
                    "welcome_email_enabled",
                    "password_reset_enabled",
                    "course_notifications_enabled",
                    "marketing_emails_enabled",
                ),
                "description": "Enable/disable specific email types.",
            },
        ),
        (
            "Rate Limiting",
            {
                "fields": ("max_emails_per_hour",),
                "description": "Limit email sending rate.",
            },
        ),
    )

    list_display = (
        "__str__",
        "email_provider",
        "sender_email",
        "welcome_email_enabled",
        "password_reset_enabled",
    )

    def has_delete_permission(self, request, obj=None):
        """Prevent deletion of the singleton instance."""
        return False
