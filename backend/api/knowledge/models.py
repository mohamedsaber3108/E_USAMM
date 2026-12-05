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

from django.db import models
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

    class Meta:
        ordering = ["-credibility", "title"]
        verbose_name = "Knowledge Source"
        verbose_name_plural = "Knowledge Sources"

    def __str__(self):
        return f"[{self.get_source_type_display()}] {self.title}"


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
