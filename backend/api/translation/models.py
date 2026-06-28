"""
Translation Pipeline Models - Track translation jobs and status.
"""

from django.db import models
from api.core.models import TimeStampedModel


class TranslationJob(TimeStampedModel):
    """Tracks translation requests and their status."""

    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("processing", "Processing"),
        ("completed", "Completed"),
        ("failed", "Failed"),
        ("review", "Needs Review"),
    ]

    CONTENT_TYPES = [
        ("course", "Course"),
        ("card", "Card"),
        ("module", "Module"),
        ("category", "Category"),
        ("bulk", "Bulk Translation"),
    ]

    # What to translate
    content_type = models.CharField(max_length=20, choices=CONTENT_TYPES)
    object_id = models.PositiveIntegerField(help_text="ID of the object to translate")
    source_language = models.CharField(max_length=5, default="en")
    target_language = models.CharField(max_length=5, default="ar")

    # Status
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending")
    error_message = models.TextField(blank=True)
    retry_count = models.PositiveIntegerField(default=0)
    max_retries = models.PositiveIntegerField(default=3)

    # Quality
    is_human_reviewed = models.BooleanField(default=False)
    confidence_score = models.FloatField(null=True, blank=True, help_text="AI confidence 0-1")
    flagged_for_review = models.BooleanField(default=False)

    # Metadata
    fields_translated = models.JSONField(default=list, help_text="List of field names translated")
    triggered_by = models.CharField(max_length=50, blank=True, help_text="auto/manual/bulk")

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["content_type", "object_id"]),
            models.Index(fields=["status"]),
        ]

    def __str__(self):
        return f"{self.content_type}:{self.object_id} ({self.status})"


class TranslationGlossary(models.Model):
    """Terminology glossary for consistent translations."""

    term_en = models.CharField(max_length=200, unique=True)
    term_ar = models.CharField(max_length=200)
    context = models.CharField(max_length=100, blank=True, help_text="e.g., 'programming', 'business'")
    notes = models.TextField(blank=True)

    class Meta:
        verbose_name_plural = "Translation Glossary"
        ordering = ["term_en"]

    def __str__(self):
        return f"{self.term_en} → {self.term_ar}"
