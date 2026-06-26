# FILE: backend/api/courses/models.py

"""
Course Management Models - USAM Platform
Supports card-based gamified learning with video, documents, and interactive content
"""

from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils.translation import gettext_lazy as _
from api.core.models import TimeStampedModel
from api.users.models import User
from django.utils import timezone

# ============================================================================
# COURSE STRUCTURE MODELS
# ============================================================================


class CourseCategory(models.Model):
    """
    Hierarchical course categorization (e.g., 'Freelancing' > 'Niche Finding')
    """

    name = models.CharField(_("Category Name"), max_length=100)
    slug = models.SlugField(_("Slug"), unique=True, max_length=120)
    parent = models.ForeignKey(
        "self",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="subcategories",
        verbose_name=_("Parent Category"),
    )
    description = models.TextField(_("Description"), blank=True)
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
    slug = models.SlugField(_("Slug"), unique=True, max_length=220, db_index=True)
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
        help_text="Recommended: 1200x675px (16:9 ratio)",
    )
    cover_image = models.ImageField(
        _("Cover Image"),
        upload_to="courses/covers/",
        blank=True,
        null=True,
        help_text="Hero image for course detail page",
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

    # Instructor Information
    instructor = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name="courses_taught",
        verbose_name=_("Instructor"),
    )
    instructor_bio = models.TextField(_("Instructor Bio"), blank=True)

    # Pricing
    pricing_type = models.CharField(
        _("Pricing Type"), max_length=20, choices=PRICING_TYPE_CHOICES, default="free"
    )
    price = models.DecimalField(
        _("Price"),
        max_digits=10,
        decimal_places=2,
        default=0.00,
        validators=[MinValueValidator(0)],
        help_text="One-time purchase price (0 for free courses)",
    )

    # Status & Publishing
    status = models.CharField(
        _("Status"), max_length=20, choices=STATUS_CHOICES, default="draft"
    )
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

    class Meta:
        verbose_name = _("Course")
        verbose_name_plural = _("Courses")
        ordering = ["-is_featured", "-published_at", "-created_at"]
        indexes = [
            models.Index(fields=["status", "is_featured"]),
            models.Index(fields=["category", "difficulty"]),
            models.Index(fields=["slug"]),
        ]

    def __str__(self):
        return f"{self.title} ({self.get_difficulty_display()})"

    def calculate_totals(self):
        """Recalculate total_cards and total_points from all cards"""
        cards = self.cards.filter(is_active=True)
        self.total_cards = cards.count()
        self.total_points = sum(card.points for card in cards)
        self.save(update_fields=["total_cards", "total_points"])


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
        """,
    )

    # Gamification
    points = models.PositiveIntegerField(
        _("Points"),
        default=10,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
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
        ]

    def __str__(self):
        return f"{self.course.title} - {self.get_card_type_display()}: {self.title}"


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
        """Recalculate progress based on revealed cards"""
        total_cards = self.course.cards.filter(is_active=True).count()
        if total_cards > 0:
            revealed = self.card_progress.filter(is_revealed=True).count()
            self.cards_revealed = revealed
            self.progress_percentage = (revealed / total_cards) * 100

            # Calculate points
            revealed_cards = self.card_progress.filter(is_revealed=True).select_related(
                "card"
            )
            self.points_earned = sum(cp.card.points for cp in revealed_cards)

            # Check completion
            if self.progress_percentage >= 100 and self.status != "completed":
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


class CertificateTemplate(TimeStampedModel):
    """
    Template for course completion certificates.
    Defines the visual layout and content of certificates.
    """

    ORIENTATION_CHOICES = [
        ("landscape", _("Landscape")),
        ("portrait", _("Portrait")),
    ]

    name = models.CharField(_("Template Name"), max_length=100, unique=True)
    is_default = models.BooleanField(_("Default Template"), default=False)
    is_active = models.BooleanField(_("Active"), default=True)

    # Layout Settings
    orientation = models.CharField(
        _("Orientation"),
        max_length=20,
        choices=ORIENTATION_CHOICES,
        default="landscape",
    )

    # Colors (hex format)
    primary_color = models.CharField(
        _("Primary Color"), max_length=7, default="#1a365d"
    )
    secondary_color = models.CharField(
        _("Secondary Color"), max_length=7, default="#2c5282"
    )
    accent_color = models.CharField(_("Accent Color"), max_length=7, default="#ed8936")
    text_color = models.CharField(_("Text Color"), max_length=7, default="#1a202c")

    # Certificate Text
    title_text = models.CharField(
        _("Certificate Title"), max_length=100, default="Certificate of Completion"
    )
    subtitle_text = models.CharField(
        _("Subtitle"), max_length=200, blank=True, default="This is to certify that"
    )
    completion_text = models.CharField(
        _("Completion Text"),
        max_length=200,
        default="has successfully completed the course",
    )

    # Branding
    logo_url = models.URLField(
        _("Logo URL"), blank=True, help_text="URL to logo image for certificate"
    )
    signature_text = models.CharField(
        _("Signature Text"), max_length=100, default="E-USAM Team"
    )
    signature_image_url = models.URLField(_("Signature Image URL"), blank=True)

    # Background
    background_image_url = models.URLField(_("Background Image URL"), blank=True)
    border_style = models.CharField(_("Border Style"), max_length=20, default="classic")

    class Meta:
        verbose_name = _("Certificate Template")
        verbose_name_plural = _("Certificate Templates")
        ordering = ["-is_default", "name"]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        # Ensure only one default template
        if self.is_default:
            CertificateTemplate.objects.filter(is_default=True).update(is_default=False)
        super().save(*args, **kwargs)


class Certificate(TimeStampedModel):
    """
    Generated certificate for a user completing a course.
    """

    enrollment = models.OneToOneField(
        CourseEnrollment,
        on_delete=models.CASCADE,
        related_name="certificate",
        verbose_name=_("Enrollment"),
    )
    template = models.ForeignKey(
        CertificateTemplate,
        on_delete=models.PROTECT,
        related_name="certificates",
        verbose_name=_("Template"),
    )

    # Certificate Details
    certificate_id = models.CharField(
        _("Certificate ID"),
        max_length=50,
        unique=True,
        help_text="Unique identifier for verification",
    )
    issued_at = models.DateTimeField(_("Issued At"), auto_now_add=True)

    # PDF Storage
    pdf_file = models.FileField(
        _("PDF File"), upload_to="certificates/", blank=True, null=True
    )

    # Verification
    is_valid = models.BooleanField(_("Valid"), default=True)
    revoked_at = models.DateTimeField(_("Revoked At"), null=True, blank=True)
    revoke_reason = models.TextField(_("Revoke Reason"), blank=True)

    class Meta:
        verbose_name = _("Certificate")
        verbose_name_plural = _("Certificates")
        ordering = ["-issued_at"]
        indexes = [
            models.Index(fields=["certificate_id"]),
            models.Index(fields=["enrollment", "is_valid"]),
        ]

    def __str__(self):
        return f"Certificate #{self.certificate_id} - {self.enrollment.user.email}"

    def get_verification_url(self):
        """Generate verification URL for this certificate."""
        from django.urls import reverse

        return f"/certificates/verify/{self.certificate_id}/"
