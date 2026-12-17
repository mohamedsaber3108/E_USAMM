"""
Knowledge & Source Library Models

Provides the foundation for evidence-based content:
- KnowledgeSource: Books, papers, URLs, experts, standards
- SourceCollection: Grouped sources by domain/topic
- SourceTag: Flexible tagging for discovery
- ContentCitation: Links any content (Card, Lesson, Course) to sources
- QualityStandard: Per-domain configurable quality rules
- GenerationAudit: Audit trail for AI-generated content
- PromptVersion: Versioned prompts for reproducibility
"""

from django.db import models, transaction
from django.utils import timezone
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from api.core.models import TimeStampedModel
from api.users.models import User


AUTHORITY_TIER_CHOICES = [
    ("official", "Official / Peer-Reviewed"),
    ("professional", "Professional Organization"),
    ("secondary", "Established Secondary"),
    ("community", "Community / Unverified"),
]

RECENCY_DECAY_CHOICES = [
    ("slow", "Slow — CS fundamentals, mathematics, established theory"),
    ("moderate", "Moderate — general industry practice, established frameworks"),
    ("fast", "Fast — marketing tactics, specific tools/platforms, trending tech"),
]

MODIFIER_TYPE_CHOICES = [
    ("corroboration_bonus", "Corroboration Bonus"),
    ("conflict_of_interest_penalty", "Conflict-of-Interest Penalty"),
    ("practitioner_validation_bonus", "Practitioner Validation Bonus"),
    ("recency_penalty", "Recency Penalty"),
    ("methodology_bonus", "Methodology Quality Bonus"),
]


ALLOWED_USE_METADATA_ONLY = "metadata_only"
ALLOWED_USE_CHOICES = [
    (ALLOWED_USE_METADATA_ONLY, "Metadata only (never ingested)"),
    ("grounding_only", "Grounding only (original writing, no copying)"),
    ("quote_with_attribution", "Short quotes with attribution"),
    ("redistributable", "Redistributable"),
]

VISIBILITY_CHOICES = [
    ("internal", "Internal"),
    ("citable", "Citable as a reference"),
    ("public", "Public"),
]


class RightsError(Exception):
    """Raised when a source may not be ingested (metadata_only or unreviewed)."""


TITLE_MAX = 300
HEADING_PATH_MAX = 500


def ingestion_allowed(source):
    """True only when the source may be cut into chunks (ADR-P15-003 rules 1-2).

    metadata_only never; every other level needs an admin review stamp.
    A revoked source is not allowed until it is reviewed again.
    """
    if source is None or source.allowed_use == ALLOWED_USE_METADATA_ONLY:
        return False
    if source.allowed_use not in dict(ALLOWED_USE_CHOICES):
        return False
    if source.ingestion_revoked_at is not None:
        return False
    return source.rights_reviewed_at is not None


class SourceTag(TimeStampedModel):
    """Flexible tags for organizing and discovering sources."""

    name = models.CharField(max_length=100, unique=True)
    name_ar = models.CharField(max_length=100, blank=True)
    slug = models.SlugField(unique=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "Source Tag"
        verbose_name_plural = "Source Tags"

    def __str__(self):
        return self.name


class SourceCollection(TimeStampedModel):
    """Groups of sources organized by domain or topic."""

    title = models.CharField(max_length=200)
    title_ar = models.CharField(max_length=200, blank=True)
    description = models.TextField(blank=True)
    description_ar = models.TextField(blank=True)
    slug = models.SlugField(unique=True)

    domain = models.ForeignKey(
        "courses.Domain",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="source_collections",
    )

    is_active = models.BooleanField(default=True)
    created_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True
    )

    class Meta:
        ordering = ["title"]
        verbose_name = "Source Collection"
        verbose_name_plural = "Source Collections"

    def __str__(self):
        return self.title

    @property
    def source_count(self):
        return self.sources.count()


class KnowledgeSource(TimeStampedModel):
    """
    A reference source for content generation and citation.
    Can be a book, paper, URL, expert opinion, industry standard, etc.
    """

    SOURCE_TYPES = [
        ("book", "Book"),
        ("paper", "Academic Paper"),
        ("article", "Article"),
        ("url", "Web Resource"),
        ("video", "Video"),
        ("standard", "Industry Standard"),
        ("expert", "Expert Opinion"),
        ("course", "External Course"),
        ("documentation", "Documentation"),
        ("dataset", "Dataset"),
    ]

    CREDIBILITY_LEVELS = [
        (1, "Low - Unverified"),
        (2, "Medium - Community Accepted"),
        (3, "High - Peer Reviewed"),
        (4, "Very High - Authoritative Standard"),
        (5, "Definitive - Primary Source"),
    ]

    title = models.CharField(max_length=300)
    title_ar = models.CharField(max_length=300, blank=True)

    source_type = models.CharField(max_length=20, choices=SOURCE_TYPES, default="article")
    credibility = models.PositiveSmallIntegerField(
        choices=CREDIBILITY_LEVELS, default=2
    )

    authors = models.CharField(
        max_length=500, blank=True, help_text="Comma-separated author names"
    )
    publisher = models.CharField(max_length=200, blank=True)
    publication_date = models.DateField(null=True, blank=True)
    isbn_doi = models.CharField(
        max_length=100, blank=True, verbose_name="ISBN/DOI",
        help_text="ISBN for books, DOI for papers"
    )

    url = models.URLField(max_length=500, blank=True)

    # Content licensing (additive, blank by default). Tracks the terms under
    # which this source's material may be reused/cited so downstream
    # generation and attribution can respect licensing compliance.
    license = models.CharField(
        max_length=100, blank=True, default="",
        help_text=(
            "License / reuse terms of the source, e.g. 'CC-BY-4.0', "
            "'CC-BY-SA-4.0', 'Public Domain', 'All Rights Reserved', "
            "'Fair Use', or a custom term. Empty = unspecified."
        ),
    )

    description = models.TextField(blank=True)
    description_ar = models.TextField(blank=True)

    key_topics = models.JSONField(
        default=list, blank=True,
        help_text="List of key topics covered by this source"
    )
    language = models.CharField(max_length=10, default="en")

    collection = models.ForeignKey(
        SourceCollection,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="sources",
    )
    tags = models.ManyToManyField(SourceTag, blank=True, related_name="sources")

    is_active = models.BooleanField(default=True)
    added_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True
    )

    # Phase 1.2 — Source Authority (additive, all nullable/blank)
    authority_tier = models.CharField(
        max_length=20, choices=AUTHORITY_TIER_CHOICES,
        blank=True, default="",
        help_text="Categorical authority level — one input among several, not the whole score",
    )
    recency_decay_domain = models.CharField(
        max_length=20, choices=RECENCY_DECAY_CHOICES,
        blank=True, default="",
        help_text="How fast this source's claims perish — domain-dependent",
    )

    # P15 rights model (ADR-P15-003). Additive. Safest values by default:
    # nothing is ingested until an admin reviews rights.
    allowed_use = models.CharField(
        max_length=30, choices=ALLOWED_USE_CHOICES,
        default=ALLOWED_USE_METADATA_ONLY,
        help_text="Machine rule for reuse. metadata_only = never ingested.",
    )
    visibility = models.CharField(
        max_length=20, choices=VISIBILITY_CHOICES, default="internal",
        help_text="What learners may see. internal = nothing.",
    )
    license_url = models.URLField(max_length=500, blank=True, default="")
    rights_note = models.TextField(blank=True, default="")
    vendor = models.CharField(max_length=100, blank=True, default="")
    doc_version = models.CharField(max_length=50, blank=True, default="")
    rights_reviewed_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="+",
    )
    rights_reviewed_at = models.DateTimeField(null=True, blank=True)
    ingestion_revoked_at = models.DateTimeField(
        null=True, blank=True,
        help_text="Set when allowed_use changes. Stored text is switched off, not deleted.",
    )
    # P15-S2-T01 URL fetch state. Written by services/kb_fetch.py only (queryset update).
    last_fetched_at = models.DateTimeField(
        null=True, blank=True, verbose_name="Last fetched at / آخر جلب",
        help_text="Last time the page was fetched or confirmed unchanged. Sets the re-fetch interval.",
    )
    fetch_etag = models.CharField(max_length=300, blank=True, default="")
    fetch_last_modified = models.CharField(max_length=100, blank=True, default="")
    last_fetch_error = models.CharField(
        max_length=100, blank=True, default="",
        verbose_name="Last fetch error / آخر خطأ في الجلب",
        help_text="Short code of the last refused or failed fetch. Empty after a good fetch.",
    )
    last_fetch_error_at = models.DateTimeField(
        null=True, blank=True, verbose_name="Last fetch error at / وقت آخر خطأ",
    )

    class Meta:
        ordering = ["-credibility", "title"]
        verbose_name = "Knowledge Source"
        verbose_name_plural = "Knowledge Sources"

    def __str__(self):
        return f"[{self.get_source_type_display()}] {self.title}"

    def save(self, *args, **kwargs):
        """Changing allowed_use clears the review stamp and switches off stored text."""
        revoked = False
        if self.pk:
            old = (
                KnowledgeSource.objects.filter(pk=self.pk)
                .values_list("allowed_use", flat=True).first()
            )
            if old is not None and old != self.allowed_use:
                self.rights_reviewed_by = None
                self.rights_reviewed_at = None
                self.ingestion_revoked_at = timezone.now()
                revoked = True
                fields = kwargs.get("update_fields")
                if fields is not None:
                    kwargs["update_fields"] = set(fields) | {
                        "rights_reviewed_by", "rights_reviewed_at",
                        "ingestion_revoked_at",
                    }
        super().save(*args, **kwargs)
        if revoked:
            self._set_stored_text_active(False)

    def _set_stored_text_active(self, active):
        SourceChunk.objects.filter(document__source=self).update(is_active=active)
        SourceDocument.objects.filter(source=self).update(is_active=active)

    def mark_rights_reviewed(self, user):
        """Stamp the review from a real admin user and switch stored text back on."""
        if self.allowed_use == ALLOWED_USE_METADATA_ONLY:
            raise RightsError("metadata_only sources cannot be reviewed for ingestion.")
        self.rights_reviewed_by = user
        self.rights_reviewed_at = timezone.now()
        self.ingestion_revoked_at = None
        self.save(update_fields=[
            "rights_reviewed_by", "rights_reviewed_at", "ingestion_revoked_at",
            "updated_at",
        ])
        self._set_stored_text_active(True)


class ContentCitation(TimeStampedModel):
    """
    Links any content object (Card, Course, Lesson) to a KnowledgeSource.
    Uses GenericForeignKey for flexibility across content types.
    """

    source = models.ForeignKey(
        KnowledgeSource,
        on_delete=models.CASCADE,
        related_name="citations",
    )

    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE)
    object_id = models.PositiveIntegerField()
    content_object = GenericForeignKey("content_type", "object_id")

    page_or_section = models.CharField(
        max_length=100, blank=True,
        help_text="Page number, section, or timestamp reference"
    )
    quote = models.TextField(
        blank=True, help_text="Direct quote or paraphrased claim"
    )
    citation_context = models.CharField(
        max_length=200, blank=True,
        help_text="Why this source is cited here"
    )

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Content Citation"
        verbose_name_plural = "Content Citations"
        indexes = [
            models.Index(fields=["content_type", "object_id"]),
        ]

    def __str__(self):
        return f"{self.source.title} → {self.content_type.model}#{self.object_id}"


class QualityStandard(TimeStampedModel):
    """
    Configurable quality rules per domain.
    The QA service loads these dynamically; falls back to hardcoded defaults
    when no domain standard exists.
    """

    domain = models.OneToOneField(
        "courses.Domain",
        on_delete=models.CASCADE,
        related_name="quality_standard",
    )

    min_sources_per_course = models.PositiveSmallIntegerField(
        default=3, help_text="Minimum cited sources required per course"
    )
    min_sources_per_card = models.PositiveSmallIntegerField(
        default=0, help_text="Minimum citations per knowledge card (0=optional)"
    )
    min_quality_score = models.PositiveSmallIntegerField(
        default=70, help_text="Minimum QA score for auto-publish"
    )
    min_cards_per_course = models.PositiveSmallIntegerField(default=35)
    min_learning_outcomes = models.PositiveSmallIntegerField(default=5)

    require_peer_review = models.BooleanField(
        default=False, help_text="Require human review before publish"
    )
    max_ai_temperature = models.FloatField(
        default=0.8, help_text="Max allowed temperature for AI generation"
    )

    card_distribution = models.JSONField(
        default=dict, blank=True,
        help_text="Override card type distribution targets {'knowledge': 45, 'quiz': 30, ...}"
    )

    notes = models.TextField(blank=True)

    # Phase 1.2 — Source Authority extensions (additive, all nullable/blank)
    required_minimum_tier = models.CharField(
        max_length=20, choices=AUTHORITY_TIER_CHOICES,
        blank=True, default="",
        help_text="Minimum source authority tier for this domain (empty = no restriction)",
    )
    recency_penalty_rate = models.FloatField(
        null=True, blank=True,
        help_text="Domain-specific annual penalty multiplier (e.g. 0.1 = 10% per year for fast-decay domains)",
    )
    domain_evidence_profile = models.JSONField(
        default=dict, blank=True,
        help_text=(
            "CEBMa four-evidence-sources weighting for this domain. "
            "Keys: literature, organizational_data, practitioner_judgment, stakeholder_values. "
            "Values: 0.0–1.0 weight. CS emphasizes literature; Business weights practitioner_judgment higher."
        ),
    )

    class Meta:
        verbose_name = "Quality Standard"
        verbose_name_plural = "Quality Standards"

    def __str__(self):
        return f"Standards: {self.domain.name}"


class SourceScoreModifier(TimeStampedModel):
    """
    Explicit, auditable adjustment applied to a source's authority for a specific claim-use.

    Modeled on GRADE (medicine): base score from source type + explicit modifiers,
    each independently auditable. Never an opaque single number.
    """

    source = models.ForeignKey(
        KnowledgeSource, on_delete=models.CASCADE, related_name="score_modifiers",
    )
    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE)
    object_id = models.PositiveIntegerField()
    content_object = GenericForeignKey("content_type", "object_id")

    modifier_type = models.CharField(max_length=40, choices=MODIFIER_TYPE_CHOICES)
    value = models.SmallIntegerField(
        help_text="Signed adjustment: positive = bonus, negative = penalty",
    )
    rationale = models.TextField(
        help_text="Why this modifier was applied — makes the score auditable",
    )

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Source Score Modifier"
        verbose_name_plural = "Source Score Modifiers"
        indexes = [
            models.Index(fields=["content_type", "object_id"]),
            models.Index(fields=["source", "modifier_type"]),
        ]

    def __str__(self):
        sign = "+" if self.value >= 0 else ""
        return f"{self.source.title} [{self.get_modifier_type_display()}] {sign}{self.value}"


class PromptVersion(TimeStampedModel):
    """
    Versioned prompts for AI generation reproducibility.
    Tracks which prompt template was used for each generation task.
    """

    TASK_CHOICES = [
        ("course_generation", "Course Generation"),
        ("card_generation", "Card Generation"),
        ("assessment_generation", "Assessment Generation"),
        ("simulation_generation", "Simulation Generation"),
        ("translation", "Translation"),
        ("coaching", "AI Coaching"),
        ("roadmap", "Roadmap Generation"),
    ]

    task = models.CharField(max_length=50, choices=TASK_CHOICES)
    version = models.CharField(max_length=20, help_text="Semantic version e.g. 1.0.0")
    prompt_template = models.TextField(help_text="The prompt template with {placeholders}")
    system_prompt = models.TextField(blank=True)

    is_active = models.BooleanField(
        default=True, help_text="Only one active version per task"
    )
    changelog = models.TextField(blank=True, help_text="What changed in this version")
    created_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True
    )

    class Meta:
        ordering = ["task", "-created_at"]
        unique_together = ["task", "version"]
        verbose_name = "Prompt Version"
        verbose_name_plural = "Prompt Versions"

    def __str__(self):
        return f"{self.get_task_display()} v{self.version}"


class GenerationAudit(TimeStampedModel):
    """
    Audit trail for every AI generation call.
    Tracks what was generated, which prompt/model was used, and quality scores.
    """

    STATUS_CHOICES = [
        ("pending", "Pending Review"),
        ("approved", "Approved"),
        ("rejected", "Rejected"),
        ("auto_approved", "Auto-Approved"),
    ]

    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE)
    object_id = models.PositiveIntegerField()
    content_object = GenericForeignKey("content_type", "object_id")

    prompt_version = models.ForeignKey(
        PromptVersion,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="generations",
    )

    model_id = models.CharField(max_length=100, help_text="Bedrock model ID used")
    temperature = models.FloatField(default=0.7)
    max_tokens = models.PositiveIntegerField(default=2000)
    input_tokens = models.PositiveIntegerField(default=0)
    output_tokens = models.PositiveIntegerField(default=0)

    generation_time_ms = models.PositiveIntegerField(
        default=0, help_text="Time taken for generation in milliseconds"
    )

    quality_score = models.PositiveSmallIntegerField(
        null=True, blank=True, help_text="QA score after generation"
    )
    status = models.CharField(
        max_length=20, choices=STATUS_CHOICES, default="pending"
    )

    reviewed_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviewed_generations",
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    review_notes = models.TextField(blank=True)

    metadata = models.JSONField(
        default=dict, blank=True,
        help_text="Additional context (sources used, parameters, etc.)"
    )

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Generation Audit"
        verbose_name_plural = "Generation Audits"
        indexes = [
            models.Index(fields=["content_type", "object_id"]),
            models.Index(fields=["status", "-created_at"]),
        ]

    def __str__(self):
        return f"Gen #{self.id} [{self.status}] {self.model_id}"

    # --- P16 reviewer rule -------------------------------------------------
    # Reviewer = active staff user who is in the existing "Reviewer" group or
    # holds the stock model permission knowledge.change_generationaudit
    # (superusers hold every permission). No custom permission, no migration.
    REVIEWER_GROUP = "Reviewer"
    REVIEW_PERMISSION = "knowledge.change_generationaudit"

    @classmethod
    def user_can_approve(cls, user) -> bool:
        if user is None or not getattr(user, "is_active", False):
            return False
        if not getattr(user, "is_staff", False):
            return False
        if user.has_perm(cls.REVIEW_PERMISSION):
            return True
        return user.groups.filter(name=cls.REVIEWER_GROUP).exists()

    # Metadata keys that may name the person who started the generation.
    # shortcut: GenerationAudit has no creator column (no migration allowed here);
    # these keys are honoured if a caller stores one. Add a real FK when a migration is allowed.
    CREATOR_METADATA_KEYS = ("created_by_id", "requested_by_id", "generated_by_id", "user_id")

    def _content_course(self):
        """The Course of the audited object (Course, Card or Lesson), else None."""
        from api.courses.models import Card, Course, Lesson

        obj = self.content_object
        if isinstance(obj, Course):
            return obj
        if isinstance(obj, Card):
            return obj.course
        if isinstance(obj, Lesson):
            return obj.module.course
        return None

    def _content_author_id(self):
        """The instructor (author) id of the audited object. None when it cannot be found."""
        course = self._content_course()
        if course is None:
            return None
        return getattr(course, "instructor_id", None)

    def _author_ids(self):
        """
        Every person counted as an author of the audited content, or None when
        the course or its instructor cannot be found (the caller must refuse).
        Course has one author field, `instructor`. Others counted: the creator
        named in this audit's metadata, and whoever made the CourseRequest the
        course was generated from (CourseRequest.requested_by).
        """
        instructor_id = self._content_author_id()
        if instructor_id is None:
            return None
        ids = {instructor_id}
        meta = self.metadata if isinstance(self.metadata, dict) else {}
        for key in self.CREATOR_METADATA_KEYS:
            value = meta.get(key)
            if isinstance(value, int) and not isinstance(value, bool):
                ids.add(value)
        course = self._content_course()
        ids.update(
            course.requests.exclude(requested_by__isnull=True).values_list(
                "requested_by_id", flat=True
            )
        )
        return ids

    @staticmethod
    def content_fingerprint(course) -> dict:
        """
        Fingerprint of a course's cards and lessons. A hash over ids, fields and
        updated_at, so bulk update(), deletes and adds all change it.
        """
        import hashlib
        import json

        from django.db.models import Max
        from api.courses.models import Card, Lesson

        cards = Card.objects.filter(course=course)
        lessons = Lesson.objects.filter(module__course=course)
        card_rows = list(
            cards.order_by("id").values_list(
                "id", "card_id", "card_type", "title", "title_ar", "content",
                "content_ar", "details", "is_active", "order", "points", "updated_at",
            )
        )
        lesson_rows = list(
            lessons.order_by("id").values_list(
                "id", "title", "title_ar", "lesson_type", "position", "active",
                "summary", "summary_ar", "updated_at",
            )
        )
        digest = hashlib.sha256(
            json.dumps([card_rows, lesson_rows], default=str, sort_keys=True).encode()
        ).hexdigest()
        card_max = cards.aggregate(m=Max("updated_at"))["m"]
        lesson_max = lessons.aggregate(m=Max("updated_at"))["m"]
        return {
            "cards": len(card_rows),
            "lessons": len(lesson_rows),
            "max_card_updated_at": card_max.isoformat() if card_max else None,
            "max_lesson_updated_at": lesson_max.isoformat() if lesson_max else None,
            "hash": digest,
        }

    def check_approval_allowed(self):
        """Raise ValidationError unless this audit may stay 'approved'."""
        from django.core.exceptions import ValidationError

        if self.status != "approved":
            return
        if self.reviewed_by_id is None:
            raise ValidationError("An approved audit needs a reviewer.")
        if not self.user_can_approve(self.reviewed_by):
            raise ValidationError("Only a reviewer can approve generated content.")
        author_ids = self._author_ids()
        if author_ids is None:
            raise ValidationError(
                "The course author could not be found, so this content cannot be approved."
            )
        if self.reviewed_by_id in author_ids:
            raise ValidationError("A reviewer cannot approve their own course.")

    def clean(self):
        super().clean()
        self.check_approval_allowed()

    # Metadata keys written only by save() at approval time. Callers cannot set them.
    FINGERPRINT_KEY = "content_fingerprint"
    FINGERPRINT_SIG_KEY = "content_fingerprint_sig"
    _PROTECTED_KEYS = (FINGERPRINT_KEY, FINGERPRINT_SIG_KEY)

    @classmethod
    def fingerprint_signature(cls, object_id, fingerprint_hash) -> str:
        """HMAC-SHA256 (hex) of the content hash, bound to the audited object id, keyed by SECRET_KEY."""
        import hashlib
        import hmac

        from django.conf import settings

        message = f"{object_id}:{fingerprint_hash}".encode()
        return hmac.new(settings.SECRET_KEY.encode(), message, hashlib.sha256).hexdigest()

    def fingerprint_matches(self, course) -> bool:
        """True only if the stored fingerprint has a valid signature AND equals the course's current content."""
        import hmac

        meta = self.metadata if isinstance(self.metadata, dict) else {}
        saved = meta.get(self.FINGERPRINT_KEY)
        saved_hash = saved.get("hash") if isinstance(saved, dict) else None
        sig = meta.get(self.FINGERPRINT_SIG_KEY)
        if not isinstance(saved_hash, str) or not isinstance(sig, str):
            return False
        expected = self.fingerprint_signature(self.object_id, saved_hash)
        if not hmac.compare_digest(sig.encode(), expected.encode()):
            return False
        return hmac.compare_digest(
            saved_hash.encode(), self.content_fingerprint(course)["hash"].encode()
        )

    def save(self, *args, **kwargs):
        # The fingerprint and its signature are set here and nowhere else.
        # Unchanged status and reviewer: keep what is stored, ignore the caller.
        old = None
        if self.pk:
            old = (
                type(self).objects.filter(pk=self.pk)
                .values("status", "reviewed_by_id", "metadata").first()
            )
        approval_changed = (
            old is None
            or old["status"] != self.status
            or old["reviewed_by_id"] != self.reviewed_by_id
        )
        meta = dict(self.metadata) if isinstance(self.metadata, dict) else {}
        for key in self._PROTECTED_KEYS:
            meta.pop(key, None)
        if not approval_changed:
            old_meta = old["metadata"] if isinstance(old["metadata"], dict) else {}
            for key in self._PROTECTED_KEYS:
                if key in old_meta:
                    meta[key] = old_meta[key]
        elif self.status == "approved":
            # Re-check only when approval is new or its status/reviewer changed,
            # so later edits of notes/metadata do not break old approvals.
            self.check_approval_allowed()
            # Remember what was approved (signed); the publish gate compares against it.
            course = self._content_course()
            if course is not None:
                fingerprint = self.content_fingerprint(course)
                meta[self.FINGERPRINT_KEY] = fingerprint
                meta[self.FINGERPRINT_SIG_KEY] = self.fingerprint_signature(
                    self.object_id, fingerprint["hash"]
                )
        # Keep None as None when nothing was stored (old behaviour for unapproved rows).
        if meta or isinstance(self.metadata, dict):
            self.metadata = meta
        super().save(*args, **kwargs)


# ============================================================================
# CONCEPT GRAPH (Phase 1.3) — BUILD NEW, additive to CourseRelationship
# ============================================================================
#
# CourseRelationship (api/onboarding/models.py) is PRESERVED unchanged — it
# remains the correct model for flat, pairwise course-to-course edges
# (prerequisite / alternative / complementary / next_step) and nothing here
# migrates its data or replaces its use.
#
# This is genuinely new infrastructure: a Concept-level graph (finer-grained
# than whole courses) connecting Domain -> Topic/Concept -> Prerequisite ->
# Course/Lesson coverage. Backed by RDFLib (BSD-3-Clause, pure Python, no
# separate service) per the tooling decision in
# docs/CONTENT_KNOWLEDGE_RESEARCH_ROUND2.md §11 — chosen over Neo4j (real
# infra weight: GPL-3.0 server + separate JVM service) specifically because
# it pairs with the Terminology Engine's UNESCO Thesaurus SKOS/RDF work
# (Phase 1.1) using one consistent RDF-based approach across both systems.
# No mature purpose-built "education concept graph" open-source project was
# found to exist (confirmed via explicit research) — this is genuinely
# build-it-yourself, not an integration task.


class Concept(TimeStampedModel):
    """
    A single domain concept (finer-grained than a whole Course), e.g.
    "Linked Lists" within Computer Science, or "Supply and Demand" within
    Economics. Concepts are the nodes of the concept graph; ConceptRelationship
    rows are its edges.
    """

    domain = models.ForeignKey(
        "courses.Domain",
        on_delete=models.CASCADE,
        related_name="concepts",
        null=True,
        blank=True,
    )
    name_en = models.CharField(max_length=200)
    name_ar = models.CharField(max_length=200, blank=True)
    description = models.TextField(blank=True)

    # Optional link to the Terminology Engine (Phase 1.1) so a concept can
    # resolve to its controlled bilingual term rendering.
    terminology = models.ForeignKey(
        "translation.TranslationGlossary",
        on_delete=models.SET_NULL,
        related_name="concepts",
        null=True,
        blank=True,
    )

    class Meta:
        ordering = ["name_en"]
        verbose_name = "Concept"
        verbose_name_plural = "Concepts"
        indexes = [
            models.Index(fields=["domain", "name_en"]),
        ]

    def __str__(self):
        return self.name_ar and f"{self.name_en} / {self.name_ar}" or self.name_en

    def to_rdf_uri(self, base_uri: str = "https://edu.usamif.com/concepts/") -> str:
        """URI for this concept when represented as an RDFLib graph node."""
        return f"{base_uri}{self.pk}"


class Term(TimeStampedModel):
    """P17 T9 (ADR-P17-004): one controlled bilingual term for scene parity and generators.

    A term with no domain is global. No seed data. The terminology resolver does not read this yet.
    """

    MAX_VARIANTS = 20

    en = models.CharField(max_length=200)
    ar = models.CharField(max_length=200)
    ar_variants = models.JSONField(default=list, blank=True, help_text="Other accepted Arabic forms, a list of text.")
    definition_en = models.TextField(blank=True)
    definition_ar = models.TextField(blank=True)
    keep_english_in_parentheses = models.BooleanField(
        default=False, help_text="Arabic text shows the English term in parentheses after the Arabic term."
    )
    domain = models.ForeignKey(
        "courses.Domain", on_delete=models.CASCADE, related_name="terms", null=True, blank=True
    )
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["en"]
        constraints = [
            models.UniqueConstraint(fields=["en", "domain"], name="uniq_term_en_domain"),
            models.UniqueConstraint(
                fields=["en"], condition=models.Q(domain__isnull=True), name="uniq_term_en_global"
            ),
        ]

    def clean(self):
        from django.core.exceptions import ValidationError

        v = self.ar_variants
        if not isinstance(v, list) or len(v) > self.MAX_VARIANTS or not all(
            isinstance(x, str) and x.strip() and len(x) <= 200 for x in v
        ):
            raise ValidationError(
                {"ar_variants": f"must be a list of up to {self.MAX_VARIANTS} non-empty texts"}
            )

    def forms_ar(self):
        """Every accepted Arabic form: the main term first, then the variants."""
        return [self.ar, *self.ar_variants] if isinstance(self.ar_variants, list) else [self.ar]

    def __str__(self):
        return f"{self.en} / {self.ar}"


class ConceptRelationship(TimeStampedModel):
    """
    A directed edge between two Concepts: prerequisite / related / part_of.
    Mirrors CourseRelationship's shape deliberately (same field names,
    same relationship-type vocabulary style) for consistency, but operates
    at the Concept level rather than the whole-Course level.
    """

    RELATIONSHIP_TYPES = [
        ("prerequisite", "Prerequisite"),
        ("related", "Related"),
        ("part_of", "Part Of"),
    ]

    source_concept = models.ForeignKey(
        Concept, on_delete=models.CASCADE, related_name="outgoing_relationships"
    )
    target_concept = models.ForeignKey(
        Concept, on_delete=models.CASCADE, related_name="incoming_relationships"
    )
    relationship_type = models.CharField(max_length=20, choices=RELATIONSHIP_TYPES)
    strength = models.FloatField(default=1.0, help_text="0-1 strength of relationship")

    class Meta:
        unique_together = ["source_concept", "target_concept", "relationship_type"]
        verbose_name = "Concept Relationship"
        verbose_name_plural = "Concept Relationships"

    def __str__(self):
        return f"{self.source_concept.name_en} --{self.relationship_type}--> {self.target_concept.name_en}"


class CourseConceptMap(TimeStampedModel):
    """
    Many-to-many link: which concepts a given course/lesson covers.
    Uses a GenericForeignKey (content_type/object_id) so it can point at
    either a Course or a Card/Lesson without a hard dependency on the
    courses app's exact model shape — matching the existing pattern used
    by ContentCitation above.
    """

    concept = models.ForeignKey(
        Concept, on_delete=models.CASCADE, related_name="course_maps"
    )
    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE)
    object_id = models.PositiveIntegerField()
    content_object = GenericForeignKey("content_type", "object_id")

    coverage_depth = models.CharField(
        max_length=20,
        choices=[
            ("introduces", "Introduces"),
            ("reinforces", "Reinforces"),
            ("masters", "Masters / Assessed"),
        ],
        default="introduces",
    )

    class Meta:
        unique_together = ["concept", "content_type", "object_id"]
        verbose_name = "Course-Concept Map"
        verbose_name_plural = "Course-Concept Maps"
        indexes = [
            models.Index(fields=["content_type", "object_id"]),
        ]

    def __str__(self):
        return f"{self.concept.name_en} @ {self.content_type.model}#{self.object_id} ({self.coverage_depth})"


_RIGHTS_OK = {
    "rights_reviewed_at__isnull": False,
    "ingestion_revoked_at__isnull": True,
}


class SourceDocumentQuerySet(models.QuerySet):
    def active(self):
        """Readers must use this: skips revoked, metadata_only and unreviewed sources."""
        return self.filter(
            is_active=True,
            **{f"source__{k}": v for k, v in _RIGHTS_OK.items()},
        ).exclude(source__allowed_use=ALLOWED_USE_METADATA_ONLY)


class SourceChunkQuerySet(models.QuerySet):
    def active(self):
        """Readers must use this: skips revoked, metadata_only and unreviewed sources."""
        return self.filter(
            is_active=True, document__is_active=True,
            **{f"document__source__{k}": v for k, v in _RIGHTS_OK.items()},
        ).exclude(document__source__allowed_use=ALLOWED_USE_METADATA_ONLY)


class SourceDocument(TimeStampedModel):
    """Full text of one ingested document. Staff-only, never shown to learners.

    No vector column (ADR-P15-001). Only created for sources that pass
    ingestion_allowed(). Switched off (is_active False), never deleted, when
    the source rights are downgraded.
    """

    source = models.ForeignKey(
        KnowledgeSource, on_delete=models.CASCADE, related_name="documents"
    )
    title = models.CharField(max_length=300, blank=True, default="")
    text = models.TextField()
    content_hash = models.CharField(max_length=64, db_index=True)
    is_active = models.BooleanField(default=True)

    objects = SourceDocumentQuerySet.as_manager()

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["source", "content_hash"], name="uniq_doc_source_hash"
            ),
        ]

    def __str__(self):
        return f"{self.source_id}:{self.content_hash[:8]}"

    def save(self, *args, **kwargs):
        if not ingestion_allowed(self.source):
            raise RightsError(
                "Source is metadata_only, unreviewed or revoked: document not saved."
            )
        self.title = (self.title or "")[:TITLE_MAX]
        adding = self._state.adding
        # Save and alert succeed or fail together.
        with transaction.atomic():
            super().save(*args, **kwargs)
            if adding:
                # A different text for the same source means it changed.
                # Same content_hash as an existing document is not a change.
                others = SourceDocument.objects.filter(
                    source_id=self.source_id
                ).exclude(pk=self.pk)
                if others.exists() and not others.filter(
                    content_hash=self.content_hash
                ).exists():
                    KnowledgeUpdateAlert.objects.create(
                        source_id=self.source_id,
                        kind=KnowledgeUpdateAlert.KIND_CONTENT_CHANGED,
                        detail=f"New content hash {self.content_hash[:12]} (document {self.pk}).",
                    )


class KnowledgeUpdateAlert(TimeStampedModel):
    """A source changed and staff should look at it (P15 task 11).

    Open -> acknowledged -> resolved. Moving back is not allowed.
    """

    KIND_CONTENT_CHANGED = "content_changed"
    KIND_DOC_VERSION_CHANGED = "doc_version_changed"
    KIND_OTHER = "other"
    KIND_CHOICES = [
        (KIND_CONTENT_CHANGED, "Content changed"),
        (KIND_DOC_VERSION_CHANGED, "Document version changed"),
        (KIND_OTHER, "Other"),
    ]
    STATUS_OPEN = "open"
    STATUS_ACKNOWLEDGED = "acknowledged"
    STATUS_RESOLVED = "resolved"
    STATUS_CHOICES = [
        (STATUS_OPEN, "Open"),
        (STATUS_ACKNOWLEDGED, "Acknowledged"),
        (STATUS_RESOLVED, "Resolved"),
    ]
    # allowed moves: from -> to
    MOVES = {
        STATUS_OPEN: {STATUS_ACKNOWLEDGED, STATUS_RESOLVED},
        STATUS_ACKNOWLEDGED: {STATUS_RESOLVED},
        STATUS_RESOLVED: set(),
    }

    source = models.ForeignKey(
        KnowledgeSource, on_delete=models.CASCADE, related_name="update_alerts"
    )
    kind = models.CharField(max_length=30, choices=KIND_CHOICES, default=KIND_OTHER)
    detail = models.TextField(blank=True, default="")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_OPEN)
    resolved_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    resolved_at = models.DateTimeField(null=True, blank=True)
    acknowledged_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )

    class Meta:
        ordering = ["-created_at", "-id"]
        indexes = [models.Index(fields=["status", "-created_at"])]

    def __str__(self):
        return f"alert {self.pk} [{self.status}] source {self.source_id}"

    def move_to(self, new_status, user=None):
        """Change status along MOVES. Raises ValueError on an illegal move."""
        if new_status not in self.MOVES.get(self.status, set()):
            raise ValueError(f"Cannot move alert from {self.status} to {new_status}.")
        self.status = new_status
        if new_status == self.STATUS_ACKNOWLEDGED:
            self.acknowledged_by = user
        if new_status == self.STATUS_RESOLVED:
            self.resolved_by = user
            self.resolved_at = timezone.now()
        self.save(update_fields=[
            "status", "acknowledged_by", "resolved_by", "resolved_at", "updated_at",
        ])


class SourceChunk(TimeStampedModel):
    """One chunk of a SourceDocument (ADR-P15-002). tokens is an estimate."""

    document = models.ForeignKey(
        SourceDocument, on_delete=models.CASCADE, related_name="chunks"
    )
    order = models.PositiveIntegerField()
    text = models.TextField()
    heading_path = models.CharField(max_length=500, blank=True, default="")
    tokens = models.PositiveIntegerField(
        default=0, help_text="Estimate: words x 1.3"
    )
    checksum = models.CharField(max_length=64)
    is_active = models.BooleanField(default=True)
    # P15 T9 (ADR-P15-001 option B): vector kept as a JSON list of floats, no pgvector.
    # embedding_model says which model made it, so vectors of two models are never compared.
    embedding = models.JSONField(null=True, blank=True, default=None)
    embedding_model = models.CharField(max_length=100, blank=True, default="")
    embedded_at = models.DateTimeField(null=True, blank=True)

    objects = SourceChunkQuerySet.as_manager()

    class Meta:
        ordering = ["document_id", "order"]
        constraints = [
            models.UniqueConstraint(
                fields=["document", "order"], name="uniq_chunk_doc_order"
            ),
        ]

    def __str__(self):
        return f"chunk {self.order} of doc {self.document_id}"


class ChunkDuplicate(TimeStampedModel):
    """P15-S2-T02: a chunk left out of storage as a duplicate, so staff can check the call.

    Holds ids, order, similarity and the dropped chunk's checksum only, never text.
    """

    KIND_EXACT = "exact"
    KIND_NEAR = "near"
    KIND_CHOICES = [(KIND_EXACT, "Exact"), (KIND_NEAR, "Near duplicate")]

    document = models.ForeignKey(
        SourceDocument, on_delete=models.CASCADE, related_name="hidden_duplicates",
        verbose_name="Document / المستند",
    )
    order = models.PositiveIntegerField(help_text="Position of the left-out chunk in its document.")
    checksum = models.CharField(max_length=64)
    kind = models.CharField(max_length=10, choices=KIND_CHOICES)
    similarity = models.FloatField(default=1.0)
    matched_chunk = models.ForeignKey(
        "SourceChunk", on_delete=models.SET_NULL, null=True, blank=True, related_name="+",
        verbose_name="Kept chunk it matched / الجزء المطابق",
        help_text="Empty when it matched another chunk of the same new document.",
    )

    class Meta:
        ordering = ["-created_at", "-id"]
        verbose_name = "Hidden duplicate chunk / جزء مكرر مخفي"
        verbose_name_plural = "Hidden duplicate chunks / أجزاء مكررة مخفية"

    def __str__(self):
        return f"{self.kind} {self.similarity:.2f} doc {self.document_id} #{self.order}"


class IngestionRun(TimeStampedModel):
    """One staff-triggered chunking job (P15 T6). Keyword path only: no embeddings.

    The report holds counts only, never document text. Dry runs are not stored.
    """

    STATUS_QUEUED = "queued"
    STATUS_RUNNING = "running"
    STATUS_DONE = "done"
    STATUS_FAILED = "failed"
    STATUS_CHOICES = [
        (STATUS_QUEUED, "Queued"),
        (STATUS_RUNNING, "Running"),
        (STATUS_DONE, "Done"),
        (STATUS_FAILED, "Failed"),
    ]

    source = models.ForeignKey(
        KnowledgeSource, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="ingestion_runs",
        help_text="Empty = every source that may be ingested.",
    )
    requested_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_QUEUED)
    report = models.JSONField(default=dict, blank=True)
    error = models.CharField(max_length=100, blank=True, default="")
    started_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at", "-id"]

    def __str__(self):
        return f"ingestion run {self.pk} [{self.status}]"


class LiaImportJob(TimeStampedModel):
    """P27-13a: one admin upload of a LiaScript file, turned into a DRAFT course by a background job.

    The admin must attest the rights and name the licence (same idea as P15 rights): no attestation,
    no row, no job. The result is a draft course only; this model never publishes anything.
    source_text holds the upload until the job ends, then it is blanked (the hash stays).
    result_course_id is a plain id, so deleting the course never breaks this row.
    """

    STATUS_QUEUED = "queued"
    STATUS_RUNNING = "running"
    STATUS_DONE = "done"
    STATUS_FAILED = "failed"
    STATUS_CHOICES = [
        (STATUS_QUEUED, "Queued"),
        (STATUS_RUNNING, "Running"),
        (STATUS_DONE, "Done"),
        (STATUS_FAILED, "Failed"),
    ]

    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="+")
    rights_attested = models.BooleanField(default=False)
    attested_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="+")
    licence_text = models.TextField(help_text="Licence and source of the file. Required.")
    file_name = models.CharField(max_length=200, blank=True, default="")
    file_sha256 = models.CharField(max_length=64, db_index=True)
    source_text = models.TextField(blank=True, default="")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_QUEUED)
    warnings = models.JSONField(default=list, blank=True)
    gate_result = models.JSONField(default=dict, blank=True)
    error = models.CharField(max_length=100, blank=True, default="")
    result_course_id = models.PositiveIntegerField(null=True, blank=True)
    ai_calls = models.PositiveIntegerField(default=0)
    ai_cost_usd = models.DecimalField(max_digits=12, decimal_places=6, default=0)
    started_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at", "-id"]

    def __str__(self):
        return f"lia import {self.pk} [{self.status}]"


# ============================================================================
# P15 task 10: certification blueprints (domain names and weights only)
# ============================================================================

BLUEPRINT_MAPPABLE = {
    ("courses", "course"),
    ("courses", "lesson"),
    ("courses", "card"),
}
_WEIGHT_TOTAL = 100
_WEIGHT_TOLERANCE = 0.01


def validate_blueprint_domains(domains):
    """Domains: list of {code, name, weight, target?}. Weights must sum to 100.

    An empty list is allowed (a draft blueprint). Returns the list unchanged.
    """
    from django.core.exceptions import ValidationError

    if not isinstance(domains, list):
        raise ValidationError("domains must be a list.")
    seen = set()
    total = 0.0
    for d in domains:
        if not isinstance(d, dict):
            raise ValidationError("Each domain must be an object.")
        code = d.get("code")
        name = d.get("name")
        weight = d.get("weight")
        if not isinstance(code, str) or not code.strip():
            raise ValidationError("Each domain needs a code.")
        if code in seen:
            raise ValidationError(f"Duplicate domain code: {code}")
        seen.add(code)
        if not isinstance(name, str) or not name.strip():
            raise ValidationError(f"Domain {code} needs a name.")
        if isinstance(weight, bool) or not isinstance(weight, (int, float)) or weight <= 0:
            raise ValidationError(f"Domain {code} weight must be a number above 0.")
        target = d.get("target", 1)
        if isinstance(target, bool) or not isinstance(target, int) or target < 1:
            raise ValidationError(f"Domain {code} target must be a whole number, 1 or more.")
        total += weight
    if domains and abs(total - _WEIGHT_TOTAL) > _WEIGHT_TOLERANCE:
        raise ValidationError(f"Domain weights must sum to 100 (got {total:g}).")
    return domains


class CertificationBlueprint(TimeStampedModel):
    """One public exam outline: vendor, exam code, version, domain names and weights.

    Holds no text copied from the exam guide (rights). Each domain may carry a
    target: how many mapped items count as fully covered (default 1).
    """

    vendor = models.CharField(max_length=100)
    exam_code = models.CharField(max_length=50)
    version = models.CharField(max_length=50, blank=True, default="")
    title = models.CharField(max_length=300)
    source_url = models.URLField(max_length=500, blank=True, default="")
    domains = models.JSONField(default=list, validators=[validate_blueprint_domains])

    class Meta:
        ordering = ["vendor", "exam_code", "version"]
        constraints = [
            models.UniqueConstraint(
                fields=["vendor", "exam_code", "version"], name="uniq_blueprint_exam_version"
            ),
        ]

    def __str__(self):
        return f"{self.vendor} {self.exam_code} {self.version}".strip()

    def save(self, *args, **kwargs):
        validate_blueprint_domains(self.domains)
        super().save(*args, **kwargs)


class BlueprintMapping(TimeStampedModel):
    """Links one blueprint domain to a course, lesson or card."""

    blueprint = models.ForeignKey(
        CertificationBlueprint, on_delete=models.CASCADE, related_name="mappings"
    )
    domain_code = models.CharField(max_length=50)
    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE)
    object_id = models.PositiveIntegerField()
    content_object = GenericForeignKey("content_type", "object_id")

    class Meta:
        ordering = ["blueprint_id", "domain_code", "id"]
        constraints = [
            models.UniqueConstraint(
                fields=["blueprint", "domain_code", "content_type", "object_id"],
                name="uniq_blueprint_mapping",
            ),
        ]

    def __str__(self):
        return f"{self.blueprint_id}:{self.domain_code}->{self.content_type_id}:{self.object_id}"

    def save(self, *args, **kwargs):
        from django.core.exceptions import ValidationError

        codes = {d.get("code") for d in self.blueprint.domains}
        if self.domain_code not in codes:
            raise ValidationError(f"Unknown domain code: {self.domain_code}")
        ct = self.content_type
        if (ct.app_label, ct.model) not in BLUEPRINT_MAPPABLE:
            raise ValidationError("Only a course, lesson or card can be mapped.")
        super().save(*args, **kwargs)


class KnowledgeAsset(TimeStampedModel):
    """P16 slice 2 T1 (ADR-P16-005): one reusable teaching asset for a concept.

    New rows are always draft. Only a staff reviewer moves a draft to approved
    (set_status), and then reviewed_by is filled. Nothing here publishes a
    course. Citations point to rights-checked chunks.
    """

    KIND_CHOICES = [
        ("definition", "Definition"),
        ("misconception", "Misconception"),
        ("worked_example", "Worked example"),
        ("faded_example", "Faded example"),
        ("analogy", "Analogy"),
        ("local_case", "Local case"),
        ("expert_heuristic", "Expert heuristic"),
        ("prerequisite_check", "Prerequisite check"),
        ("transfer_task", "Transfer task"),
    ]
    STATUS_DRAFT, STATUS_APPROVED, STATUS_RETIRED = "draft", "approved", "retired"
    STATUS_CHOICES = [
        (STATUS_DRAFT, "Draft"),
        (STATUS_APPROVED, "Approved"),
        (STATUS_RETIRED, "Retired"),
    ]
    # draft -> approved or retired; approved -> retired; retired is final.
    TRANSITIONS = {
        STATUS_DRAFT: (STATUS_APPROVED, STATUS_RETIRED),
        STATUS_APPROVED: (STATUS_RETIRED,),
        STATUS_RETIRED: (),
    }

    kind = models.CharField(max_length=30, choices=KIND_CHOICES)
    concept = models.ForeignKey(Concept, on_delete=models.CASCADE, related_name="assets")
    language = models.CharField(max_length=5, default="en")
    text = models.TextField(blank=True, default="")
    text_ar = models.TextField(blank=True, default="")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_DRAFT)
    citations = models.ManyToManyField(SourceChunk, blank=True, related_name="assets")
    created_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name="knowledge_assets_created"
    )
    reviewed_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name="knowledge_assets_reviewed"
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["concept_id", "kind", "id"]
        indexes = [models.Index(fields=["concept", "kind", "status"])]

    def __str__(self):
        return f"{self.kind} for concept {self.concept_id} [{self.status}]"

    def save(self, *args, **kwargs):
        from django.core.exceptions import ValidationError

        if self._state.adding and self.status != self.STATUS_DRAFT:
            raise ValidationError("A new asset must start as draft.")
        super().save(*args, **kwargs)

    def set_status(self, new_status, reviewer):
        """Move along TRANSITIONS. Approving needs a reviewer and at least some text."""
        from django.core.exceptions import ValidationError

        if new_status not in self.TRANSITIONS.get(self.status, ()):
            raise ValidationError(f"Cannot go from {self.status} to {new_status}.")
        if new_status == self.STATUS_APPROVED:
            if reviewer is None or not getattr(reviewer, "is_staff", False):
                raise ValidationError("Only staff can approve an asset.")
            if not (self.text.strip() or self.text_ar.strip()):
                raise ValidationError("An asset with no text cannot be approved.")
        self.status = new_status
        if reviewer is not None:
            self.reviewed_by = reviewer
            self.reviewed_at = timezone.now()
        self.save(update_fields=["status", "reviewed_by", "reviewed_at", "updated_at"])
