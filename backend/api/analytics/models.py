"""
Analytics Models - User behavior and platform analytics
"""

import uuid

from django.db import models
from django.conf import settings
from django.utils import timezone


class UserActivity(models.Model):
    """Track user activities for analytics"""

    ACTIVITY_TYPES = [
        ("login", "Login"),
        ("logout", "Logout"),
        ("course_view", "Course View"),
        ("card_reveal", "Card Reveal"),
        ("card_complete", "Card Complete"),
        ("course_enroll", "Course Enroll"),
        ("course_complete", "Course Complete"),
        ("quiz_attempt", "Quiz Attempt"),
        ("search", "Search"),
        ("profile_update", "Profile Update"),
        ("goal_set", "Goal Set"),
        ("coach_chat", "Coach Chat"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="activities"
    )

    activity_type = models.CharField(max_length=30, choices=ACTIVITY_TYPES)

    # Related object
    related_type = models.CharField(max_length=50, blank=True)
    related_id = models.PositiveIntegerField(null=True, blank=True)

    # Additional data
    metadata = models.JSONField(default=dict, blank=True)

    # Session tracking
    session_id = models.CharField(max_length=100, blank=True)

    # Device/Platform info
    platform = models.CharField(max_length=20, blank=True)  # web, ios, android
    device_type = models.CharField(max_length=20, blank=True)  # desktop, mobile, tablet

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user", "-created_at"]),
            models.Index(fields=["activity_type", "-created_at"]),
            models.Index(fields=["created_at"]),
        ]
        verbose_name = "User Activity"
        verbose_name_plural = "User Activities"

    def __str__(self):
        return f"{self.user.email} - {self.activity_type} at {self.created_at}"


class LearningEvent(models.Model):
    """One xAPI-style learning fact (ADR-P03-001). Append-only, ids and numbers only.

    Write through services.learning_events.emit(), which validates context and
    result. No learner free text is ever stored here.

    Retention: 400 days (owner ruling 2026-12-06), enforced by the management
    command prune_learning_events. Rows are deleted with the user:
    actor is a ForeignKey with on_delete=CASCADE (migration 0002 matches).
    """

    VERBS = [
        ("attempted", "Attempted"),
        ("answered", "Answered"),
        ("completed", "Completed"),
        ("mastered", "Mastered"),
        ("reviewed", "Reviewed"),
        ("hinted", "Hinted"),
        ("asked_ai", "Asked AI"),
        ("started_sim", "Started simulation"),
        ("decided", "Decided"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="learning_events",
    )
    verb = models.CharField(max_length=20, choices=VERBS)
    object_type = models.CharField(max_length=40)
    object_id = models.CharField(max_length=64)
    context = models.JSONField(default=dict, blank=True)
    result = models.JSONField(default=dict, blank=True)
    timestamp = models.DateTimeField(default=timezone.now)
    # Unique when set. Several rows may have no key (NULLs do not collide).
    dedupe_key = models.CharField(max_length=100, null=True, blank=True, unique=True)

    class Meta:
        ordering = ["-timestamp"]
        indexes = [
            models.Index(fields=["actor", "timestamp"], name="le_actor_ts_idx"),
            models.Index(
                fields=["object_type", "object_id"], name="le_object_idx"
            ),
        ]

    def save(self, *args, **kwargs):
        # Append-only: an existing row is never rewritten through the ORM.
        if not self._state.adding:
            raise ValueError("LearningEvent is append-only")
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.actor_id} {self.verb} {self.object_type}:{self.object_id}"


class LearnerDailyPresence(models.Model):
    """One row per learner per day: minutes the app was open and visible (P20-A1).

    Written by services.presence.record_heartbeat only when
    OPS_LIVE_TRACKING_ENABLED is on. Numbers and times only, no content.
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="daily_presence",
    )
    date = models.DateField()
    minutes = models.PositiveIntegerField(default=0)
    first_seen = models.DateTimeField()
    last_seen = models.DateTimeField()
    sessions = models.PositiveIntegerField(default=1)

    class Meta:
        ordering = ["-date"]
        constraints = [
            models.UniqueConstraint(fields=["user", "date"], name="ldp_user_date_uniq"),
        ]
        indexes = [models.Index(fields=["last_seen"], name="ldp_last_seen_idx")]

    def __str__(self):
        return f"{self.user_id} {self.date} {self.minutes}m"


class Segment(models.Model):
    """A saved learner filter (P20-A1 T3). `definition` is {"kind": ..., params}.

    Run it through services.segments; the definition is validated there, never trusted.
    System rows (is_system) are seeded by migration 0004 and are not edited by staff.
    """

    name = models.CharField(max_length=120, unique=True)
    definition = models.JSONField(default=dict)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    is_system = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class AtRiskSettings(models.Model):
    """P20-A1 T10: the one row (pk=1) holding the at-risk factors, weights and bands.

    `config` is validated and merged over the defaults in services.at_risk. Staff edit it
    through the API (super admin only, audited). No threshold lives in code except the defaults.
    """

    config = models.JSONField(default=dict)
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return "at-risk settings"


class Experiment(models.Model):
    """P27-15: an A/B experiment. variants is a list of 2 to 5 ids; the first is the control arm.

    A variant only changes presentation. At most one experiment per kind is running (partial unique
    constraint). Nothing is promoted automatically: `winner` is set by an admin and changes nothing else.
    """

    KINDS = [("card_variant", "Card variant"), ("hint_strategy", "Hint strategy")]
    STATUSES = [("draft", "Draft"), ("running", "Running"), ("stopped", "Stopped")]

    key = models.SlugField(max_length=60, unique=True)
    kind = models.CharField(max_length=20, choices=KINDS)
    variants = models.JSONField(default=list)
    status = models.CharField(max_length=10, choices=STATUSES, default="draft")
    winner = models.CharField(max_length=40, blank=True, default="")
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    started_at = models.DateTimeField(null=True, blank=True)
    stopped_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["kind"], condition=models.Q(status="running"), name="one_running_experiment_per_kind"
            )
        ]

    def __str__(self):
        return self.key


class ExperimentAssignment(models.Model):
    """P27-15: which arm a learner is in. Learner data: deleted with the user."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")
    experiment = models.ForeignKey(Experiment, on_delete=models.CASCADE, related_name="assignments")
    variant = models.CharField(max_length=40)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["user", "experiment"], name="uniq_experiment_user")]


class CourseAnalytics(models.Model):
    """Aggregated analytics for a course"""

    course = models.OneToOneField(
        "courses.Course", on_delete=models.CASCADE, related_name="analytics"
    )

    # Enrollment stats
    total_enrollments = models.PositiveIntegerField(default=0)
    active_enrollments = models.PositiveIntegerField(default=0)
    completion_rate = models.DecimalField(max_digits=5, decimal_places=2, default=0)

    # Engagement stats
    avg_time_to_complete = models.PositiveIntegerField(
        default=0, help_text="In minutes"
    )
    avg_progress_percentage = models.DecimalField(
        max_digits=5, decimal_places=2, default=0
    )

    # Card stats
    total_cards_revealed = models.PositiveIntegerField(default=0)
    total_cards_completed = models.PositiveIntegerField(default=0)
    avg_quiz_score = models.DecimalField(max_digits=5, decimal_places=2, default=0)

    # Rating stats
    total_reviews = models.PositiveIntegerField(default=0)
    avg_rating = models.DecimalField(max_digits=3, decimal_places=2, default=0)

    # Time series data (daily snapshots)
    daily_stats = models.JSONField(default=list, help_text="List of daily stat objects")

    last_updated = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Course Analytics"
        verbose_name_plural = "Course Analytics"

    def __str__(self):
        return f"Analytics: {self.course.title}"


class UserLearningStats(models.Model):
    """Aggregated learning stats for a user"""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="learning_stats",
    )

    # Time tracking
    total_learning_minutes = models.PositiveIntegerField(default=0)
    weekly_learning_minutes = models.PositiveIntegerField(default=0)
    monthly_learning_minutes = models.PositiveIntegerField(default=0)

    # Course stats
    courses_enrolled = models.PositiveIntegerField(default=0)
    courses_completed = models.PositiveIntegerField(default=0)
    courses_in_progress = models.PositiveIntegerField(default=0)

    # Card stats
    total_cards_revealed = models.PositiveIntegerField(default=0)
    total_cards_completed = models.PositiveIntegerField(default=0)
    total_quizzes_passed = models.PositiveIntegerField(default=0)

    # Streak stats
    current_streak = models.PositiveIntegerField(default=0)
    longest_streak = models.PositiveIntegerField(default=0)

    # XP stats
    total_xp = models.PositiveIntegerField(default=0)
    current_level = models.PositiveIntegerField(default=1)

    # Activity heatmap (last 365 days)
    activity_heatmap = models.JSONField(
        default=dict, help_text="Date -> activity count mapping"
    )

    # Preferred learning times
    preferred_hours = models.JSONField(default=dict, help_text="Hour -> count mapping")

    last_updated = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "User Learning Stats"
        verbose_name_plural = "User Learning Stats"

    def __str__(self):
        return f"Stats: {self.user.email}"


class PlatformMetrics(models.Model):
    """Platform-wide metrics (singleton)"""

    # User metrics
    total_users = models.PositiveIntegerField(default=0)
    active_users_today = models.PositiveIntegerField(default=0)
    active_users_weekly = models.PositiveIntegerField(default=0)
    active_users_monthly = models.PositiveIntegerField(default=0)

    # Course metrics
    total_courses = models.PositiveIntegerField(default=0)
    total_enrollments = models.PositiveIntegerField(default=0)
    total_completions = models.PositiveIntegerField(default=0)

    # Engagement metrics
    total_xp_awarded = models.PositiveIntegerField(default=0)
    total_badges_earned = models.PositiveIntegerField(default=0)
    total_cards_revealed = models.PositiveIntegerField(default=0)

    # Revenue metrics (if applicable)
    total_revenue = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    # Timestamp
    calculated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Platform Metrics"
        verbose_name_plural = "Platform Metrics"

    def __str__(self):
        return f"Platform Metrics (as of {self.calculated_at})"
