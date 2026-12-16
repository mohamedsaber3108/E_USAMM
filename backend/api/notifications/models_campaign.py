"""P20 A3-T6 (C4a): manual campaign models. Data only.

No send logic here (C4b) and no views (C4c). The campaign flag stays OFF; it is
registered elsewhere (REG-1).
"""

import hashlib
import secrets

from django.conf import settings
from django.db import models


class InvalidCampaignTransition(ValueError):
    pass


class Campaign(models.Model):
    """One manual campaign: segment, template, mailbox, send mode, status."""

    MODE_CHOICES = [
        ("draft", "Draft"),
        ("approve_each", "Approve each"),
        ("approve_batch", "Approve batch"),
        ("auto", "Auto"),
    ]
    STATUS_CHOICES = [
        ("draft", "Draft"),
        ("pending_approval", "Pending approval"),
        ("approved", "Approved"),
        ("scheduled", "Scheduled"),
        ("sending", "Sending"),
        ("paused", "Paused"),
        ("completed", "Completed"),
        ("cancelled", "Cancelled"),
        ("failed", "Failed"),
    ]
    # Allowed moves. completed, cancelled and failed are final.
    TRANSITIONS = {
        "draft": {"pending_approval", "approved", "cancelled"},
        "pending_approval": {"approved", "draft", "cancelled"},
        "approved": {"scheduled", "sending", "cancelled"},
        "scheduled": {"sending", "paused", "cancelled"},
        "sending": {"paused", "completed", "failed", "cancelled"},
        "paused": {"sending", "cancelled"},
        "completed": set(),
        "cancelled": set(),
        "failed": set(),
    }

    name = models.CharField(max_length=120)
    segment = models.ForeignKey(
        "analytics.Segment", null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    template_key = models.CharField(max_length=60)
    category = models.CharField(max_length=40, default="marketing")
    mailbox = models.ForeignKey(
        "core.GmailAccount", null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    send_mode = models.CharField(max_length=14, choices=MODE_CHOICES, default="draft")
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default="draft")
    approval = models.ForeignKey(
        "ops.ApprovalRequest", null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    started_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["status"])]

    def __str__(self):
        return f"campaign #{self.pk} ({self.status})"

    def can_transition_to(self, new_status):
        return new_status in self.TRANSITIONS.get(self.status, set())

    def transition_to(self, new_status):
        """Move to new_status or raise InvalidCampaignTransition. Does not save."""
        if not self.can_transition_to(new_status):
            raise InvalidCampaignTransition(f"{self.status} -> {new_status}")
        self.status = new_status


class CampaignRecipient(models.Model):
    """One learner in one campaign. Unsubscribe token is stored hashed only."""

    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("queued", "Queued"),
        ("sent", "Sent"),
        ("failed", "Failed"),
        ("suppressed", "Suppressed"),
        ("skipped", "Skipped"),
        ("unsubscribed", "Unsubscribed"),
    ]

    campaign = models.ForeignKey(Campaign, on_delete=models.CASCADE, related_name="recipients")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="campaign_recipients"
    )
    status = models.CharField(max_length=14, choices=STATUS_CHOICES, default="pending")
    idempotency_key = models.CharField(max_length=120, unique=True)
    outbox = models.ForeignKey(
        "notifications.OutboxEmail", null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    unsubscribe_token_hash = models.CharField(max_length=64, blank=True, db_index=True)
    error_message = models.CharField(max_length=200, blank=True)
    sent_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["id"]
        constraints = [
            models.UniqueConstraint(fields=["campaign", "user"], name="uniq_campaign_recipient_user")
        ]
        indexes = [models.Index(fields=["campaign", "status"])]

    def __str__(self):
        return f"recipient #{self.pk} of campaign #{self.campaign_id} ({self.status})"

    @staticmethod
    def hash_token(raw):
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    def issue_unsubscribe_token(self):
        """Set a new token hash and return the raw token once. Does not save."""
        raw = secrets.token_urlsafe(32)
        self.unsubscribe_token_hash = self.hash_token(raw)
        return raw

    def matches_unsubscribe_token(self, raw):
        if not raw or not self.unsubscribe_token_hash:
            return False
        return secrets.compare_digest(self.unsubscribe_token_hash, self.hash_token(raw))


class CampaignSchedule(models.Model):
    """When a campaign may send: start time and quiet hours (local to timezone)."""

    campaign = models.OneToOneField(Campaign, on_delete=models.CASCADE, related_name="schedule")
    send_at = models.DateTimeField(null=True, blank=True)  # null means send now
    timezone = models.CharField(max_length=40, default="Africa/Cairo")
    quiet_hours_enabled = models.BooleanField(default=True)
    quiet_start = models.TimeField(null=True, blank=True)
    quiet_end = models.TimeField(null=True, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"schedule of campaign #{self.campaign_id}"
