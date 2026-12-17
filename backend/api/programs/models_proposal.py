"""B8a: sponsor proposal (A11-T2, T3). One migration, programs 0021.

A proposal is text for a sponsor, written by a person or drafted by the AI. It is always a
draft until a person approves it. Nothing here sends mail or publishes anything.
Imported at the bottom of models.py.
"""
from django.conf import settings
from django.db import models


class SponsorProposal(models.Model):
    STATUS_GENERATING = "generating"  # reservation row held while the AI call runs
    STATUS_DRAFT = "draft"
    STATUS_APPROVED = "approved"
    STATUS_REJECTED = "rejected"
    STATUS_CHOICES = [
        (STATUS_GENERATING, "Generating"),
        (STATUS_DRAFT, "Draft"),
        (STATUS_APPROVED, "Approved"),
        (STATUS_REJECTED, "Rejected"),
    ]

    sponsor = models.ForeignKey("programs.Sponsor", on_delete=models.CASCADE, related_name="proposals")
    program = models.ForeignKey(
        "programs.Program", null=True, blank=True, on_delete=models.SET_NULL, related_name="sponsor_proposals"
    )
    title = models.CharField(max_length=200)
    body_en = models.TextField(blank=True, default="")
    body_ar = models.TextField(blank=True, default="")
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default=STATUS_DRAFT, db_index=True)
    ai_generated = models.BooleanField(default=False)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-id"]

    def __str__(self):
        return f"proposal {self.pk} ({self.status})"
