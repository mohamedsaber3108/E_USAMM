"""
Partner Rewards models — Cilantro voucher integration.

Item: D (Partner Rewards / Cilantro voucher)
Flag: PARTNER_REWARDS_ENABLED (default OFF)

This module provides the data model for partner reward vouchers.
Business logic (claim flow, abuse limits) will be added in a later phase.
"""
from django.db import models
from django.conf import settings
from api.core.models import TimeStampedModel


class PartnerReward(TimeStampedModel):
    """
    A reward voucher from a partner (e.g., Cilantro).
    
    When a user qualifies for a partner reward, a row is created here.
    The claim flow and validation logic will be added later.
    """
    
    STATUS_CHOICES = [
        ("pending", "Pending"),      # Created, not yet claimed
        ("claimed", "Claimed"),      # User has claimed the voucher
        ("expired", "Expired"),      # Voucher period ended
        ("cancelled", "Cancelled"),  # Admin cancelled
    ]
    
    PARTNER_CHOICES = [
        ("cilantro", "Cilantro"),
    ]
    
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="partner_rewards",
    )
    
    partner = models.CharField(
        max_length=50,
        choices=PARTNER_CHOICES,
        help_text="Partner providing the reward",
    )
    
    voucher_code = models.CharField(
        max_length=100,
        blank=True,
        help_text="Partner voucher code (filled on claim)",
    )
    
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="pending",
    )
    
    # Metadata for audit and abuse prevention
    qualifier_type = models.CharField(
        max_length=50,
        blank=True,
        help_text="How the user qualified (e.g., 'first_purchase')",
    )
    
    qualifier_id = models.PositiveIntegerField(
        blank=True,
        null=True,
        help_text="ID of the qualifying object (e.g., order_id)",
    )
    
    expires_at = models.DateTimeField(
        blank=True,
        null=True,
        help_text="When the voucher expires",
    )
    
    claimed_at = models.DateTimeField(
        blank=True,
        null=True,
        help_text="When the user claimed the voucher",
    )
    
    ip_address = models.GenericIPAddressField(
        blank=True,
        null=True,
        help_text="IP address at claim time (abuse prevention)",
    )
    
    notes = models.TextField(
        blank=True,
        help_text="Admin notes",
    )
    
    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user", "partner"]),
            models.Index(fields=["status"]),
            models.Index(fields=["expires_at"]),
        ]
    
    def __str__(self):
        return f"{self.partner} reward for {self.user_id} ({self.status})"


class PartnerRewardAudit(TimeStampedModel):
    """
    Audit log for partner reward actions.
    Records all claims, cancellations, and admin actions.
    """
    
    ACTION_CHOICES = [
        ("created", "Created"),
        ("claimed", "Claimed"),
        ("cancelled", "Cancelled"),
        ("expired", "Expired"),
        ("admin_updated", "Admin Updated"),
    ]
    
    reward = models.ForeignKey(
        PartnerReward,
        on_delete=models.CASCADE,
        related_name="audit_logs",
    )
    
    action = models.CharField(
        max_length=20,
        choices=ACTION_CHOICES,
    )
    
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="partner_reward_audit_actions",
    )
    
    details = models.JSONField(
        blank=True,
        default=dict,
        help_text="Additional details about the action",
    )
    
    class Meta:
        ordering = ["-created_at"]
    
    def __str__(self):
        return f"{self.action} on reward {self.reward_id}"
