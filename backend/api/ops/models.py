"""P06 approvals (plan task 7). Thresholds are not enforced yet: see ADR-P06-007."""

import json

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

MAX_PAYLOAD_BYTES = 16 * 1024


def validate_payload_size(value):
    if len(json.dumps(value, default=str).encode("utf-8")) > MAX_PAYLOAD_BYTES:
        raise ValidationError("Approval payload is larger than 16 KB.")


class ApprovalRequest(models.Model):
    KIND_CHOICES = [
        ("export", "Export"),
        ("refund", "Refund"),
        ("role_escalation", "Role escalation"),
        ("other", "Other"),
        ("pricing", "Pricing"),
    ]
    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("approved", "Approved"),
        ("executed", "Executed"),
        ("rejected", "Rejected"),
        ("expired", "Expired"),
        ("cancelled", "Cancelled"),
    ]

    kind = models.CharField(max_length=20, choices=KIND_CHOICES)
    payload = models.JSONField(default=dict, blank=True, validators=[validate_payload_size])
    requested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="approval_requests"
    )
    reason = models.TextField()
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default="pending")
    decided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name="+"
    )
    decided_at = models.DateTimeField(null=True, blank=True)
    decision_note = models.TextField(blank=True, default="")
    expires_at = models.DateTimeField()
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        indexes = [models.Index(fields=["status", "kind"])]
        ordering = ["-created_at"]


class ApprovalPolicy(models.Model):
    kind = models.CharField(max_length=20, choices=ApprovalRequest.KIND_CHOICES, unique=True)
    required_approvals = models.PositiveSmallIntegerField(default=1)
    # Null on purpose: the owner has not given numbers. Nothing reads it yet.
    threshold = models.JSONField(null=True, blank=True)
    enabled = models.BooleanField(default=True)

    def clean(self):
        if self.required_approvals > 1:
            raise ValidationError("More than one approver is not built yet.")
