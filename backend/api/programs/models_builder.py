"""B1a: program builder models (one migration, programs 0020).

Only the job (brief) and the outline have logic in B1a. The per-session job (B1b),
price band and cost log (B1c) are models only for now. Everything the AI writes is a
draft. A human moves a row out of draft; nothing here publishes by itself.
Imported at the bottom of models.py.
"""
from django.conf import settings
from django.db import models


class BuilderJob(models.Model):
    """One builder run: the admin's brief."""

    STATUS_DRAFT = "draft"
    STATUS_CHOICES = [(STATUS_DRAFT, "Draft")]

    program = models.ForeignKey(
        "programs.Program", null=True, blank=True, on_delete=models.SET_NULL, related_name="builder_jobs"
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    title = models.CharField(max_length=200)
    # {"audience", "goal", "level", "session_count", "language"}
    brief = models.JSONField(default=dict, blank=True)
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default=STATUS_DRAFT, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-id"]

    def __str__(self):
        return f"builder job {self.pk} ({self.status})"


class BuilderOutline(models.Model):
    """AI outline for a job. Always starts as draft; a person approves or rejects it later."""

    # "generating" is the reservation row held while the AI call runs (released on failure).
    STATUS_GENERATING = "generating"
    STATUS_DRAFT = "draft"
    STATUS_APPROVED = "approved"
    STATUS_REJECTED = "rejected"
    STATUS_CHOICES = [
        (STATUS_GENERATING, "Generating"),
        (STATUS_DRAFT, "Draft"),
        (STATUS_APPROVED, "Approved"),
        (STATUS_REJECTED, "Rejected"),
    ]

    job = models.ForeignKey(BuilderJob, on_delete=models.CASCADE, related_name="outlines")
    number = models.PositiveIntegerField()
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default=STATUS_DRAFT, db_index=True)
    # [{"order", "title_en", "title_ar", "objectives": [str]}]
    sessions = models.JSONField(default=list, blank=True)
    requested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["job_id", "number"]
        constraints = [
            models.UniqueConstraint(fields=["job", "number"], name="programs_builderoutline_number_uniq"),
        ]


class BuilderSessionJob(models.Model):
    """B1b: one lecture deck job per outline session. Model only in B1a."""

    STATUS_QUEUED = "queued"
    STATUS_DRAFT = "draft"
    STATUS_NEEDS_FIX = "needs_fix"
    STATUS_FAILED = "failed"
    STATUS_CHOICES = [
        (STATUS_QUEUED, "Queued"),
        (STATUS_DRAFT, "Draft"),
        (STATUS_NEEDS_FIX, "Needs fix"),
        (STATUS_FAILED, "Failed"),
    ]

    outline = models.ForeignKey(BuilderOutline, on_delete=models.CASCADE, related_name="session_jobs")
    session_order = models.PositiveIntegerField()
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default=STATUS_QUEUED, db_index=True)
    issues = models.JSONField(default=list, blank=True)
    result = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["outline_id", "session_order"]
        constraints = [
            models.UniqueConstraint(fields=["outline", "session_order"], name="programs_builderses_order_uniq"),
        ]


class BuilderPriceBand(models.Model):
    """B1c: AI price band suggestion. The admin decides; the number is never set automatically."""

    STATUS_SUGGESTED = "suggested"
    STATUS_DECIDED = "decided"
    STATUS_CHOICES = [(STATUS_SUGGESTED, "Suggested"), (STATUS_DECIDED, "Decided")]

    job = models.ForeignKey(BuilderJob, on_delete=models.CASCADE, related_name="price_bands")
    low = models.DecimalField(max_digits=10, decimal_places=2)
    high = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=3, default="USD")
    rationale = models.TextField(blank=True, default="")
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default=STATUS_SUGGESTED)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["job_id", "-id"]


class BuilderCostLog(models.Model):
    """B1c: tokens and USD per generation step of a job."""

    job = models.ForeignKey(BuilderJob, on_delete=models.CASCADE, related_name="cost_logs")
    step = models.CharField(max_length=40)
    tokens_in = models.PositiveIntegerField(default=0)
    tokens_out = models.PositiveIntegerField(default=0)
    usd = models.DecimalField(max_digits=10, decimal_places=4, default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["job_id", "id"]
