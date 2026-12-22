# FILE: backend/api/courses/models.py

"""
Course Management Models - USAM Platform
Supports card-based gamified learning with video, documents, and interactive content
"""

import shutil

from django.db import models, transaction
from django.db.models.signals import post_delete
from django.dispatch import receiver
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils.translation import gettext_lazy as _
from api.core.models import TimeStampedModel
from api.users.models import User
from django.utils import timezone
from imagekit.models import ImageSpecField
from imagekit.processors import Transpose, ResizeToFill, ResizeToFit, SmartResize
from .image_specs import (
    ThumbnailWebP,
    ThumbnailWebPRetina,
    ThumbnailSmall,
    ThumbnailSM,
    ThumbnailMD,
    CoverImageWebP,
    CoverImageMobile,
)

def validate_whole_egp_amount(value):
    """Field validator: prices are whole numbers (no decimals, never negative)."""
    from django.core.exceptions import ValidationError
    from api.payments.pricing import PricingError, normalize_whole_price

    try:
        normalize_whole_price(value)
    except PricingError as exc:
        raise ValidationError(exc.message, code=exc.code)


# ============================================================================
# COURSE STRUCTURE MODELS
# ============================================================================


class Domain(models.Model):
    """Top-level domain above categories (e.g., AI/ML, Programming, Business)"""

    DOMAIN_SLUGS = [
        "ai-ml",
        "programming",
        "business",
        "marketing",
        "design",
        "data",
        "cybersecurity",
        "soft-skills",
        "productivity",
        "entrepreneurship",
        "freelancing",
        "personal-dev",
    ]

    name = models.CharField(max_length=100)
    name_ar = models.CharField(max_length=255, blank=True, verbose_name="Name (Arabic)")
    slug = models.SlugField(unique=True)
    description = models.TextField(blank=True)
    description_ar = models.TextField(blank=True, verbose_name="Description (Arabic)")
    icon = models.CharField(max_length=50, help_text="Emoji or Lucide icon name")
    color_hex = models.CharField(max_length=7, default="#3B82F6")
    display_order = models.PositiveSmallIntegerField(default=0)
    active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["display_order", "name"]
        verbose_name = "Domain"
        verbose_name_plural = "Domains"

    def __str__(self):
        return self.name


class CourseCategory(models.Model):
    """
    Hierarchical course categorization (e.g., 'Freelancing' > 'Niche Finding')
    """

    name = models.CharField(_("Category Name"), max_length=100)
    name_ar = models.CharField(max_length=255, blank=True, verbose_name="Name (Arabic)")
    slug = models.SlugField(_("Slug"), unique=True, max_length=120)
    parent = models.ForeignKey(
        "self",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="subcategories",
        verbose_name=_("Parent Category"),
    )
    # Domain FK - top-level grouping
    domain = models.ForeignKey(
        "Domain",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="categories",
        help_text="Parent domain (top-level grouping)",
    )
    description = models.TextField(_("Description"), blank=True)
    description_ar = models.TextField(blank=True, verbose_name="Description (Arabic)")
    icon = models.CharField(
        _("Icon Name"), max_length=50, blank=True, help_text="lucide-react icon name"
    )
    order = models.PositiveIntegerField(_("Display Order"), default=0)
    is_active = models.BooleanField(_("Active"), default=True)

    class Meta:
        verbose_name = _("Course Category")
        verbose_name_plural = _("Course Categories")
        ordering = ["order", "name"]
        indexes = [models.Index(fields=["slug", "is_active"])]

    def __str__(self):
        if self.parent:
            return f"{self.parent.name} > {self.name}"
        return self.name


class Course(TimeStampedModel):
    """
    Main Course Model - Contains metadata, pricing, and overall structure

    Key Features:
    - Card-based content delivery (Knowledge, Quiz, Action, Discussion, Power)
    - Multi-tier pricing (free, one-time, subscription)
    - Progress tracking and gamification support
    - Video and document support
    """

    DIFFICULTY_CHOICES = [
        ("beginner", _("Beginner")),
        ("intermediate", _("Intermediate")),
        ("advanced", _("Advanced")),
    ]

    PRICING_TYPE_CHOICES = [
        ("free", _("Free")),
        ("one_time", _("One-Time Purchase")),
        ("subscription", _("Subscription Only")),
        ("both", _("Purchase or Subscribe")),
    ]

    STATUS_CHOICES = [
        ("draft", _("Draft")),
        ("published", _("Published")),
        ("archived", _("Archived")),
    ]

    # Basic Information
    title = models.CharField(_("Course Title"), max_length=200)
    slug = models.SlugField(_("Slug"), unique=True, max_length=220)
    subtitle = models.CharField(
        _("Subtitle"),
        max_length=300,
        blank=True,
        help_text="Brief tagline (e.g., 'Skills, Niche & Value Proposition')",
    )
    description = models.TextField(
        _("Description"), help_text="Full course description (supports Markdown)"
    )

    # Categorization & Metadata
    category = models.ForeignKey(
        CourseCategory,
        on_delete=models.PROTECT,
        related_name="courses",
        verbose_name=_("Primary Category"),
    )
    subcategory = models.CharField(
        _("Subcategory Label"),
        max_length=100,
        blank=True,
        help_text="Display label (e.g., 'Niche')",
    )
    difficulty = models.CharField(
        _("Difficulty Level"),
        max_length=20,
        choices=DIFFICULTY_CHOICES,
        default="intermediate",
    )

    # Visual Assets
    thumbnail = models.ImageField(
        _("Thumbnail"),
        upload_to="courses/thumbnails/",
        blank=True,
        null=True,
        help_text="Recommended: 1200x675px (16:9 ratio). Optional for AI-generated courses.",
    )
    # Auto-generated WebP versions for responsive images
    thumbnail_webp = ImageSpecField(
        source='thumbnail',
        spec='api.courses.image_specs.ThumbnailWebP',
    )
    thumbnail_webp_retina = ImageSpecField(
        source='thumbnail',
        spec='api.courses.image_specs.ThumbnailWebPRetina',
    )
    thumbnail_small = ImageSpecField(
        source='thumbnail',
        spec='api.courses.image_specs.ThumbnailSmall',
    )
    # SmartResize thumbnails for better composition (Phase 11 Performance Optimization)
    thumbnail_sm = ImageSpecField(
        source='thumbnail',
        spec='api.courses.image_specs.ThumbnailSM',
    )
    thumbnail_md = ImageSpecField(
        source='thumbnail',
        spec='api.courses.image_specs.ThumbnailMD',
    )
    cover_image = models.ImageField(
        _("Cover Image"),
        upload_to="courses/covers/",
        blank=True,
        null=True,
        help_text="Hero image for course detail page",
    )
    cover_webp = ImageSpecField(
        source='cover_image',
        spec='api.courses.image_specs.CoverImageWebP',
    )
    cover_mobile = ImageSpecField(
        source='cover_image',
        spec='api.courses.image_specs.CoverImageMobile',
    )

    # Course Details
    duration_hours = models.PositiveIntegerField(
        _("Duration (hours)"), help_text="Estimated completion time"
    )
    age_group = models.CharField(
        _("Target Age Group"),
        max_length=50,
        blank=True,
        help_text="e.g., '18-30', 'All ages'",
    )
    language = models.CharField(
        _("Language"), max_length=10, default="en", help_text="ISO language code"
    )

    # Learning Outcomes (JSON Array of strings)
    learning_outcomes = models.JSONField(
        _("Learning Outcomes"),
        default=list,
        help_text="List of skills/outcomes students will achieve",
    )

    # Prerequisites (optional)
    prerequisites = models.TextField(
        _("Prerequisites"),
        blank=True,
        help_text="Required knowledge/skills before taking this course",
    )
    prerequisites_ar = models.TextField(
        blank=True, verbose_name="Prerequisites (Arabic)",
    )

    # Instructor Information
    instructor = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name="courses_taught",
        verbose_name=_("Instructor"),
    )
    instructor_bio = models.TextField(_("Instructor Bio"), blank=True)
    instructor_bio_ar = models.TextField(
        blank=True, verbose_name="Instructor Bio (Arabic)",
    )

    # Pricing
    pricing_type = models.CharField(
        _("Pricing Type"), max_length=20, choices=PRICING_TYPE_CHOICES, default="free"
    )
    price = models.DecimalField(
        _("Base price (EGP)"),
        max_digits=10,
        decimal_places=2,
        default=0.00,
        validators=[MinValueValidator(0), validate_whole_egp_amount],
        help_text=(
            "Canonical base price in whole EGP (0 for free courses). Paid courses "
            "must use an approved price point (200/250/300/350/400/450). Prices in "
            "other currencies are derived automatically — never stored."
        ),
    )
    currency = models.CharField(
        _("Currency"),
        max_length=3,
        choices=[('EGP', 'Egyptian Pound (base)')],
        default='EGP',
        help_text="Base prices are always stored in EGP.",
    )

    # Status & Publishing
    status = models.CharField(
        _("Status"), max_length=20, choices=STATUS_CHOICES, default="draft"
    )
    # O19-3.2b: browse = all cards open; guided = cards open in order as earlier ones are completed.
    learning_mode = models.CharField(
        _("Learning mode"), max_length=10, default="browse",
        choices=[("browse", _("Browse")), ("guided", _("Guided"))],
    )
    # P01: 1 = legacy flat cards, 2 = Learning Journey (used only when JOURNEY_V2_ENABLED).
    structure_version = models.PositiveSmallIntegerField(_("Structure version"), default=1)
    # P01 (ADR-P01-001): read ONLY when structure_version == 2. v1 courses use learning_mode.
    unlock_policy = models.CharField(
        _("Unlock policy"), max_length=10, default="mastery",
        choices=[("free", _("Free")), ("sequential", _("Sequential")), ("mastery", _("Mastery"))],
    )
    mastery_threshold = models.FloatField(_("Mastery threshold"), default=0.8)
    published_at = models.DateTimeField(_("Published Date"), null=True, blank=True)
    is_featured = models.BooleanField(_("Featured on Homepage"), default=False)

    # Statistics (cached/computed fields)
    total_cards = models.PositiveIntegerField(
        _("Total Cards"), default=0, help_text="Auto-calculated"
    )
    total_points = models.PositiveIntegerField(
        _("Total Points"), default=0, help_text="Sum of all card points"
    )
    enrollment_count = models.PositiveIntegerField(_("Enrollments"), default=0)
    average_rating = models.DecimalField(
        _("Average Rating"), max_digits=3, decimal_places=2, default=0.00
    )

    # MULTILINGUAL FIELDS
    title_ar = models.CharField(
        max_length=200, blank=True, verbose_name="Title (Arabic)"
    )
    subtitle_ar = models.CharField(
        max_length=300, blank=True, verbose_name="Subtitle (Arabic)"
    )
    description_ar = models.TextField(blank=True, verbose_name="Description (Arabic)")

    # WT-27a: folded title/subtitle text for Arabic-tolerant search. Null until backfilled.
    search_normalized = models.CharField(
        max_length=1000, null=True, blank=True, db_index=True, editable=False
    )

    # RICH METADATA
    preview_video_url = models.URLField(blank=True, help_text="YouTube or Vimeo URL")
    estimated_hours = models.DecimalField(max_digits=4, decimal_places=1, default=0)

    # LEARNING DESIGN
    what_you_learn = models.JSONField(
        default=list, blank=True, help_text="Array of learning outcomes (English)"
    )
    what_you_learn_ar = models.JSONField(
        default=list, blank=True, help_text="Array of learning outcomes (Arabic)"
    )
    skills_covered = models.JSONField(
        default=list, blank=True, help_text="Array of skill names"
    )
    career_goals = models.ManyToManyField(
        "careers.CareerGoal",
        blank=True,
        related_name="courses",
        help_text="Career goals this course supports",
    )

    # SEO
    meta_description = models.CharField(max_length=160, blank=True)
    meta_description_ar = models.CharField(max_length=160, blank=True)

    # FEATURE FLAGS
    has_discussions = models.BooleanField(
        default=True, help_text="Enable discussion threads"
    )
    has_assignments = models.BooleanField(default=True, help_text="Enable assignments")
    has_sandbox = models.BooleanField(default=False, help_text="Enable code sandboxes")
    has_templates = models.BooleanField(default=True, help_text="Enable templates")
    has_ai_tutor = models.BooleanField(default=True, help_text="Enable AI tutor")
    has_certificates = models.BooleanField(
        default=True, help_text="Issue certificates on completion"
    )

    # Assessment Settings
    require_assessment = models.BooleanField(
        default=False, help_text="Require passing final assessment before certificate"
    )
    require_card_completion = models.BooleanField(
        default=True, help_text="Require completing (not just revealing) interactive cards"
    )

    # QUALITY ASSURANCE
    quality_score = models.PositiveIntegerField(
        _("Quality Score"),
        default=0,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        help_text="Automated quality score (0-100) based on completeness audit"
    )
    is_quality_reviewed = models.BooleanField(
        _("Quality Reviewed"),
        default=False,
        help_text="Has been manually reviewed by admin for quality"
    )
    quality_issues = models.JSONField(
        _("Quality Issues"),
        default=list,
        blank=True,
        help_text="List of identified quality issues from audit"
    )
    # RQ-040 (P21-A1-T2): internal courses (for example lecture-deck containers)
    # are hidden from the catalog, search, recommendations, feeds and sitemap.
    is_internal = models.BooleanField(
        _("Internal"),
        default=False,
        db_index=True,
        help_text="Hidden from catalog, search and sitemap. Used for decks and other internal content.",
    )

    class Meta:
        verbose_name = _("Course")
        verbose_name_plural = _("Courses")
        ordering = ["-is_featured", "-published_at", "-created_at"]
        indexes = [
            models.Index(fields=["status", "is_featured", "-created_at"]),
            models.Index(fields=["category", "difficulty"]),
            models.Index(fields=["slug"]),
        ]

    def __str__(self):
        return f"{self.title} ({self.get_difficulty_display()})"

    def clean(self):
        """
        Enforce the course pricing rules wherever full_clean() runs (Django
        admin forms, serializers calling it, tests). Delegates to the central
        pricing service so the rules are defined exactly once.
        """
        from django.core.exceptions import ValidationError
        from api.payments.pricing import evaluate_course_pricing

        super().clean()
        issues = evaluate_course_pricing(self.pricing_type, self.price, self.currency)
        # 'legacy_pricing_type' is informational (the value is still a real choice here).
        blocking = [i for i in issues if i["code"] != "legacy_pricing_type"]
        if blocking:
            raise ValidationError({"price": [i["message"] for i in blocking]})

    def save(self, *args, **kwargs):
        from api.translation.validators import contains_scaffolding

        ar_string_fields = [
            "title_ar", "subtitle_ar", "description_ar", "meta_description_ar",
        ]
        for field_name in ar_string_fields:
            value = getattr(self, field_name, None)
            if value and isinstance(value, str):
                marker = contains_scaffolding(value)
                if marker:
                    from django.core.exceptions import ValidationError
                    raise ValidationError({
                        field_name: f"LLM scaffolding detected: '{marker}'"
                    })

        ar_list_fields = ["what_you_learn_ar"]
        for field_name in ar_list_fields:
            value = getattr(self, field_name, None)
            if value and isinstance(value, list):
                for i, item in enumerate(value):
                    if isinstance(item, str):
                        marker = contains_scaffolding(item)
                        if marker:
                            from django.core.exceptions import ValidationError
                            raise ValidationError({
                                field_name: f"LLM scaffolding detected in item {i}: '{marker}'"
                            })

        # Backstop for the publish quality gate (see api/courses/publish_guard.py).
        from api.courses import publish_guard

        publish_guard.before_save(self, kwargs.get("update_fields"))
        if kwargs.get("update_fields") is None:
            from api.core.search_normalize import course_search_text

            self.search_normalized = course_search_text(self)
        super().save(*args, **kwargs)
        publish_guard.after_save(self)

    def calculate_totals(self):
        """Recalculate total_cards and total_points from all cards"""
        cards = self.cards.filter(is_active=True)
        self.total_cards = cards.count()
        self.total_points = sum(card.points for card in cards)
        self.save(update_fields=["total_cards", "total_points"])


class CourseModule(models.Model):
    """Section/chapter within a course"""

    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="modules")

    title = models.CharField(max_length=200)
    title_ar = models.CharField(max_length=200, blank=True)
    description = models.TextField(blank=True)
    description_ar = models.TextField(blank=True)

    position = models.PositiveSmallIntegerField(
        help_text="Order within course (1, 2, 3...)"
    )
    is_free_preview = models.BooleanField(default=False)
    xp_reward = models.PositiveIntegerField(
        default=50, help_text="XP for completing this module"
    )
    active = models.BooleanField(default=True)

    # P01 additive fields. mastery_threshold null = fall back to Course.mastery_threshold.
    objectives = models.ManyToManyField(
        "LearningObjective", blank=True, related_name="linked_modules"
    )
    mastery_threshold = models.FloatField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["position"]
        unique_together = ["course", "position"]
        verbose_name = "Course Module"
        verbose_name_plural = "Course Modules"

    def __str__(self):
        return f"{self.course.title} - Module {self.position}: {self.title}"


class Lesson(models.Model):
    """Single lesson within a module"""

    LESSON_TYPES = [
        ("cards", "Card-based Lesson"),
        ("video", "Video Lesson"),
        ("reading", "Reading"),
        ("exercise", "Hands-on Exercise"),
        ("sandbox", "Sandbox Activity"),
        ("quiz", "Quiz"),
        ("assignment", "Assignment"),
    ]

    module = models.ForeignKey(
        CourseModule, on_delete=models.CASCADE, related_name="lessons"
    )

    title = models.CharField(max_length=200)
    title_ar = models.CharField(max_length=200, blank=True)
    lesson_type = models.CharField(max_length=20, choices=LESSON_TYPES, default="cards")
    position = models.PositiveSmallIntegerField(help_text="Order within module")

    estimated_min = models.PositiveSmallIntegerField(
        default=10, help_text="Estimated minutes to complete"
    )
    is_free_preview = models.BooleanField(default=False)
    xp_reward = models.PositiveIntegerField(default=20)
    active = models.BooleanField(default=True)

    # P01 additive fields. shortcut: pack A1.3 `unlock_rule` JSON is left out (plan section 2.4).
    objectives = models.ManyToManyField(
        "LearningObjective", blank=True, related_name="linked_lessons"
    )
    summary = models.TextField(blank=True, default="")
    summary_ar = models.TextField(blank=True, default="")

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["module", "position"]
        verbose_name = "Lesson"
        verbose_name_plural = "Lessons"

    def __str__(self):
        return f"{self.module.title} - Lesson {self.position}: {self.title}"


class LearningObjective(models.Model):
    """P01: a measurable objective of a course, optionally scoped to a module or lesson."""

    BLOOM_CHOICES = [
        ("remember", "Remember"),
        ("understand", "Understand"),
        ("apply", "Apply"),
        ("analyze", "Analyze"),
        ("evaluate", "Evaluate"),
        ("create", "Create"),
    ]

    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="objectives")
    module = models.ForeignKey(
        CourseModule, on_delete=models.CASCADE, null=True, blank=True, related_name="scoped_objectives"
    )
    lesson = models.ForeignKey(
        Lesson, on_delete=models.CASCADE, null=True, blank=True, related_name="scoped_objectives"
    )
    text = models.CharField(max_length=300)
    text_ar = models.CharField(max_length=300, blank=True)
    bloom_level = models.CharField(max_length=12, choices=BLOOM_CHOICES, default="understand")
    order = models.PositiveIntegerField(default=0)
    # shortcut: pack A1.1 also lists a knowledge.Concept FK; left out to avoid a cross-app
    # dependency in this slice. Add when the concept link is needed.

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["course", "order", "id"]
        verbose_name = "Learning Objective"
        verbose_name_plural = "Learning Objectives"

    def __str__(self):
        return f"{self.course_id}: {self.text[:60]}"


class Card(TimeStampedModel):
    """
    Individual Card Model - The atomic unit of course content

    Card Types (from template):
    - knowledge: Core educational content (red)
    - quiz: Multiple choice questions (blue)
    - action: Practical challenges/exercises (green)
    - discussion: Reflection prompts (yellow)
    - power: Special game mechanics (black)
    """

    CARD_TYPE_CHOICES = [
        ("knowledge", _("Knowledge")),
        ("quiz", _("Quiz")),
        ("action", _("Action")),
        ("discussion", _("Discussion")),
        ("power", _("Power")),
    ]

    course = models.ForeignKey(
        Course, on_delete=models.CASCADE, related_name="cards", verbose_name=_("Course")
    )

    # Card Identification
    card_id = models.CharField(
        _("Card ID"),
        max_length=10,
        help_text="Unique identifier (e.g., 'k1', 'q2', 'a3')",
    )
    card_type = models.CharField(
        _("Card Type"), max_length=20, choices=CARD_TYPE_CHOICES
    )

    # Content
    title = models.CharField(_("Card Title"), max_length=200)
    content = models.TextField(
        _("Card Content"), help_text="Main content/question shown on card front"
    )

    # Card Details (JSON - flexible structure per card type)
    details = models.JSONField(
        _("Card Details"),
        default=dict,
        help_text="""
        Knowledge: {explanation, example, whyItMatters}
        Quiz: {options: [], correctAnswer: int, explanation}
        Action: {timeLimit, expectedOutput, instructorTip}
        Discussion: {discussionGoal, followUp}
        Power: {usageRule, learningEffect}

        Optional (any card type) — the generation engine decides per card:
        visualElements: single object or list of:
          Chart:   {type: 'chart', chartType: 'bar'|'line'|'pie', title?,
                    data: [{name, value, ...}], series?: [{key, label?, color?}], xKey?}
          Table:   {type: 'table', title?, headers: [str], rows: [[str]]}
          Diagram: {type: 'diagram', title?, steps: [{label, desc?}]}
        """,
    )

    # Gamification
    points = models.PositiveIntegerField(
        _("Points"),
        default=10,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
    )

    # Multilingual Fields
    title_ar = models.CharField(
        max_length=200, blank=True, verbose_name="Title (Arabic)"
    )
    content_ar = models.TextField(
        blank=True, verbose_name="Content (Arabic)"
    )
    details_ar = models.JSONField(
        default=dict, blank=True, verbose_name="Details (Arabic)",
        help_text="Same structure as details but in Arabic",
    )

    # P01 journey fields (additive; unused while structure_version == 1)
    PHASE_CHOICES = [
        ("hook", "Hook"), ("activate", "Activate"), ("explore", "Explore"),
        ("explain", "Explain"), ("worked_example", "Worked example"),
        ("faded_example", "Faded example"), ("check", "Check"),
        ("practice", "Practice"), ("reflect", "Reflect"), ("takeaways", "Takeaways"),
    ]
    lesson = models.ForeignKey(
        Lesson, on_delete=models.SET_NULL, null=True, blank=True, related_name="cards"
    )
    phase = models.CharField(max_length=20, choices=PHASE_CHOICES, null=True, blank=True)
    variant = models.CharField(max_length=40, blank=True, default="")
    estimated_seconds = models.PositiveIntegerField(default=60)

    # P02 additive fields (ADR-P02-003). Objectives must belong to the card's course.
    objectives = models.ManyToManyField(
        "LearningObjective", blank=True, related_name="linked_cards"
    )
    concept = models.ForeignKey(
        "knowledge.Concept", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="cards",
    )

    # Ordering & Display
    order = models.PositiveIntegerField(_("Display Order"), default=0)
    is_active = models.BooleanField(_("Active"), default=True)

    # Preview Access (allow unauthenticated users to see this card)
    is_preview = models.BooleanField(
        _("Preview Card"), default=False, help_text="Allow non-enrolled users to view"
    )

    class Meta:
        verbose_name = _("Course Card")
        verbose_name_plural = _("Course Cards")
        ordering = ["course", "order", "card_type"]
        unique_together = [["course", "card_id"]]
        indexes = [
            models.Index(fields=["course", "card_type", "order"]),
            models.Index(fields=["course", "is_active"]),
            models.Index(fields=["course", "order"]),
            models.Index(fields=["card_type", "is_active"]),
        ]

    def __str__(self):
        return f"{self.course.title} - {self.get_card_type_display()}: {self.title}"

    def clean(self):
        super().clean()
        # Only saved cards have an M2M; the admin form and the m2m_changed
        # receiver below cover the add path.
        if self.pk and self.course_id:
            if self.objectives.exclude(course_id=self.course_id).exists():
                from django.core.exceptions import ValidationError
                raise ValidationError(
                    {"objectives": "Objectives must belong to the card's course."}
                )

    def save(self, *args, **kwargs):
        from api.translation.validators import contains_scaffolding

        for field_name in ("title_ar", "content_ar"):
            value = getattr(self, field_name, None)
            if value and isinstance(value, str):
                marker = contains_scaffolding(value)
                if marker:
                    from django.core.exceptions import ValidationError
                    raise ValidationError({
                        field_name: f"LLM scaffolding detected: '{marker}'"
                    })

        if self.details_ar and isinstance(self.details_ar, dict):
            self._validate_details_ar(self.details_ar, "details_ar")

        super().save(*args, **kwargs)

    def _validate_details_ar(self, data, path):
        from api.translation.validators import contains_scaffolding
        from django.core.exceptions import ValidationError

        for key, value in data.items():
            current_path = f"{path}.{key}"
            if isinstance(value, str):
                marker = contains_scaffolding(value)
                if marker:
                    raise ValidationError({
                        "details_ar": f"LLM scaffolding in {current_path}: '{marker}'"
                    })
            elif isinstance(value, dict):
                self._validate_details_ar(value, current_path)
            elif isinstance(value, list):
                for i, item in enumerate(value):
                    if isinstance(item, str):
                        marker = contains_scaffolding(item)
                        if marker:
                            raise ValidationError({
                                "details_ar": f"LLM scaffolding in {current_path}[{i}]: '{marker}'"
                            })
                    elif isinstance(item, dict):
                        self._validate_details_ar(item, f"{current_path}[{i}]")


def _check_card_objectives_course(sender, instance, action, reverse, pk_set, **kwargs):
    """Reject an objective from another course when linking Card <-> LearningObjective."""
    if action != "pre_add" or not pk_set:
        return
    from django.core.exceptions import ValidationError

    if reverse:  # objective.linked_cards.add(card_pks)
        bad = Card.objects.filter(pk__in=pk_set).exclude(course_id=instance.course_id)
    else:  # card.objectives.add(objective_pks)
        bad = LearningObjective.objects.filter(pk__in=pk_set).exclude(
            course_id=instance.course_id
        )
    if bad.exists():
        raise ValidationError("Objectives must belong to the card's course.")


models.signals.m2m_changed.connect(
    _check_card_objectives_course, sender=Card.objectives.through
)


# ============================================================================
# ENROLLMENT & PROGRESS MODELS
# ============================================================================


class CourseEnrollment(TimeStampedModel):
    """
    Track user enrollments in courses
    """

    STATUS_CHOICES = [
        ("active", _("Active")),
        ("completed", _("Completed")),
        ("dropped", _("Dropped")),
    ]

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="enrollments",
        verbose_name=_("User"),
    )
    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name="enrollments",
        verbose_name=_("Course"),
    )

    # Progress Tracking
    status = models.CharField(
        _("Status"), max_length=20, choices=STATUS_CHOICES, default="active"
    )
    progress_percentage = models.DecimalField(
        _("Progress"),
        max_digits=5,
        decimal_places=2,
        default=0.00,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
    )
    cards_revealed = models.PositiveIntegerField(_("Cards Revealed"), default=0)
    points_earned = models.PositiveIntegerField(_("Points Earned"), default=0)

    # Timestamps
    enrolled_at = models.DateTimeField(_("Enrolled At"), auto_now_add=True)
    last_accessed_at = models.DateTimeField(_("Last Accessed"), auto_now=True)
    completed_at = models.DateTimeField(_("Completed At"), null=True, blank=True)

    class Meta:
        verbose_name = _("Course Enrollment")
        verbose_name_plural = _("Course Enrollments")
        unique_together = [["user", "course"]]
        ordering = ["-enrolled_at"]
        indexes = [
            models.Index(fields=["user", "status"]),
            models.Index(fields=["course", "status"]),
        ]

    def __str__(self):
        return f"{self.user.email} - {self.course.title} ({self.progress_percentage}%)"

    def update_progress(self):
        """Recalculate progress based on card completion."""
        total_cards = self.course.cards.filter(is_active=True).count()
        if total_cards == 0:
            return

        if getattr(self.course, 'require_card_completion', True):
            # Strict mode: interactive cards must be completed
            passive_types = ['knowledge', 'power']

            # Passive cards: count as done when revealed
            passive_done = self.card_progress.filter(
                is_revealed=True,
                card__card_type__in=passive_types,
                card__is_active=True,
            ).count()

            # Interactive cards: must be completed (answered/submitted)
            interactive_done = self.card_progress.filter(
                is_completed=True,
                card__card_type__in=['quiz', 'action', 'discussion'],
                card__is_active=True,
            ).count()

            completed_count = passive_done + interactive_done
        else:
            # Legacy mode: reveal-based
            completed_count = self.card_progress.filter(is_revealed=True).count()

        self.cards_revealed = completed_count
        self.progress_percentage = (completed_count / total_cards) * 100

        # Calculate points from revealed cards
        revealed_cards = self.card_progress.filter(is_revealed=True).select_related(
            "card"
        )
        self.points_earned = sum(cp.card.points for cp in revealed_cards)

        # Check completion - now also checks assessment requirement
        if self.progress_percentage >= 100 and self.status != "completed":
            # If course requires assessment, don't auto-complete
            if getattr(self.course, 'require_assessment', False):
                # Don't set to completed yet - assessment must be passed first
                pass
            else:
                self.status = "completed"
                self.completed_at = timezone.now()

        self.save(
            update_fields=[
                "cards_revealed",
                "progress_percentage",
                "points_earned",
                "status",
                "completed_at",
            ]
        )


class CardProgress(TimeStampedModel):
    """
    Track individual card reveal/completion per user
    """

    enrollment = models.ForeignKey(
        CourseEnrollment,
        on_delete=models.CASCADE,
        related_name="card_progress",
        verbose_name=_("Enrollment"),
    )
    card = models.ForeignKey(
        Card,
        on_delete=models.CASCADE,
        related_name="progress_records",
        verbose_name=_("Card"),
    )

    # Progress State
    is_revealed = models.BooleanField(_("Revealed"), default=False)
    revealed_at = models.DateTimeField(_("Revealed At"), null=True, blank=True)

    # For Quiz/Action cards
    is_completed = models.BooleanField(_("Completed"), default=False)
    completed_at = models.DateTimeField(_("Completed At"), null=True, blank=True)
    user_answer = models.JSONField(
        _("User Answer"),
        null=True,
        blank=True,
        help_text="Store quiz answers or action submissions",
    )
    is_correct = models.BooleanField(
        _("Correct"), null=True, blank=True, help_text="For quiz cards"
    )

    # P01 additive summary fields (CardAttempt holds the full history)
    attempts = models.PositiveIntegerField(_("Attempts"), default=0)
    time_spent_sec = models.PositiveIntegerField(_("Time spent (sec)"), default=0)
    confidence = models.PositiveSmallIntegerField(
        _("Confidence"),
        null=True,
        blank=True,
        validators=[MinValueValidator(1), MaxValueValidator(4)],
    )
    first_attempt_correct = models.BooleanField(
        _("First attempt correct"), null=True, blank=True
    )
    last_attempt_at = models.DateTimeField(_("Last attempt at"), null=True, blank=True)

    class Meta:
        verbose_name = _("Card Progress")
        verbose_name_plural = _("Card Progress Records")
        unique_together = [["enrollment", "card"]]
        ordering = ["enrollment", "card__order"]
        indexes = [
            models.Index(fields=["enrollment", "is_revealed"]),
        ]

    def __str__(self):
        status = "✓" if self.is_revealed else "✗"
        return f"{status} {self.enrollment.user.email} - {self.card.title}"


PROGRESS_STATUS_CHOICES = [
    ("locked", "Locked"),
    ("available", "Available"),
    ("in_progress", "In progress"),
    ("completed", "Completed"),
    ("mastered", "Mastered"),
]


class LessonProgress(TimeStampedModel):
    """Materialized lesson status (ADR-P01-003). Written only by a recompute service."""

    enrollment = models.ForeignKey(
        CourseEnrollment, on_delete=models.CASCADE, related_name="lesson_progress"
    )
    lesson = models.ForeignKey(
        "Lesson", on_delete=models.CASCADE, related_name="progress_records"
    )
    status = models.CharField(
        max_length=12, choices=PROGRESS_STATUS_CHOICES, default="locked"
    )
    mastery = models.FloatField(
        default=0.0, validators=[MinValueValidator(0), MaxValueValidator(1)]
    )
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        unique_together = [["enrollment", "lesson"]]

    def __str__(self):
        return f"{self.enrollment_id}/{self.lesson_id}: {self.status}"


class ModuleProgress(TimeStampedModel):
    """Materialized module status (ADR-P01-003). Written only by a recompute service."""

    enrollment = models.ForeignKey(
        CourseEnrollment, on_delete=models.CASCADE, related_name="module_progress"
    )
    module = models.ForeignKey(
        "CourseModule", on_delete=models.CASCADE, related_name="progress_records"
    )
    status = models.CharField(
        max_length=12, choices=PROGRESS_STATUS_CHOICES, default="locked"
    )
    mastery = models.FloatField(
        default=0.0, validators=[MinValueValidator(0), MaxValueValidator(1)]
    )
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        unique_together = [["enrollment", "module"]]

    def __str__(self):
        return f"{self.enrollment_id}/{self.module_id}: {self.status}"


class JourneyMigrationLog(models.Model):
    """P01 A2: one row per journeyize_courses --apply. summary keeps the card ids it set."""

    course = models.ForeignKey(
        Course, on_delete=models.CASCADE, related_name="journey_migration_logs"
    )
    applied_by = models.CharField(max_length=150, blank=True, default="")
    applied_at = models.DateTimeField(auto_now_add=True)
    summary = models.JSONField(default=dict)
    reverted = models.BooleanField(default=False)

    class Meta:
        ordering = ["-applied_at", "-id"]

    def __str__(self):
        return f"{self.course_id} @ {self.applied_at:%Y-%m-%d %H:%M} reverted={self.reverted}"


class CardAttempt(models.Model):
    """One learner attempt on a card. CardProgress stays the summary."""

    enrollment = models.ForeignKey(
        CourseEnrollment, on_delete=models.CASCADE, related_name="card_attempts"
    )
    card = models.ForeignKey(
        Card, on_delete=models.CASCADE, related_name="attempts"
    )
    answer = models.JSONField(null=True, blank=True)
    is_correct = models.BooleanField(null=True, blank=True)
    score = models.FloatField(null=True, blank=True)
    result = models.JSONField(null=True, blank=True)  # full server grade result
    time_spent_sec = models.PositiveIntegerField(default=0)
    hint_level_used = models.PositiveSmallIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "id"]
        indexes = [models.Index(fields=["enrollment", "card"])]

    def __str__(self):
        return f"Attempt {self.pk} card={self.card_id}"


class ModuleMasteryCheck(models.Model):
    """P02: one Module Mastery Check attempt. item_ids are Card ids, in the order shown.

    status open -> passed or failed. remediation holds card ids only (never answers).
    """

    STATUS_CHOICES = [("open", "Open"), ("passed", "Passed"), ("failed", "Failed")]

    enrollment = models.ForeignKey(
        CourseEnrollment, on_delete=models.CASCADE, related_name="mastery_checks"
    )
    module = models.ForeignKey(CourseModule, on_delete=models.CASCADE, related_name="mastery_checks")
    item_ids = models.JSONField(default=list)
    status = models.CharField(max_length=8, choices=STATUS_CHOICES, default="open")
    score = models.FloatField(null=True, blank=True)
    threshold = models.FloatField(default=0.8)
    weakest_concept = models.ForeignKey(
        "knowledge.Concept", on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    remediation = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    submitted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["id"]
        indexes = [models.Index(fields=["enrollment", "module"], name="courses_mmc_enr_mod_idx")]

    def __str__(self):
        return f"MasteryCheck {self.pk} module={self.module_id} {self.status}"


class CardExperience(TimeStampedModel):
    """P17 T4: the beat scene of a card (ADR-P17-001). A card with no row renders as it does today.

    spec is checked by services.scene_spec.validate_scene_spec in clean() (admin forms and full_clean).
    save() does not validate, so code that writes a spec must call full_clean() first.
    """

    STATUS_DRAFT = "draft"
    STATUS_PUBLISHED = "published"
    STATUS_CHOICES = [(STATUS_DRAFT, "Draft"), (STATUS_PUBLISHED, "Published")]

    card = models.OneToOneField(Card, on_delete=models.CASCADE, related_name="experience")
    spec = models.JSONField(default=dict, blank=True)
    version = models.PositiveIntegerField(default=1)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=STATUS_DRAFT)
    updated_by = models.ForeignKey(
        User, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )

    class Meta:
        verbose_name = "card experience"
        verbose_name_plural = "card experiences"

    def clean(self):
        from django.core.exceptions import ValidationError
        from services.scene_spec import validate_scene_spec

        errors = validate_scene_spec(self.spec)
        if errors:
            raise ValidationError({"spec": errors})

    def __str__(self):
        return f"Experience card={self.card_id} v{self.version} {self.status}"


class CardBeatProgress(models.Model):
    """P17 T5: one row per beat a learner finished on a scene card (CardProgress stays one row per card)."""

    MAX_INTERACTIONS_BYTES = 4 * 1024

    enrollment = models.ForeignKey(
        CourseEnrollment, on_delete=models.CASCADE, related_name="beat_progress"
    )
    card = models.ForeignKey(Card, on_delete=models.CASCADE, related_name="beat_progress")
    beat_index = models.PositiveIntegerField()
    completed_at = models.DateTimeField(default=timezone.now)
    interactions = models.JSONField(default=dict, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["enrollment", "card", "beat_index"], name="uniq_beat_progress"
            )
        ]
        indexes = [models.Index(fields=["card", "beat_index"], name="courses_beat_card_idx")]

    def clean(self):
        import json

        from django.core.exceptions import ValidationError

        try:
            size = len(json.dumps(self.interactions).encode("utf-8"))
        except (TypeError, ValueError):
            raise ValidationError({"interactions": "must be JSON"})
        if size > self.MAX_INTERACTIONS_BYTES:
            raise ValidationError({"interactions": f"larger than {self.MAX_INTERACTIONS_BYTES} bytes"})

    def __str__(self):
        return f"Beat {self.beat_index} card={self.card_id} enrollment={self.enrollment_id}"


# ============================================================================
# REVIEW & RATING MODELS
# ============================================================================


class CourseReview(TimeStampedModel):
    """
    User reviews and ratings for courses
    """

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="course_reviews",
        verbose_name=_("User"),
    )
    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name="reviews",
        verbose_name=_("Course"),
    )

    rating = models.PositiveSmallIntegerField(
        _("Rating"),
        validators=[MinValueValidator(1), MaxValueValidator(5)],
        help_text="1-5 stars",
    )
    review_text = models.TextField(_("Review"), blank=True)

    # Moderation
    is_approved = models.BooleanField(_("Approved"), default=True)

    class Meta:
        verbose_name = _("Course Review")
        verbose_name_plural = _("Course Reviews")
        unique_together = [["user", "course"]]
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["course", "is_approved", "-created_at"]),
        ]

    def __str__(self):
        return f"{self.user.email} - {self.course.title} ({self.rating}★)"


# ============================================================================
# MEDIA CONTENT MODELS (for future video/document expansion)
# ============================================================================


class CourseMedia(TimeStampedModel):
    """
    Flexible media attachments for courses (videos, PDFs, resources)
    Prepared for future S3/cloud storage integration
    """

    MEDIA_TYPE_CHOICES = [
        ("video", _("Video")),
        ("document", _("Document")),
        ("image", _("Image")),
        ("archive", _("Archive/Zip")),
    ]

    PROVIDER_CHOICES = [
        ("youtube", _("YouTube")),
        ("vimeo", _("Vimeo")),
        ("self_hosted", _("Self-Hosted")),
    ]

    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name="media_files",
        verbose_name=_("Course"),
    )
    card = models.ForeignKey(
        Card,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="media_files",
        verbose_name=_("Associated Card"),
        help_text="Link to specific card if applicable",
    )

    media_type = models.CharField(
        _("Media Type"), max_length=20, choices=MEDIA_TYPE_CHOICES
    )
    title = models.CharField(_("Title"), max_length=200)
    description = models.TextField(_("Description"), blank=True)

    # Video Handling
    video_provider = models.CharField(
        _("Video Provider"), max_length=20, choices=PROVIDER_CHOICES, blank=True
    )
    video_url = models.URLField(
        _("Video URL"), blank=True, help_text="YouTube/Vimeo URL"
    )
    video_duration = models.PositiveIntegerField(
        _("Duration (seconds)"), null=True, blank=True
    )

    # File Handling
    file = models.FileField(
        _("File"),
        upload_to="courses/media/",
        blank=True,
        help_text="For self-hosted videos, PDFs, documents",
    )
    file_size = models.PositiveIntegerField(
        _("File Size (bytes)"), null=True, blank=True
    )

    # Display
    thumbnail = models.ImageField(
        _("Thumbnail"), upload_to="courses/media/thumbs/", blank=True
    )
    order = models.PositiveIntegerField(_("Order"), default=0)

    class Meta:
        verbose_name = _("Course Media")
        verbose_name_plural = _("Course Media Files")
        ordering = ["course", "order"]

    def __str__(self):
        return f"{self.course.title} - {self.get_media_type_display()}: {self.title}"


# ============================================================================
# CERTIFICATE MODELS
# ============================================================================


class CertificateTemplate(models.Model):
    """Configurable certificate templates for course completion"""

    ORIENTATION_CHOICES = [
        ("landscape", "Landscape"),
        ("portrait", "Portrait"),
    ]

    # Template Info
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    is_default = models.BooleanField(default=False)

    STATUS_DRAFT = "draft"
    STATUS_APPROVED = "approved"
    STATUS_RETIRED = "retired"
    STATUS_CHOICES = [
        (STATUS_DRAFT, "Draft"),
        (STATUS_APPROVED, "Approved"),
        (STATUS_RETIRED, "Retired"),
    ]
    status = models.CharField(
        max_length=10, choices=STATUS_CHOICES, default=STATUS_APPROVED
    )
    version = models.PositiveIntegerField(default=1)
    title_ar = models.CharField(max_length=200, blank=True)
    message_ar = models.TextField(blank=True)
    # P05 T17: empty = a course certificate template (unchanged). "simulation" = the look of
    # the public verify page for simulation-verified certificates.
    LAYOUT_SIMULATION = "simulation"
    layout_kind = models.CharField(
        max_length=20, blank=True, null=True, choices=[(LAYOUT_SIMULATION, "Simulation")]
    )

    # Design Settings
    orientation = models.CharField(
        max_length=20, choices=ORIENTATION_CHOICES, default="landscape"
    )
    background_image = models.ImageField(
        upload_to="certificate_templates/backgrounds/",
        null=True,
        blank=True,
        help_text="Background image (1920x1080 for landscape)",
    )
    logo_image = models.ImageField(
        upload_to="certificate_templates/logos/", null=True, blank=True
    )
    signature_image = models.ImageField(
        upload_to="certificate_templates/signatures/",
        null=True,
        blank=True,
        help_text="CEO/Platform signature image",
    )

    # Colors
    primary_color = models.CharField(
        max_length=7, default="#1E40AF", help_text="Hex color for primary elements"
    )
    secondary_color = models.CharField(
        max_length=7, default="#059669", help_text="Hex color for secondary elements"
    )
    text_color = models.CharField(
        max_length=7, default="#1F2937", help_text="Hex color for body text"
    )

    # Text Content
    title_text = models.CharField(max_length=200, default="Certificate of Completion")
    congratulations_message = models.TextField(
        default="Congratulations! You have successfully completed",
        help_text="Message shown above course title",
    )
    footer_text = models.TextField(
        default="This certificate verifies that the above-named individual has successfully completed the course requirements.",
        help_text="Footer text",
    )
    signature_name = models.CharField(
        max_length=100,
        default="E-USAM Platform",
        help_text="Name shown below signature",
    )
    signature_title = models.CharField(
        max_length=100,
        default="Chief Learning Officer",
        help_text="Title shown below signature name",
    )

    # Badge/Trophy Icons
    show_trophy = models.BooleanField(default=True)
    show_badge = models.BooleanField(default=True)
    show_qr_code = models.BooleanField(
        default=True, help_text="QR code for verification"
    )

    # Font Settings
    title_font_size = models.IntegerField(default=48)
    name_font_size = models.IntegerField(default=36)
    body_font_size = models.IntegerField(default=18)

    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    usage_count = models.IntegerField(
        default=0, help_text="Number of certificates generated with this template"
    )

    class Meta:
        ordering = ["-is_default", "-is_active", "name"]
        verbose_name = "Certificate Template"
        verbose_name_plural = "Certificate Templates"

    def __str__(self):
        default_tag = " (Default)" if self.is_default else ""
        active_tag = " [Active]" if self.is_active else " [Inactive]"
        return f"{self.name}{default_tag}{active_tag}"

    def save(self, *args, **kwargs):
        # A draft can never be live or the default
        if self.status == self.STATUS_DRAFT:
            self.is_active = False
            self.is_default = False
        # Only one default template
        if self.is_default:
            CertificateTemplate.objects.filter(is_default=True).update(is_default=False)
        super().save(*args, **kwargs)

    @classmethod
    def get_default(cls):
        """Get default template (approved rows only)"""
        approved = cls.objects.filter(status=cls.STATUS_APPROVED)
        return (
            approved.filter(is_default=True, is_active=True).first()
            or approved.filter(is_active=True).first()
        )


# ============================================================================
# COURSE REQUEST MODELS
# ============================================================================


class CourseRequest(TimeStampedModel):
    """
    Course Request Model - Tracks user requests for courses not in catalog.
    
    When Masar AI cannot find a suitable course for a user's learning goal,
    a CourseRequest is automatically created for admin review and potential
    AI-powered course generation.
    """

    STATUS_CHOICES = [
        ("pending", _("Pending Review")),
        ("approved", _("Approved")),
        ("generating", _("Generating")),
        ("generated", _("Generated")),
        ("published", _("Published")),
        ("rejected", _("Rejected")),
    ]

    PRIORITY_CHOICES = [
        ("low", _("Low")),
        ("medium", _("Medium")),
        ("high", _("High")),
        ("critical", _("Critical")),
    ]

    DIFFICULTY_CHOICES = [
        ("beginner", _("Beginner")),
        ("intermediate", _("Intermediate")),
        ("advanced", _("Advanced")),
    ]

    GENERATION_MODE_CHOICES = [
        ("inherit", _("Use Platform Setting")),
        ("manual", _("Manual — Admin Review Required")),
        ("automatic", _("Automatic — Generate Immediately")),
    ]

    # Basic Information
    title = models.CharField(
        _("Requested Course Title"), max_length=200,
        help_text="Title of the requested course"
    )
    title_ar = models.CharField(
        max_length=200, blank=True, verbose_name="Title (Arabic)"
    )
    
    # Categorization
    category = models.ForeignKey(
        CourseCategory,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="course_requests",
        verbose_name=_("Suggested Category"),
    )
    industry = models.CharField(
        _("Industry/Field"), max_length=100, blank=True,
        help_text="e.g., 'Technology', 'Business', 'Design'"
    )
    difficulty = models.CharField(
        _("Suggested Difficulty"), max_length=20,
        choices=DIFFICULTY_CHOICES, blank=True,
    )

    # Learning Details
    learning_objectives = models.JSONField(
        _("Learning Objectives"), default=list,
        help_text="List of learning outcomes the user wants to achieve"
    )
    target_audience = models.TextField(
        _("Target Audience"), blank=True,
        help_text="Who this course would be for"
    )
    required_skills = models.JSONField(
        _("Required Skills"), default=list,
        help_text="Prerequisites or skills needed"
    )

    # Request Context
    reason = models.TextField(
        _("Reason for Request"),
        help_text="Why current catalog is insufficient"
    )
    conversation_context = models.JSONField(
        _("Conversation Context"), default=dict,
        help_text="Extracted from Masar conversation for context"
    )

    # Requester Information
    requested_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="course_requests",
        verbose_name=_("Requested By"),
    )

    # Status & Priority
    status = models.CharField(
        _("Status"), max_length=20,
        choices=STATUS_CHOICES, default="pending"
    )
    priority = models.CharField(
        _("Priority"), max_length=20,
        choices=PRIORITY_CHOICES, default="medium"
    )
    
    # Demand Tracking
    demand_count = models.PositiveIntegerField(
        _("Demand Count"), default=1,
        help_text="Number of users who requested similar course"
    )

    # Generated Course Link
    generated_course = models.ForeignKey(
        Course,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="requests",
        verbose_name=_("Generated Course"),
    )

    # Admin Fields
    admin_notes = models.TextField(
        _("Admin Notes"), blank=True,
        help_text="Internal notes for admins"
    )
    
    # Quality Score (populated after generation)
    quality_score = models.JSONField(
        _("Quality Score"), default=dict, blank=True,
        help_text="Quality assessment score with breakdown"
    )
    
    # Generation Progress Tracking
    generation_progress = models.PositiveIntegerField(
        _("Generation Progress"), default=0,
        help_text="Progress percentage (0-100)"
    )
    generation_status = models.CharField(
        _("Generation Status"), max_length=50, blank=True,
        help_text="Current generation step description"
    )
    
    generation_mode = models.CharField(
        _("Generation Mode"), max_length=20,
        choices=GENERATION_MODE_CHOICES, default="inherit",
        help_text="Override platform-wide generation mode for this request",
    )
    auto_approved = models.BooleanField(
        _("Auto Approved"), default=False,
        help_text="Was this automatically approved based on demand?"
    )
    approved_at = models.DateTimeField(
        _("Approved At"), null=True, blank=True
    )
    generated_at = models.DateTimeField(
        _("Generated At"), null=True, blank=True
    )

    class Meta:
        verbose_name = _("Course Request")
        verbose_name_plural = _("Course Requests")
        ordering = ["-priority", "-demand_count", "-created_at"]
        indexes = [
            models.Index(fields=["status", "priority"]),
            models.Index(fields=["-demand_count"]),
            models.Index(fields=["category", "difficulty"]),
        ]

    def __str__(self):
        return f"{self.title} ({self.get_status_display()})"

    def approve(self, auto: bool = False):
        """Mark request as approved"""
        self.status = "approved"
        self.auto_approved = auto
        self.approved_at = timezone.now()
        self.save(update_fields=["status", "auto_approved", "approved_at"])

    def reject(self, reason: str = ""):
        """Mark request as rejected"""
        self.status = "rejected"
        if reason:
            self.admin_notes = f"{self.admin_notes}\nRejection reason: {reason}".strip()
        self.save(update_fields=["status", "admin_notes"])

    def start_generation(self):
        """Mark as generating"""
        self.status = "generating"
        self.save(update_fields=["status"])

    def mark_generated(self, course):
        """Mark as generated with course link"""
        self.status = "generated"
        self.generated_course = course
        self.generated_at = timezone.now()
        self.save(update_fields=["status", "generated_course", "generated_at"])

    def mark_published(self):
        """Mark as published when course goes live"""
        self.status = "published"
        self.save(update_fields=["status"])

    @classmethod
    def find_similar_request(cls, title: str, category_id=None, difficulty: str = None):
        """Find existing similar request to increment demand count"""
        from django.db.models import Q
        
        # Try exact title match first
        exact_match = cls.objects.filter(
            title__iexact=title,
            status__in=["pending", "approved", "generating"]
        ).first()
        
        if exact_match:
            return exact_match
        
        # Try similar category + difficulty
        if category_id and difficulty:
            similar = cls.objects.filter(
                Q(category_id=category_id) | Q(difficulty=difficulty),
                status__in=["pending", "approved", "generating"]
            ).first()
            if similar:
                return similar
        
        return None

    def increment_demand(self, user=None):
        """Increment demand count, optionally adding user context"""
        self.demand_count += 1
        if user:
            if "additional_requesters" not in self.conversation_context:
                self.conversation_context["additional_requesters"] = []
            self.conversation_context["additional_requesters"].append({
                "user_id": user.id,
                "email": user.email,
                "requested_at": str(self.updated_at)
            })
        self.save(update_fields=["demand_count", "conversation_context"])


class Certificate(models.Model):
    """Course completion certificate"""

    # Relationships
    user = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name="certificates",  # Never delete certificates
    )
    course = models.ForeignKey(
        Course, on_delete=models.PROTECT, related_name="certificates"
    )
    template = models.ForeignKey(
        CertificateTemplate, on_delete=models.SET_NULL, null=True, blank=True
    )

    # Certificate Details
    certificate_id = models.CharField(
        max_length=100, unique=True, db_index=True, editable=False
    )
    issued_date = models.DateTimeField(auto_now_add=True)

    # Completion Data
    completion_date = models.DateTimeField()
    final_score = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Final score percentage (0-100)",
    )
    total_xp_earned = models.IntegerField(default=0)
    time_spent_minutes = models.IntegerField(default=0)

    # Certificate File
    pdf_file = models.FileField(upload_to="certificates/%Y/%m/", blank=True, null=True)

    # Verification
    verification_code = models.CharField(
        max_length=64,
        unique=True,
        editable=False,
        help_text="SHA256 hash for verification",
    )
    is_revoked = models.BooleanField(
        default=False, help_text="Revoke certificate if course completion invalid"
    )
    revoked_reason = models.TextField(blank=True)
    revoked_date = models.DateTimeField(null=True, blank=True)

    # Metadata
    metadata = models.JSONField(
        default=dict,
        blank=True,
        help_text="Additional data: badges earned, milestones, etc.",
    )

    # Sharing
    is_public = models.BooleanField(
        default=True, help_text="Allow verification via public URL"
    )
    share_url = models.URLField(blank=True)
    download_count = models.IntegerField(default=0)

    class Meta:
        unique_together = [["user", "course"]]
        ordering = ["-issued_date"]
        indexes = [
            models.Index(fields=["certificate_id"]),
            models.Index(fields=["verification_code"]),
            models.Index(fields=["-issued_date"]),
        ]
        verbose_name = "Certificate"
        verbose_name_plural = "Certificates"

    def __str__(self):
        return f"Certificate {self.certificate_id} - {self.user.get_full_name()}"

    def save(self, *args, **kwargs):
        if not self.certificate_id:
            self.certificate_id = self._generate_certificate_id()
        if not self.verification_code:
            self.verification_code = self._generate_verification_code()
        if not self.share_url:
            from django.conf import settings

            base_url = getattr(settings, "FRONTEND_URL", "https://eusam.com")
            self.share_url = f"{base_url}/verify/{self.verification_code}"
        super().save(*args, **kwargs)

    def _generate_certificate_id(self):
        """Generate unique certificate ID"""
        import hashlib

        # Format: EUSAM-YYYY-XXXXXX
        year = timezone.now().year
        hash_input = f"{self.user.id}-{self.course.id}-{timezone.now().timestamp()}"
        hash_suffix = hashlib.md5(hash_input.encode()).hexdigest()[:6].upper()
        return f"EUSAM-{year}-{hash_suffix}"

    def _generate_verification_code(self):
        """Generate SHA256 verification code"""
        import hashlib

        hash_input = f"{self.certificate_id}-{self.user.email}-{self.course.id}"
        return hashlib.sha256(hash_input.encode()).hexdigest()

    def revoke(self, reason=""):
        """Revoke certificate"""
        self.is_revoked = True
        self.revoked_reason = reason
        self.revoked_date = timezone.now()
        self.save()


# ============================================================================
# COURSE BUNDLE MODELS
# ============================================================================


class CourseBundle(TimeStampedModel):
    """
    Course Bundle Model - Groups multiple courses recommended together by Masar AI.

    When Masar recommends multiple courses as a learning path, they are grouped
    into a bundle that can be enrolled in with a single action.
    """

    # Basic Information
    title = models.CharField(
        _("Bundle Title"), max_length=200,
        help_text="Auto-generated or custom bundle title"
    )
    title_ar = models.CharField(
        max_length=200, blank=True, verbose_name="Title (Arabic)"
    )
    description = models.TextField(
        _("Description"), blank=True,
        help_text="Why these courses are grouped together"
    )
    description_ar = models.TextField(blank=True, verbose_name="Description (Arabic)")

    # Relationships
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="course_bundles",
        verbose_name=_("User"),
        null=True,
        blank=True,
        help_text="NULL for official/curated bundles, set for personalized bundles"
    )
    courses = models.ManyToManyField(
        Course,
        related_name="bundles",
        verbose_name=_("Courses"),
        help_text="Courses included in this bundle"
    )

    # Classification
    is_official = models.BooleanField(
        default=False,
        help_text="Official bundles curated by USAM (shown on /bundles page)"
    )
    domain = models.CharField(
        max_length=50,
        blank=True,
        help_text="Learning domain: marketing, programming, ai, cybersecurity, business, uiux, data-analysis"
    )
    domain_ar = models.CharField(
        max_length=50,
        blank=True,
        verbose_name="Domain (Arabic)"
    )

    # Metadata
    skill_level = models.CharField(
        max_length=20,
        blank=True,
        help_text="Target skill level for this bundle"
    )
    learning_goal = models.TextField(
        blank=True,
        help_text="User's stated learning goal when bundle was created"
    )
    learning_outcomes = models.JSONField(
        default=list,
        blank=True,
        help_text="List of learning outcomes (EN)"
    )
    learning_outcomes_ar = models.JSONField(
        default=list,
        blank=True,
        help_text="List of learning outcomes (AR)"
    )
    estimated_hours = models.PositiveIntegerField(
        default=0,
        help_text="Estimated total hours to complete all courses"
    )
    ai_conversation_context = models.JSONField(
        default=dict,
        blank=True,
        help_text="Chat history that led to this bundle recommendation"
    )

    # Pricing
    pricing_type = models.CharField(
        _("Pricing Type"),
        max_length=20,
        choices=[('free', 'Free'), ('paid', 'Paid')],
        default='free'
    )
    price = models.DecimalField(
        _("Price"),
        max_digits=10,
        decimal_places=2,
        default=0.00,
        validators=[MinValueValidator(0)],
        help_text="Bundle price (0 for free bundles)"
    )
    currency = models.CharField(
        _("Currency"),
        max_length=3,
        choices=[('EGP', 'Egyptian Pound'), ('USD', 'US Dollar')],
        default='EGP'
    )

    # Status
    is_active = models.BooleanField(
        default=True,
        help_text="Whether this bundle is still relevant to the user"
    )
    is_official = models.BooleanField(
        default=False,
        help_text="Official bundle visible to everyone (not user-specific)"
    )
    show_on_landing = models.BooleanField(
        default=False,
        help_text="Display this bundle on the landing page"
    )
    enrolled_at = models.DateTimeField(
        auto_now_add=True,
        help_text="When the bundle was added to user's learning"
    )

    class Meta:
        verbose_name = _("Course Bundle")
        verbose_name_plural = _("Course Bundles")
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user", "-created_at"]),
            models.Index(fields=["is_active"]),
        ]

    def __str__(self):
        if self.user:
            return f"{self.title} for {self.user.get_full_name()}"
        return self.title

    def enroll_user_in_courses(self):
        """Create enrollments for all courses in the bundle"""
        enrollments_created = []
        for course in self.courses.all():
            _, created = CourseEnrollment.objects.get_or_create(
                user=self.user,
                course=course,
                defaults={
                    "status": "active",
                    "source": f"bundle_{self.id}"
                }
            )
            if created:
                enrollments_created.append(course.title)

        return enrollments_created

    def check_completion(self):
        """Check if the user has completed all courses in this bundle.

        If all courses are completed and the bundle hasn't already been
        marked done, emits bundle.completed with bundle_type='ai_personalized'.
        """
        if not self.user or not self.is_active:
            return False

        total = self.courses.count()
        if total == 0:
            return False

        completed = CourseEnrollment.objects.filter(
            user=self.user,
            course__in=self.courses.all(),
            status='completed',
        ).count()

        if completed >= total:
            self.is_active = False
            self.save(update_fields=['is_active'])

            try:
                from api.core.engines.event_bus import EventBus
                EventBus.emit(
                    'bundle.completed',
                    event_type='bundle.completed',
                    user=self.user,
                    bundle_title=self.title,
                    bundle_type='ai_personalized',
                    course_bundle_id=self.id,
                )
            except Exception:
                pass
            return True

        return False


# ============================================================================
# ASSESSMENT & CERTIFICATION MODELS
# ============================================================================


class CourseAssessment(models.Model):
    course = models.OneToOneField(Course, on_delete=models.CASCADE, related_name='assessment')

    # Configuration
    title = models.CharField(max_length=200, default="Final Assessment")
    title_ar = models.CharField(max_length=200, blank=True, default="الاختبار النهائي")
    description = models.TextField(blank=True)
    description_ar = models.TextField(blank=True)

    # Settings
    passing_score = models.PositiveIntegerField(
        default=70,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        help_text="Minimum percentage to pass"
    )
    max_attempts = models.PositiveIntegerField(default=3, help_text="0 = unlimited")
    time_limit_minutes = models.PositiveIntegerField(default=0, help_text="0 = no time limit")
    question_count = models.PositiveIntegerField(default=20, help_text="Number of questions presented per attempt")
    shuffle_questions = models.BooleanField(default=True)
    shuffle_options = models.BooleanField(default=True)
    show_correct_answers = models.BooleanField(default=True, help_text="Show correct answers after submission")

    # Status
    is_active = models.BooleanField(default=True)
    generated_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Course Assessment"
        verbose_name_plural = "Course Assessments"

    def __str__(self):
        return f"Assessment: {self.course.title}"


ITEM_VISIBILITY_CHOICES = [
    ("learner", "Learner"),
    ("instructor_only", "Instructor only"),
    ("internal", "Internal"),
]


class AssessmentQuestion(models.Model):
    QUESTION_TYPES = [
        ('mcq', 'Multiple Choice'),
        ('true_false', 'True/False'),
        ('multi_select', 'Multi-Select'),
    ]
    DIFFICULTY_CHOICES = [
        ('easy', 'Easy'),
        ('medium', 'Medium'),
        ('hard', 'Hard'),
    ]

    assessment = models.ForeignKey(CourseAssessment, on_delete=models.CASCADE, related_name='questions')
    source_card = models.ForeignKey(
        'Card', on_delete=models.SET_NULL, null=True, blank=True,
        related_name='assessment_questions',
        help_text="Card this question was derived from"
    )

    # Question content
    question_type = models.CharField(max_length=20, choices=QUESTION_TYPES, default='mcq')
    difficulty = models.CharField(max_length=10, choices=DIFFICULTY_CHOICES, default='medium')

    question_text = models.TextField()
    question_text_ar = models.TextField(blank=True)

    # Options stored as JSON array: [{"text": "...", "text_ar": "...", "is_correct": bool}]
    options = models.JSONField(default=list)

    # Explanation shown after answering
    explanation = models.TextField(blank=True)
    explanation_ar = models.TextField(blank=True)

    # Metadata
    topic = models.CharField(max_length=200, blank=True, help_text="Topic/concept being tested")
    points = models.PositiveIntegerField(default=1)
    order = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    # P20-A6: only "learner" rows reach learner endpoints. Existing rows keep "learner".
    visibility = models.CharField(
        max_length=20, choices=ITEM_VISIBILITY_CHOICES, default="learner", db_index=True,
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['order']
        verbose_name = "Assessment Question"
        verbose_name_plural = "Assessment Questions"

    def __str__(self):
        return f"Q{self.order}: {self.question_text[:80]}"


class AssessmentAttempt(models.Model):
    STATUS_CHOICES = [
        ('in_progress', 'In Progress'),
        ('submitted', 'Submitted'),
        ('passed', 'Passed'),
        ('failed', 'Failed'),
        ('expired', 'Expired'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='assessment_attempts')
    assessment = models.ForeignKey(CourseAssessment, on_delete=models.CASCADE, related_name='attempts')

    # Attempt data
    attempt_number = models.PositiveIntegerField(default=1)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='in_progress')

    # Questions presented in this attempt (ordered list of question IDs)
    questions_presented = models.JSONField(default=list, help_text="Ordered list of question IDs for this attempt")

    # Answers: {question_id: selected_option_index_or_list}
    answers = models.JSONField(default=dict, blank=True)

    # Results
    score = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    passed = models.BooleanField(null=True, blank=True)
    total_questions = models.PositiveIntegerField(default=0)
    correct_answers = models.PositiveIntegerField(default=0)

    # Timing
    started_at = models.DateTimeField(auto_now_add=True)
    submitted_at = models.DateTimeField(null=True, blank=True)
    time_spent_seconds = models.PositiveIntegerField(default=0)

    # AI Feedback
    feedback = models.TextField(blank=True, help_text="AI-generated feedback on performance")
    feedback_ar = models.TextField(blank=True)

    class Meta:
        ordering = ['-started_at']
        unique_together = [['user', 'assessment', 'attempt_number']]
        verbose_name = "Assessment Attempt"
        verbose_name_plural = "Assessment Attempts"

    def __str__(self):
        return f"{self.user.email} - Attempt {self.attempt_number} ({self.status})"


class H5PPackage(models.Model):
    """P27-08a: an uploaded H5P package. Draft until a human approves. Never served unless approved.

    Files live in a private folder (see services/h5p_package.py), never under MEDIA_ROOT.
    """

    STATUS_DRAFT = "draft"
    STATUS_APPROVED = "approved"
    STATUS_REJECTED = "rejected"
    STATUS_CHOICES = [(STATUS_DRAFT, "Draft"), (STATUS_APPROVED, "Approved"), (STATUS_REJECTED, "Rejected")]

    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="h5p_packages")
    title = models.CharField(max_length=200, blank=True)
    sha256 = models.CharField(max_length=64, db_index=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=STATUS_DRAFT, db_index=True)
    main_library = models.CharField(max_length=100, blank=True)
    library_list = models.JSONField(default=list, blank=True)
    licence = models.CharField(max_length=200, blank=True)
    source_url = models.CharField(max_length=500, blank=True)
    # Attribution carried from the package's own h5p.json (CC BY needs it). Empty when the package has none.
    package_licence = models.CharField(max_length=100, blank=True)
    author = models.CharField(max_length=300, blank=True)
    attribution_source = models.CharField(max_length=500, blank=True)
    licence_url = models.CharField(max_length=500, blank=True)
    reject_reasons = models.JSONField(default=list, blank=True)
    attested_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    reviewed_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    approved_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-id"]
        constraints = [models.UniqueConstraint(fields=["course", "sha256"], name="uniq_h5p_course_sha256")]

    def __str__(self):
        return f"H5P {self.pk} ({self.status})"


@receiver(post_delete, sender=H5PPackage)
def _remove_h5p_files(sender, instance, **kwargs):
    """Delete the unpacked files with the row (also when a course delete cascades). Runs after commit."""
    from services import h5p_package

    pid = instance.pk
    transaction.on_commit(lambda: shutil.rmtree(h5p_package.package_dir(pid), ignore_errors=True))


class InkStory(models.Model):
    """P27-09: a compiled ink story (inkjs JSON). Staff import it as a draft, a person publishes it.

    Served only while INK_STORY_ENABLED is on. Nothing here is AI-published.
    """

    STATUS_DRAFT = "draft"
    STATUS_PUBLISHED = "published"
    STATUS_CHOICES = [(STATUS_DRAFT, "Draft"), (STATUS_PUBLISHED, "Published")]

    title = models.CharField(max_length=200)
    compiled_json = models.JSONField()
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=STATUS_DRAFT, db_index=True)
    created_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-id"]

    def __str__(self):
        return f"Ink story {self.pk} ({self.status})"


class H5PXapiEvent(models.Model):
    """P27-08a: one xAPI statement a learner's player sent (written by P27-08c). Private learner data.

    Always self-reported. It never feeds mastery, BKT, FSRS, XP, certificates or gating.
    Listed in services/learner_data_registry.py.
    """

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="h5p_xapi_events")
    package = models.ForeignKey(H5PPackage, on_delete=models.CASCADE, related_name="xapi_events")
    verb_id = models.CharField(max_length=40)
    score_scaled = models.FloatField(null=True, blank=True)  # null = the statement had no score
    self_reported = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-id"]
        indexes = [models.Index(fields=["user", "package"], name="h5p_xapi_user_pkg_idx")]
