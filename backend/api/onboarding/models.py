"""
Onboarding & AI Course Recommendation Models
"""

from django.db import models
from django.contrib.postgres.fields import ArrayField
from api.core.models import TimeStampedModel
from api.users.models import User
from api.courses.models import Course


class OnboardingQuiz(TimeStampedModel):
    """Stores user's onboarding quiz responses."""

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="onboarding_quiz")

    # Raw quiz answers stored as JSON
    responses = models.JSONField(
        default=dict,
        help_text="Full quiz responses {question_id: answer}",
    )

    # Derived profile from quiz analysis
    skill_level = models.CharField(
        max_length=20,
        choices=[("beginner", "Beginner"), ("intermediate", "Intermediate"), ("advanced", "Advanced")],
        blank=True,
    )
    experience_type = models.CharField(
        max_length=30,
        choices=[
            ("none", "No Experience"),
            ("self_taught", "Self-Taught"),
            ("academic", "Academic"),
            ("professional", "Professional"),
        ],
        blank=True,
    )
    primary_goal = models.CharField(
        max_length=50,
        choices=[
            ("career_change", "Career Change"),
            ("skill_upgrade", "Skill Upgrade"),
            ("hobby", "Personal Interest"),
            ("certification", "Certification"),
            ("freelancing", "Start Freelancing"),
            ("startup", "Build a Startup"),
        ],
        blank=True,
    )
    hours_per_week = models.PositiveIntegerField(default=5, help_text="Available hours per week")
    learning_pace = models.CharField(
        max_length=20,
        choices=[("self_paced", "Self-Paced"), ("structured", "Structured"), ("intensive", "Intensive")],
        blank=True,
    )
    preferred_style = models.CharField(
        max_length=20,
        choices=[("hands_on", "Hands-on Practice"), ("reading", "Reading"), ("video", "Video"), ("mixed", "Mixed")],
        blank=True,
    )
    selected_domain = models.CharField(max_length=50, blank=True, help_text="User's chosen domain/field")
    specific_interests = models.JSONField(default=list, help_text="Specific topics of interest")

    # Status
    is_completed = models.BooleanField(default=False)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "Onboarding Quiz"
        verbose_name_plural = "Onboarding Quizzes"

    def __str__(self):
        return f"{self.user.email} - {self.skill_level or 'incomplete'}"


class LearningPath(TimeStampedModel):
    """AI-generated personalized learning path."""

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="learning_paths")
    quiz = models.ForeignKey(OnboardingQuiz, on_delete=models.SET_NULL, null=True, blank=True)

    # Path metadata
    title = models.CharField(max_length=200, help_text="e.g., 'Full-Stack Web Developer Path'")
    title_ar = models.CharField(max_length=200, blank=True)
    description = models.TextField(blank=True)
    description_ar = models.TextField(blank=True)
    goal_summary = models.TextField(help_text="AI-generated goal statement")
    goal_summary_ar = models.TextField(blank=True)

    # Path structure: [{phase, title, courses: [{course_id, order, reason, reason_ar}]}]
    path_data = models.JSONField(
        default=list,
        help_text="Structured path: phases with ordered courses and justifications",
    )

    # Estimates
    estimated_weeks = models.PositiveIntegerField(default=0)
    total_courses = models.PositiveIntegerField(default=0)
    total_hours = models.PositiveIntegerField(default=0)

    # Status
    is_active = models.BooleanField(default=True, help_text="Currently active path for this user")
    is_accepted = models.BooleanField(default=False, help_text="User accepted this path")
    progress_percentage = models.FloatField(default=0)

    # Path type
    path_type = models.CharField(
        max_length=20,
        choices=[
            ("recommended", "AI Recommended"),
            ("fast_track", "Fast Track"),
            ("comprehensive", "Comprehensive"),
        ],
        default="recommended",
    )

    class Meta:
        ordering = ["-is_active", "-created_at"]
        indexes = [
            models.Index(fields=["user", "is_active"]),
        ]

    def __str__(self):
        return f"{self.user.email} - {self.title}"

    def update_progress(self):
        """Recalculate progress based on enrolled/completed courses."""
        from api.courses.models import CourseEnrollment

        if not self.path_data:
            return

        course_ids = []
        for phase in self.path_data:
            for item in phase.get("courses", []):
                course_ids.append(item["course_id"])

        if not course_ids:
            return

        completed = CourseEnrollment.objects.filter(
            user=self.user, course_id__in=course_ids, status="completed"
        ).count()

        self.progress_percentage = (completed / len(course_ids)) * 100
        self.save(update_fields=["progress_percentage"])


class CourseRelationship(models.Model):
    """Defines relationships between courses (prerequisites, alternatives, complementary)."""

    RELATIONSHIP_TYPES = [
        ("prerequisite", "Prerequisite"),
        ("alternative", "Alternative"),
        ("complementary", "Complementary"),
        ("next_step", "Next Step"),
    ]

    source_course = models.ForeignKey(
        Course, on_delete=models.CASCADE, related_name="outgoing_relationships"
    )
    target_course = models.ForeignKey(
        Course, on_delete=models.CASCADE, related_name="incoming_relationships"
    )
    relationship_type = models.CharField(max_length=20, choices=RELATIONSHIP_TYPES)
    strength = models.FloatField(default=1.0, help_text="0-1 strength of relationship")

    class Meta:
        unique_together = ["source_course", "target_course", "relationship_type"]

    def __str__(self):
        return f"{self.source_course.title} --[{self.relationship_type}]--> {self.target_course.title}"


# ============================================================================
# ONBOARDING PROGRESS TRACKING
# ============================================================================


class OnboardingProgress(TimeStampedModel):
    """Tracks a user's progress through the onboarding flow."""

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="onboarding_progress")
    current_step = models.CharField(max_length=50, default="profile_setup")
    completed_steps = models.JSONField(default=list, blank=True)
    is_completed = models.BooleanField(default=False)
    skipped = models.BooleanField(default=False)

    class Meta:
        verbose_name = "Onboarding Progress"
        verbose_name_plural = "Onboarding Progress"

    def __str__(self):
        return f"Onboarding: {self.user.email} ({'done' if self.is_completed else self.current_step})"


# ============================================================================
# TOUR CONFIGURATION MODELS (Phase 3)
# ============================================================================


class OnboardingStep(TimeStampedModel):
    """
    Dynamic tour step configuration for admin-managed onboarding tours.
    Supports A/B testing and multi-language content.
    """

    class Meta:
        verbose_name = "Onboarding Step"
        verbose_name_plural = "Onboarding Steps"
        ordering = ["order", "created_at"]
        indexes = [
            models.Index(fields=["tour_name", "order"]),
            models.Index(fields=["is_active", "tour_name"]),
        ]

    # Tour identification
    tour_name = models.CharField(
        max_length=100,
        help_text="e.g., 'landing_page', 'dashboard', 'simulations'"
    )

    # Step ordering
    order = models.PositiveIntegerField(default=1, help_text="Step order within tour")

    # A/B Testing support
    variant = models.CharField(
        max_length=50,
        default="control",
        help_text="A/B test variant name (e.g., 'control', 'variant_a', 'variant_b')"
    )
    is_active = models.BooleanField(default=True, help_text="Enable/disable this step")

    # Content (bilingual)
    title = models.CharField(max_length=200, help_text="English title")
    title_ar = models.CharField(max_length=200, blank=True, help_text="Arabic title")
    description = models.TextField(help_text="English description")
    description_ar = models.TextField(blank=True, help_text="Arabic description")

    # Target element for spotlight
    target_selector = models.CharField(
        max_length=200,
        blank=True,
        help_text="CSS selector for target element (e.g., '.hero-section')"
    )

    # Masar character configuration
    masar_expression = models.CharField(
        max_length=50,
        default="happy",
        choices=[
            ("idle", "Idle"),
            ("happy", "Happy"),
            ("excited", "Excited"),
            ("thinking", "Thinking"),
            ("waving", "Waving"),
            ("celebrating", "Celebrating"),
            ("surprised", "Surprised"),
            ("confused", "Confused"),
            ("empathetic", "Empathetic"),
            ("proud", "Proud"),
            ("concerned", "Concerned"),
        ],
        help_text="Masar expression for this step"
    )
    masar_gesture = models.CharField(
        max_length=50,
        default="idle",
        choices=[
            ("idle", "Idle"),
            ("waving", "Waving"),
            ("pointing_up", "Pointing Up"),
            ("pointing_right", "Pointing Right"),
            ("thumbs_up", "Thumbs Up"),
            ("peace_sign", "Peace Sign"),
            ("clapping", "Clapping"),
            ("thinking", "Thinking"),
            ("presenting", "Presenting"),
            ("high_five", "High Five"),
        ],
        help_text="Masar gesture for this step"
    )

    # Step behavior
    NEXT_TRIGGER_CHOICES = [
        ("manual", "Manual - User clicks Next"),
        ("auto", "Auto - Advance after delay"),
        ("action_complete", "Action - User performs action"),
    ]
    next_trigger = models.CharField(
        max_length=20,
        choices=NEXT_TRIGGER_CHOICES,
        default="manual",
        help_text="How to advance to next step"
    )
    auto_advance_delay = models.PositiveIntegerField(
        default=3000,
        help_text="Auto-advance delay in ms (only for 'auto' trigger)"
    )

    # Spotlight configuration
    spotlight_padding = models.PositiveIntegerField(
        default=16,
        help_text="Padding around target element in pixels"
    )

    TOOLTIP_POSITION_CHOICES = [
        ("top", "Top"),
        ("bottom", "Bottom"),
        ("left", "Left"),
        ("right", "Right"),
        ("auto", "Auto-detect"),
    ]
    tooltip_position = models.CharField(
        max_length=10,
        choices=TOOLTIP_POSITION_CHOICES,
        default="auto",
        help_text="Tooltip position relative to target"
    )

    # Action hint (for action_complete trigger)
    action_hint = models.CharField(
        max_length=100,
        blank=True,
        help_text="Hint shown when waiting for user action"
    )

    # Media (optional)
    media_type = models.CharField(
        max_length=10,
        blank=True,
        choices=[("image", "Image"), ("video", "Video"), ("gif", "GIF")],
        help_text="Optional media type"
    )
    media_url = models.URLField(
        blank=True,
        help_text="URL for media content"
    )

    # Analytics tracking
    views_count = models.PositiveIntegerField(default=0, help_text="Number of times step was viewed")
    completions_count = models.PositiveIntegerField(default=0, help_text="Number of times step was completed")
    skips_count = models.PositiveIntegerField(default=0, help_text="Number of times step was skipped")

    # Metadata
    notes = models.TextField(blank=True, help_text="Admin notes for this step")
    tags = ArrayField(
        models.CharField(max_length=50),
        default=list,
        blank=True,
        help_text="Tags for filtering steps"
    )

    def __str__(self):
        return f"{self.tour_name} - Step {self.order} ({self.variant})"

    def increment_view(self):
        """Increment view count and save."""
        self.views_count = models.F("views_count") + 1
        self.save(update_fields=["views_count"])

    def increment_completion(self):
        """Increment completion count and save."""
        self.completions_count = models.F("completions_count") + 1
        self.save(update_fields=["completions_count"])

    def increment_skip(self):
        """Increment skip count and save."""
        self.skips_count = models.F("skips_count") + 1
        self.save(update_fields=["skips_count"])


class TourAnalytics(TimeStampedModel):
    """
    Analytics for tour performance tracking.
    Tracks completion rates, drop-off points, and A/B test results.
    """

    class Meta:
        verbose_name = "Tour Analytics"
        verbose_name_plural = "Tour Analytics"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["tour_name", "-created_at"]),
            models.Index(fields=["variant", "-created_at"]),
        ]

    tour_name = models.CharField(max_length=100, help_text="Name of the tour")
    variant = models.CharField(max_length=50, default="control", help_text="A/B test variant")

    # User session tracking
    user = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True,
        help_text="User who took the tour (optional)"
    )
    session_id = models.CharField(max_length=100, blank=True)

    # Tour progress
    started_at = models.DateTimeField(auto_now_add=True, null=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    last_step_index = models.PositiveIntegerField(default=0)
    total_steps = models.PositiveIntegerField(default=0)

    # Completion status
    COMPLETION_STATUS_CHOICES = [
        ("completed", "Completed"),
        ("skipped", "Skipped"),
        ("dropped", "Dropped"),
        ("incomplete", "Incomplete"),
    ]
    status = models.CharField(
        max_length=20,
        choices=COMPLETION_STATUS_CHOICES,
        default="incomplete"
    )

    # Timing metrics
    total_duration_seconds = models.PositiveIntegerField(default=0)
    avg_time_per_step = models.FloatField(default=0)

    # Step-by-step breakdown
    step_progress = models.JSONField(
        default=dict,
        help_text="Step index -> {viewed_at, completed_at, duration}"
    )

    # Metadata
    device_type = models.CharField(max_length=20, blank=True)
    platform = models.CharField(max_length=20, blank=True)
    language = models.CharField(max_length=10, default="en")

    def __str__(self):
        return f"{self.tour_name} - {self.status} ({self.variant})"

    def record_step_view(self, step_index: int):
        """Record when a step was viewed."""
        if "step_progress" not in self.step_progress:
            self.step_progress = {}

        step_key = str(step_index)
        if step_key not in self.step_progress:
            self.step_progress[step_key] = {
                "viewed_at": self.started_at.isoformat(),
            }

    def record_step_complete(self, step_index: int):
        """Record when a step was completed."""
        if "step_progress" not in self.step_progress:
            self.step_progress = {}

        step_key = str(step_index)
        if step_key in self.step_progress:
            self.step_progress[step_key]["completed_at"] = self.completed_at.isoformat() if self.completed_at else None


class TourConfig(TimeStampedModel):
    """
    Global tour configuration settings.
    Controls when tours are shown and their default behavior.
    """

    class Meta:
        verbose_name = "Tour Config"
        verbose_name_plural = "Tour Configs"

    # Tour enablement
    tours_enabled = models.BooleanField(default=True, help_text="Enable/disable all tours")
    first_login_tour_enabled = models.BooleanField(default=True, help_text="Show tour on first login")
    periodic_tour_enabled = models.BooleanField(default=False, help_text="Show tours periodically")

    # Frequency settings
    days_between_tours = models.PositiveIntegerField(
        default=30,
        help_text="Days between showing tours again"
    )

    # A/B Testing settings
    ab_test_enabled = models.BooleanField(default=False, help_text="Enable A/B testing for tours")
    ab_test_variant = models.CharField(
        max_length=50,
        default="control",
        help_text="Current A/B test variant"
    )

    # Default step settings
    default_auto_advance_delay = models.PositiveIntegerField(
        default=3000,
        help_text="Default auto-advance delay in ms"
    )
    default_spotlight_padding = models.PositiveIntegerField(
        default=16,
        help_text="Default spotlight padding in pixels"
    )

    # Analytics settings
    track_tour_analytics = models.BooleanField(default=True, help_text="Track tour analytics")
    track_step_interactions = models.BooleanField(default=True, help_text="Track step views/completions")

    # Metadata
    notes = models.TextField(blank=True)

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    @classmethod
    def load(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj

    def __str__(self):
        return "Tour Configuration"