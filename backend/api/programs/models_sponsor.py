"""P19-A9-T2 Sponsor and P19-A4-T6 SeatPool.

A sponsor holds contact details (PII): staff only, never in a learner or public answer.
A seat pool reserves seats of one cohort for a sponsor. It never charges anything.
seats_used is changed only with a conditional update (see sponsors.py).
"""
from django.conf import settings
from django.db import models
from django.db.models import F, Q
from django.core.exceptions import ValidationError
from django.utils import timezone
from urllib.parse import urlparse


def validate_https_logo(value):
    """A logo is shown on certificates and verify pages: https only (no http, ftp, data or javascript)."""
    parsed = urlparse(value or "")
    if parsed.scheme.lower() != "https" or not parsed.netloc:
        raise ValidationError("Enter an https URL.", code="https_only")


class Sponsor(models.Model):
    AGREEMENT_PROSPECT = "prospect"
    AGREEMENT_PENDING = "pending"
    AGREEMENT_SIGNED = "signed"
    AGREEMENT_ENDED = "ended"
    AGREEMENT_CHOICES = [
        (AGREEMENT_PROSPECT, "Prospect"),
        (AGREEMENT_PENDING, "Agreement pending"),
        (AGREEMENT_SIGNED, "Agreement signed"),
        (AGREEMENT_ENDED, "Agreement ended"),
    ]

    name = models.CharField(max_length=200, unique=True)
    name_ar = models.CharField(max_length=200, blank=True, default="")
    logo_url = models.URLField(max_length=500, blank=True, default="", validators=[validate_https_logo])
    # PII: staff only.
    contact_name = models.CharField(max_length=200, blank=True, default="")
    contact_email = models.EmailField(blank=True, default="")
    contact_phone = models.CharField(max_length=50, blank=True, default="")
    agreement_status = models.CharField(max_length=16, choices=AGREEMENT_CHOICES, default=AGREEMENT_PROSPECT, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name

    def public_data(self, lang="en"):
        """What a learner or a verify page may see: name, and the logo only when the agreement is signed. No contact."""
        signed = self.agreement_status == self.AGREEMENT_SIGNED
        name = self.name_ar if (lang or "").lower().startswith("ar") and self.name_ar else self.name
        return {"name": name, "logo_url": self.logo_url if signed else ""}


class SeatPool(models.Model):
    sponsor = models.ForeignKey(Sponsor, on_delete=models.PROTECT, related_name="seat_pools")
    cohort = models.ForeignKey("programs.Cohort", on_delete=models.PROTECT, related_name="seat_pools")
    seats = models.PositiveIntegerField()
    seats_used = models.PositiveIntegerField(default=0)
    # Optional: only people with this email domain (for example "acme.com") may take a seat.
    allowed_email_domain = models.CharField(max_length=100, blank=True, default="")
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["cohort_id", "id"]
        constraints = [
            models.CheckConstraint(name="programs_seatpool_used_le_seats", condition=Q(seats_used__lte=F("seats"))),
        ]

    def __str__(self):
        return f"pool {self.pk}: {self.seats_used}/{self.seats}"


class SeatAssignment(models.Model):
    STATUS_ACTIVE = "active"
    STATUS_RELEASED = "released"
    STATUS_CHOICES = [(STATUS_ACTIVE, "Active"), (STATUS_RELEASED, "Released")]

    pool = models.ForeignKey(SeatPool, on_delete=models.CASCADE, related_name="assignments")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="seat_assignments")
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=STATUS_ACTIVE, db_index=True)
    assigned_at = models.DateTimeField(default=timezone.now)
    released_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["pool_id", "id"]
        constraints = [
            models.UniqueConstraint(
                fields=["pool", "user"], condition=Q(status="active"), name="programs_seatassignment_active_uniq"
            ),
        ]

    def __str__(self):
        return f"{self.user_id} in pool {self.pool_id} ({self.status})"
