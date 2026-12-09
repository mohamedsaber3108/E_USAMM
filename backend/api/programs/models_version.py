"""P19-A3-T1: program versions, with an items snapshot and a changelog.

A cohort is pinned to one published version (Cohort.version). A running cohort
only moves to a newer version through a ProgramVersionOffer that a super admin
approves. A published version is never edited and never deleted.
Imported at the bottom of models.py.
"""
from django.conf import settings
from django.db import models
from django.db.models import Q


class ProgramVersion(models.Model):
    STATUS_DRAFT = "draft"
    STATUS_PUBLISHED = "published"
    STATUS_RETIRED = "retired"
    STATUS_CHOICES = [
        (STATUS_DRAFT, "Draft"),
        (STATUS_PUBLISHED, "Published"),
        (STATUS_RETIRED, "Retired"),
    ]

    program = models.ForeignKey("programs.Program", on_delete=models.PROTECT, related_name="versions")
    number = models.PositiveIntegerField()
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default=STATUS_DRAFT, db_index=True)
    changelog_en = models.TextField(blank=True, default="")
    changelog_ar = models.TextField(blank=True, default="")
    # [{"order", "item_type", "course_id" | "simulation_template_id", "required", "is_capstone"}]
    items_snapshot = models.JSONField(default=list, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    published_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    published_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["program_id", "number"]
        constraints = [
            models.UniqueConstraint(fields=["program", "number"], name="programs_version_number_uniq"),
        ]

    def __str__(self):
        return f"{self.program_id} v{self.number} ({self.status})"


class ProgramVersionOffer(models.Model):
    """Offer of a newer version to a cohort that already runs. Needs a super admin decision."""

    STATUS_PENDING = "pending"
    STATUS_APPROVED = "approved"
    STATUS_DECLINED = "declined"
    STATUS_CHOICES = [
        (STATUS_PENDING, "Pending"),
        (STATUS_APPROVED, "Approved"),
        (STATUS_DECLINED, "Declined"),
    ]

    cohort = models.ForeignKey("programs.Cohort", on_delete=models.CASCADE, related_name="version_offers")
    version = models.ForeignKey(ProgramVersion, on_delete=models.PROTECT, related_name="offers")
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default=STATUS_PENDING, db_index=True)
    offered_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    decided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    decided_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-id"]
        constraints = [
            models.UniqueConstraint(
                fields=["cohort", "version"],
                condition=Q(status="pending"),
                name="programs_versionoffer_one_pending",
            ),
        ]

    def __str__(self):
        return f"offer {self.version_id} to cohort {self.cohort_id} ({self.status})"
