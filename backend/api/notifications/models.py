"""
Notification Models - User notifications and preferences
"""

from django.db import models
from django.conf import settings


class Notification(models.Model):
    """User notification"""

    NOTIF_TYPES = [
        ("course", "Course Update"),
        ("achievement", "Achievement"),
        ("reminder", "Reminder"),
        ("system", "System"),
        ("social", "Social"),
        ("streak", "Streak Warning"),
        ("promotion", "Promotion"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications"
    )

    notif_type = models.CharField(max_length=20, choices=NOTIF_TYPES)
    title = models.CharField(max_length=200)
    title_ar = models.CharField(max_length=200, blank=True, verbose_name="Title (Arabic)")
    body = models.TextField()
    body_ar = models.TextField(blank=True, verbose_name="Body (Arabic)")

    # Action
    action_url = models.CharField(max_length=500, blank=True)
    action_text = models.CharField(max_length=50, blank=True)
    action_text_ar = models.CharField(max_length=50, blank=True, verbose_name="Action Text (Arabic)")

    # Related object
    related_type = models.CharField(max_length=50, blank=True)
    related_id = models.PositiveIntegerField(null=True, blank=True)

    # Status
    is_read = models.BooleanField(default=False)
    read_at = models.DateTimeField(null=True, blank=True)

    # Email status
    email_sent = models.BooleanField(default=False)
    email_sent_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user", "is_read"]),
            models.Index(fields=["user", "-created_at"]),
        ]
        verbose_name = "Notification"
        verbose_name_plural = "Notifications"

    def __str__(self):
        return f"{self.user.email} - {self.title}"


class NotificationPreference(models.Model):
    """User notification preferences"""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notification_preferences",
    )

    # Email preferences
    email_course_updates = models.BooleanField(default=True)
    email_achievements = models.BooleanField(default=True)
    email_reminders = models.BooleanField(default=True)
    email_streak_warnings = models.BooleanField(default=True)
    email_promotions = models.BooleanField(default=False)
    email_newsletter = models.BooleanField(default=False)

    # Push preferences
    push_enabled = models.BooleanField(default=True)
    push_course_updates = models.BooleanField(default=True)
    push_achievements = models.BooleanField(default=True)
    push_reminders = models.BooleanField(default=True)
    push_streak_warnings = models.BooleanField(default=True)

    # Quiet hours (no notifications)
    quiet_hours_start = models.TimeField(null=True, blank=True)
    quiet_hours_end = models.TimeField(null=True, blank=True)

    # Digest settings
    digest_enabled = models.BooleanField(default=False)
    digest_frequency = models.CharField(
        max_length=20,
        choices=[
            ("daily", "Daily"),
            ("weekly", "Weekly"),
        ],
        default="daily",
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Notification Preference"
        verbose_name_plural = "Notification Preferences"

    def __str__(self):
        return f"Preferences for {self.user.email}"


class OutboxEmail(models.Model):
    """P20-A3/A5: every engagement email is stored here first, then released by its send mode."""

    MODE_CHOICES = [
        ("off", "Off"),
        ("draft", "Draft"),
        ("approve_each", "Approve each"),
        ("approve_batch", "Approve batch"),
        ("auto", "Auto"),
    ]
    STATUS_CHOICES = [
        ("draft", "Draft"),
        ("pending_approval", "Pending approval"),
        ("queued", "Queued"),
        ("sending", "Sending"),
        ("sent", "Sent"),
        ("failed", "Failed"),
        ("blocked", "Blocked"),
        ("suppressed", "Suppressed"),
        ("cancelled", "Cancelled"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="outbox_emails"
    )
    category = models.CharField(max_length=40)
    subject = models.CharField(max_length=200)
    html_content = models.TextField(blank=True)
    text_content = models.TextField(blank=True)
    mode = models.CharField(max_length=14, choices=MODE_CHOICES)
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default="draft")
    idempotency_key = models.CharField(max_length=120, unique=True)
    approval = models.ForeignKey(
        "ops.ApprovalRequest",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="outbox_emails",
    )
    sent_at = models.DateTimeField(null=True, blank=True)
    error_message = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["status", "mode"])]

    def __str__(self):
        return f"{self.category} #{self.pk} ({self.status})"


class EmailLog(models.Model):
    """Log of sent emails"""

    EMAIL_TYPES = [
        ("notification", "Notification"),
        ("digest", "Digest"),
        ("promotional", "Promotional"),
        ("transactional", "Transactional"),
        ("reengagement", "Re-engagement"),
    ]

    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("sent", "Sent"),
        ("delivered", "Delivered"),
        ("opened", "Opened"),
        ("clicked", "Clicked"),
        ("bounced", "Bounced"),
        ("failed", "Failed"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="email_logs",
    )

    email_type = models.CharField(max_length=20, choices=EMAIL_TYPES)
    subject = models.CharField(max_length=200)
    recipient_email = models.EmailField()

    # Content reference
    template_id = models.CharField(max_length=100, blank=True)

    # Status tracking
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending")
    provider_id = models.CharField(
        max_length=200, blank=True, help_text="External provider message ID"
    )

    # Timestamps
    sent_at = models.DateTimeField(null=True, blank=True)
    delivered_at = models.DateTimeField(null=True, blank=True)
    opened_at = models.DateTimeField(null=True, blank=True)
    clicked_at = models.DateTimeField(null=True, blank=True)

    # Error tracking
    error_message = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Email Log"
        verbose_name_plural = "Email Logs"

    def __str__(self):
        return f"{self.recipient_email} - {self.subject} ({self.status})"
