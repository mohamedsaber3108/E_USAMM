"""
Translation Pipeline Models - Track translation jobs and status.
"""

from django.db import models
from api.core.models import TimeStampedModel


AUTHORITY_TIER_CHOICES = [
    ("official", "Official / Peer-Reviewed"),
    ("professional", "Professional Organization"),
    ("secondary", "Established Secondary"),
    ("community", "Community / Unverified"),
]


RENDER_MODE_CHOICES = [
    ("arabic_only", "Arabic Only"),
    ("bilingual_parenthetical", "Bilingual Parenthetical"),
    ("english_technical", "English Technical"),
    ("transliteration", "Transliteration"),
]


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

    # Phase 1.1 — Terminology Engine extensions (additive, all nullable/blank)
    term_alternates_ar = models.JSONField(
        default=list, blank=True,
        help_text="Alternative Arabic forms, e.g. regional variants",
    )
    abbreviation_en = models.CharField(max_length=50, blank=True)
    abbreviation_ar = models.CharField(max_length=50, blank=True)
    definition = models.TextField(blank=True)
    domain = models.ForeignKey(
        "courses.Domain", on_delete=models.SET_NULL,
        null=True, blank=True, related_name="glossary_terms",
    )
    authority_tier = models.CharField(
        max_length=20, choices=AUTHORITY_TIER_CHOICES,
        blank=True, default="",
    )
    confidence = models.FloatField(
        null=True, blank=True,
        help_text="0.0–1.0 confidence in the term mapping",
    )
    version = models.PositiveIntegerField(default=1)
    last_reviewed = models.DateField(null=True, blank=True)
    render_mode = models.CharField(
        max_length=30, choices=RENDER_MODE_CHOICES,
        default="bilingual_parenthetical",
    )
    source_uri = models.URLField(
        blank=True,
        help_text="Source URI, e.g. UNESCO Thesaurus concept URL",
    )
    source_license = models.CharField(
        max_length=100, blank=True,
        help_text="License of the source, e.g. CC BY-SA 3.0 IGO",
    )

    class Meta:
        verbose_name_plural = "Translation Glossary"
        ordering = ["term_en"]

    def __str__(self):
        return f"{self.term_en} → {self.term_ar}"
