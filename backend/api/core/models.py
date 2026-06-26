from django.db import models
from solo.models import SingletonModel


class TimeStampedModel(models.Model):
    """
    Abstract model that adds created_at and updated_at fields
    """

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class AIConfiguration(SingletonModel):
    """
    Singleton model for AI-related configuration settings.
    Only one instance should exist in the database.
    """

    # OpenAI/AI Provider Settings
    ai_provider = models.CharField(
        max_length=50,
        default="openai",
        help_text="AI provider to use (openai, anthropic, etc.)",
    )
    api_key = models.CharField(
        max_length=255, blank=True, help_text="API key for the AI provider"
    )
    model_name = models.CharField(
        max_length=100, default="gpt-4", help_text="Model name to use for AI operations"
    )

    # AI Coach Settings
    max_tokens = models.IntegerField(
        default=2000, help_text="Maximum tokens for AI responses"
    )
    temperature = models.FloatField(
        default=0.7, help_text="Temperature for AI responses (0.0-2.0)"
    )
    enable_tutor = models.BooleanField(
        default=True, help_text="Enable AI tutor functionality"
    )
    enable_assessment = models.BooleanField(
        default=True, help_text="Enable AI assessment analysis"
    )
    enable_recommendations = models.BooleanField(
        default=True, help_text="Enable AI-powered recommendations"
    )

    # Rate Limiting for AI
    max_requests_per_hour = models.IntegerField(
        default=100, help_text="Maximum AI requests per user per hour"
    )
    max_requests_per_day = models.IntegerField(
        default=500, help_text="Maximum AI requests per user per day"
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "AI Configuration"
        verbose_name_plural = "AI Configuration"

    def __str__(self):
        return "AI Configuration"


class RateLimitConfiguration(SingletonModel):
    """
    Singleton model for rate limiting configuration settings.
    """

    # Global Rate Limits
    global_requests_per_minute = models.IntegerField(
        default=1000, help_text="Global requests per minute across all users"
    )
    global_requests_per_hour = models.IntegerField(
        default=10000, help_text="Global requests per hour across all users"
    )

    # Per-User Rate Limits
    user_requests_per_minute = models.IntegerField(
        default=60, help_text="Requests per minute per user"
    )
    user_requests_per_hour = models.IntegerField(
        default=500, help_text="Requests per hour per user"
    )
    user_requests_per_day = models.IntegerField(
        default=5000, help_text="Requests per day per user"
    )

    # API-Specific Rate Limits
    api_requests_per_minute = models.IntegerField(
        default=120, help_text="API requests per minute per user"
    )
    auth_requests_per_minute = models.IntegerField(
        default=10, help_text="Authentication requests per minute per IP"
    )

    # Burst Settings
    burst_size = models.IntegerField(
        default=20, help_text="Maximum burst size for rate limiting"
    )
    burst_window_seconds = models.IntegerField(
        default=10, help_text="Burst window in seconds"
    )

    # Enable/Disable
    rate_limiting_enabled = models.BooleanField(
        default=True, help_text="Enable rate limiting globally"
    )
    log_rate_limit_events = models.BooleanField(
        default=True, help_text="Log rate limit events for monitoring"
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Rate Limit Configuration"
        verbose_name_plural = "Rate Limit Configuration"

    def __str__(self):
        return "Rate Limit Configuration"


class EmailConfiguration(SingletonModel):
    """
    Singleton model for email configuration settings.
    """

    # Email Provider Settings
    email_provider = models.CharField(
        max_length=50,
        default="brevo",
        help_text="Email provider (brevo, sendgrid, mailgun, smtp)",
    )

    # Brevo/SendGrid Settings
    api_key = models.CharField(
        max_length=255, blank=True, help_text="API key for email provider"
    )
    sender_email = models.EmailField(
        default="noreply@example.com", help_text="Default sender email address"
    )
    sender_name = models.CharField(
        max_length=100, default="E-USAM", help_text="Default sender name"
    )

    # SMTP Fallback Settings
    smtp_host = models.CharField(
        max_length=255, blank=True, help_text="SMTP server hostname"
    )
    smtp_port = models.IntegerField(default=587, help_text="SMTP server port")
    smtp_username = models.CharField(
        max_length=255, blank=True, help_text="SMTP username"
    )
    smtp_password = models.CharField(
        max_length=255, blank=True, help_text="SMTP password"
    )
    smtp_use_tls = models.BooleanField(
        default=True, help_text="Use TLS for SMTP connection"
    )

    # Email Settings
    default_reply_to = models.EmailField(
        blank=True, help_text="Default reply-to email address"
    )

    # Feature Flags
    welcome_email_enabled = models.BooleanField(
        default=True, help_text="Send welcome email to new users"
    )
    password_reset_enabled = models.BooleanField(
        default=True, help_text="Enable password reset emails"
    )
    course_notifications_enabled = models.BooleanField(
        default=True, help_text="Send course-related notifications"
    )
    marketing_emails_enabled = models.BooleanField(
        default=False, help_text="Send marketing/promotional emails"
    )

    # Rate Limiting
    max_emails_per_hour = models.IntegerField(
        default=100, help_text="Maximum emails per hour per user"
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Email Configuration"
        verbose_name_plural = "Email Configuration"

    def __str__(self):
        return "Email Configuration"
