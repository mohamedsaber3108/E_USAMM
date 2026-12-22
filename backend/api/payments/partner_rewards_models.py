"""
Partner Rewards models — Cilantro voucher integration.

Item: D (Partner Rewards / Cilantro voucher)
Flag: PARTNER_REWARDS_ENABLED (default OFF)
"""
from django.db import models
from django.conf import settings


class PartnerReward(models.Model):
    """
    A reward voucher from a partner (e.g., Cilantro).
    """
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("claimed", "Claimed"),
        ("expired", "Expired"),
        ("cancelled", "Cancelled"),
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
            models.Index(fields=["user", "partner"], name="payments_pr_user_partner_idx"),
            models.Index(fields=["status"], name="payments_pr_status_idx"),
            models.Index(fields=["expires_at"], name="payments_pr_expires_idx"),
        ]
    
    def __str__(self):
        return f"{self.partner} reward for {self.user_id} ({self.status})"


class PartnerVoucherCode(models.Model):
    """
    One code from the partner's pool. Staff load codes; a claim attaches one to a
    reward. The OneToOne link means a code can never reach two rewards.
    """
    created_at = models.DateTimeField(auto_now_add=True)

    partner = models.CharField(max_length=50, choices=PartnerReward.PARTNER_CHOICES)
    code = models.CharField(max_length=100)
    reward = models.OneToOneField(
        PartnerReward,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="pool_code",
    )

    class Meta:
        ordering = ["id"]
        constraints = [
            models.UniqueConstraint(fields=["partner", "code"], name="payments_pvc_partner_code_uniq"),
        ]

    def __str__(self):
        return f"{self.partner} code #{self.pk}"


class PartnerRewardAudit(models.Model):
    """
    Audit log for partner reward actions.
    """
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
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
