"""
Gamification Models - XP, Badges, Levels, Streaks, Challenges
"""

import hashlib
import json

from django.core.exceptions import ValidationError
from django.db import models
from django.conf import settings


class Badge(models.Model):
    """Achievement badges users can earn"""

    BADGE_TYPES = [
        ("achievement", "Achievement"),
        ("milestone", "Milestone"),
        ("streak", "Streak"),
        ("special", "Special"),
    ]

    CRITERIA_TYPES = [
        ("courses_completed", "Courses Completed"),
        ("total_xp", "Total XP"),
        ("streak_days", "Streak Days"),
        ("cards_completed", "Cards Completed"),
        ("level_reached", "Level Reached"),
        # Phase 1: Simulation criteria
        ("simulations_completed", "Simulations Completed"),
        ("simulation_grade_a", "Simulation A Grades"),
        ("simulation_domains", "Domains Practiced"),
        # P03-S2-T03: awarded by an AchievementRule, never by criteria_value
        ("evidence_rule", "Evidence rule"),
    ]

    RARITY_CHOICES = [
        ("common", "Common"),
        ("rare", "Rare"),
        ("epic", "Epic"),
        ("legendary", "Legendary"),
    ]

    title = models.CharField(max_length=100)
    title_ar = models.CharField(max_length=100, blank=True)
    description = models.TextField()
    description_ar = models.TextField(blank=True)

    icon = models.CharField(max_length=50, help_text="Emoji or icon name")
    color_hex = models.CharField(max_length=7, default="#FFD700")
    rarity = models.CharField(
        max_length=20,
        choices=RARITY_CHOICES,
        default="common",
        help_text="Badge rarity affects visual style and prestige",
    )
    badge_type = models.CharField(
        max_length=20, choices=BADGE_TYPES, default="achievement"
    )

    # Criteria to earn this badge
    criteria_type = models.CharField(max_length=30, choices=CRITERIA_TYPES)
    criteria_value = models.PositiveIntegerField(
        help_text="Threshold value for criteria"
    )

    xp_reward = models.PositiveIntegerField(default=0)

    active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["badge_type", "title"]
        verbose_name = "Badge"
        verbose_name_plural = "Badges"
        indexes = [
            models.Index(fields=["badge_type"]),
            models.Index(fields=["badge_type", "active"]),
        ]

    def __str__(self):
        return self.title


class UserBadge(models.Model):
    """Badge earned by a user"""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="badges"
    )
    badge = models.ForeignKey(
        Badge, on_delete=models.CASCADE, related_name="user_badges"
    )

    earned_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ["user", "badge"]
        ordering = ["-earned_at"]
        verbose_name = "User Badge"
        verbose_name_plural = "User Badges"

    def __str__(self):
        return f"{self.user.email} - {self.badge.title}"


class XPTransaction(models.Model):
    """XP transaction log for users"""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="xp_transactions",
    )

    amount = models.IntegerField(
        help_text="XP amount (positive for earn, negative for spend)"
    )
    source = models.CharField(
        max_length=50, help_text="Source of XP (e.g., 'course_complete')"
    )
    description = models.CharField(max_length=200, blank=True)

    source_type = models.CharField(max_length=30, blank=True, default="")
    source_id = models.PositiveIntegerField(default=0)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "XP Transaction"
        verbose_name_plural = "XP Transactions"
        constraints = [
            models.UniqueConstraint(
                fields=["user", "source", "source_type", "source_id"],
                name="unique_xp_transaction_per_source",
            )
        ]

    def __str__(self):
        return f"{self.user.email}: {self.amount} XP from {self.source}"


class Challenge(models.Model):
    """Time-limited challenges for users"""

    CHALLENGE_TYPES = [
        ("daily", "Daily"),
        ("weekly", "Weekly"),
        ("monthly", "Monthly"),
        ("special", "Special Event"),
    ]

    title = models.CharField(max_length=200)
    title_ar = models.CharField(max_length=200, blank=True)
    description = models.TextField()
    description_ar = models.TextField(blank=True)

    challenge_type = models.CharField(
        max_length=20, choices=CHALLENGE_TYPES, default="daily"
    )

    # Requirements
    target_count = models.PositiveIntegerField(help_text="Number of actions required")
    action_type = models.CharField(
        max_length=50, help_text="Type of action (e.g., 'complete_cards')"
    )

    # Rewards
    xp_reward = models.PositiveIntegerField(default=50)

    # Timing
    starts_at = models.DateTimeField()
    ends_at = models.DateTimeField()

    active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-starts_at"]
        verbose_name = "Challenge"
        verbose_name_plural = "Challenges"

    def __str__(self):
        return f"{self.get_challenge_type_display()}: {self.title}"


class UserChallenge(models.Model):
    """User's progress on a challenge"""

    STATUS_CHOICES = [
        ("active", "Active"),
        ("completed", "Completed"),
        ("expired", "Expired"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="challenges"
    )
    challenge = models.ForeignKey(
        Challenge, on_delete=models.CASCADE, related_name="user_challenges"
    )

    progress = models.PositiveIntegerField(default=0)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="active")

    started_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        unique_together = ["user", "challenge"]
        ordering = ["-started_at"]
        verbose_name = "User Challenge"
        verbose_name_plural = "User Challenges"

    def __str__(self):
        return f"{self.user.email} - {self.challenge.title} ({self.progress}/{self.challenge.target_count})"


class GlobalChallenge(models.Model):
    """
    Platform-wide competition events managed from Admin Dashboard.
    Extends the basic Challenge model with scheduling, rewards, eligibility, and live tracking.
    """

    STATUS_CHOICES = [
        ("draft", "Draft"),
        ("scheduled", "Scheduled"),
        ("active", "Active"),
        ("paused", "Paused"),
        ("completed", "Completed"),
        ("cancelled", "Cancelled"),
    ]

    RECURRENCE_CHOICES = [
        ("none", "One-time"),
        ("daily", "Daily"),
        ("weekly", "Weekly"),
        ("monthly", "Monthly"),
    ]

    ACTION_TYPE_CHOICES = [
        ("complete_courses", "Complete Courses"),
        ("complete_bundles", "Complete Bundles"),
        ("complete_roadmap", "Complete a Roadmap"),
        ("earn_certificates", "Earn Certificates"),
        ("reach_xp", "Reach XP Target"),
        ("maintain_streak", "Maintain Streak"),
        ("complete_simulations", "Complete Simulations"),
        ("complete_domain", "Complete a Domain"),
        ("earn_badges", "Earn Badges"),
        ("complete_cards", "Complete Cards"),
        ("custom", "Custom"),
    ]

    VISIBILITY_CHOICES = [
        ("public", "Public — All Users"),
        ("enrolled", "Enrolled Users Only"),
        ("invited", "Invited Users Only"),
    ]

    # Basic info
    title = models.CharField(max_length=255)
    title_ar = models.CharField(max_length=255, blank=True)
    description = models.TextField()
    description_ar = models.TextField(blank=True)
    icon = models.CharField(max_length=50, default="🏆", help_text="Emoji or icon")
    cover_color = models.CharField(max_length=7, default="#0d9488")

    # Challenge goal
    action_type = models.CharField(max_length=50, choices=ACTION_TYPE_CHOICES)
    target_count = models.PositiveIntegerField(help_text="Target number to achieve")
    custom_rule = models.TextField(blank=True, help_text="Custom rule description for 'custom' type")

    # Scheduling
    starts_at = models.DateTimeField()
    ends_at = models.DateTimeField()
    timezone = models.CharField(max_length=50, default="UTC")
    registration_opens_at = models.DateTimeField(null=True, blank=True)
    registration_closes_at = models.DateTimeField(null=True, blank=True)
    recurrence = models.CharField(max_length=20, choices=RECURRENCE_CHOICES, default="none")

    # Status
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="draft")

    # Eligibility
    visibility = models.CharField(max_length=20, choices=VISIBILITY_CHOICES, default="public")
    min_level = models.PositiveIntegerField(default=0, help_text="Minimum user level to participate")
    max_participants = models.PositiveIntegerField(default=0, help_text="0 = unlimited")

    # Rewards
    xp_reward = models.PositiveIntegerField(default=100)
    badge_reward = models.ForeignKey(
        Badge, null=True, blank=True, on_delete=models.SET_NULL, related_name="challenge_rewards"
    )
    reward_title = models.CharField(max_length=100, blank=True, help_text="Special title awarded to winners")
    reward_description = models.TextField(blank=True)

    # Meta
    featured = models.BooleanField(default=False)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="created_challenges"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-featured", "-starts_at"]
        verbose_name = "Global Challenge"
        verbose_name_plural = "Global Challenges"
        indexes = [
            models.Index(fields=["status", "starts_at"]),
            models.Index(fields=["status", "ends_at"]),
        ]

    def __str__(self):
        return f"[{self.get_status_display()}] {self.title}"

    @property
    def is_active(self):
        from django.utils import timezone as tz
        now = tz.now()
        return self.status == "active" and self.starts_at <= now <= self.ends_at

    @property
    def is_registration_open(self):
        from django.utils import timezone as tz
        now = tz.now()
        if self.registration_opens_at and self.registration_closes_at:
            return self.registration_opens_at <= now <= self.registration_closes_at
        return self.status in ("scheduled", "active") and now <= self.ends_at

    @property
    def participants_count(self):
        return self.participants.count()

    @property
    def time_remaining(self):
        from django.utils import timezone as tz
        now = tz.now()
        if now >= self.ends_at:
            return None
        return (self.ends_at - now).total_seconds()


class ChallengeParticipant(models.Model):
    """User participation in a GlobalChallenge"""

    STATUS_CHOICES = [
        ("active", "Active"),
        ("completed", "Completed"),
        ("withdrawn", "Withdrawn"),
    ]

    challenge = models.ForeignKey(
        GlobalChallenge, on_delete=models.CASCADE, related_name="participants"
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="global_challenges"
    )
    progress = models.PositiveIntegerField(default=0)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="active")
    joined_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        unique_together = ["challenge", "user"]
        ordering = ["-progress", "joined_at"]
        verbose_name = "Challenge Participant"
        verbose_name_plural = "Challenge Participants"

    def __str__(self):
        return f"{self.user.email} in {self.challenge.title} ({self.progress}/{self.challenge.target_count})"

    @property
    def progress_percentage(self):
        if self.challenge.target_count == 0:
            return 100
        return min(100, (self.progress / self.challenge.target_count) * 100)


class DailyStreak(models.Model):
    """User's daily learning streak"""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="daily_streak"
    )
    current_streak = models.PositiveIntegerField(default=0)
    longest_streak = models.PositiveIntegerField(default=0)
    last_activity_date = models.DateField(null=True, blank=True)

    class Meta:
        verbose_name = "Daily Streak"
        verbose_name_plural = "Daily Streaks"

    def __str__(self):
        return f"{self.user.email} - {self.current_streak} day streak"

    def update_streak(self, activity_date=None):
        """Update streak based on activity date"""
        from django.utils import timezone

        if activity_date is None:
            activity_date = timezone.now().date()

        if self.last_activity_date is None:
            # First activity
            self.current_streak = 1
        elif activity_date == self.last_activity_date:
            # Same day, no change
            return False
        elif activity_date == self.last_activity_date + timezone.timedelta(days=1):
            # Consecutive day
            self.current_streak += 1
        else:
            # Streak broken
            self.current_streak = 1

        self.last_activity_date = activity_date

        # Update longest streak
        if self.current_streak > self.longest_streak:
            self.longest_streak = self.current_streak

        self.save()
        return True


class WeeklyGoal(models.Model):
    """User's weekly card completion goal"""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="weekly_goals"
    )
    week_start = models.DateField(help_text="Start of the week (Monday)")
    goal_cards = models.PositiveIntegerField(
        default=7, help_text="Target number of cards to complete this week"
    )
    completed_cards = models.PositiveIntegerField(default=0)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ["user", "week_start"]
        ordering = ["-week_start"]
        verbose_name = "Weekly Goal"
        verbose_name_plural = "Weekly Goals"

    def __str__(self):
        return f"{self.user.email} - Week {self.week_start}: {self.completed_cards}/{self.goal_cards}"

    @classmethod
    def get_current_week_start(cls):
        """Get Monday of current week"""
        from django.utils import timezone
        today = timezone.now().date()
        return today - timezone.timedelta(days=today.weekday())

    @property
    def progress_percentage(self):
        """Calculate progress percentage"""
        if self.goal_cards == 0:
            return 0
        return min(100, (self.completed_cards / self.goal_cards) * 100)

    @property
    def is_completed(self):
        """Check if goal is completed"""
        return self.completed_cards >= self.goal_cards

    def increment_progress(self, count=1):
        """Increment completed cards count"""
        self.completed_cards += count
        self.save(update_fields=["completed_cards", "updated_at"])
        return self.is_completed


XP_RULE_CONDITION_KEYS = {
    "min_score",
    "first_attempt",
    "card_type",
    "correct",
    "max_hint_level",
    "hint_multipliers",
}


def conditions_hash(conditions):
    """Stable sha256 of a conditions dict (key order does not matter)."""
    raw = json.dumps(conditions or {}, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


class XPRule(models.Model):
    """Editable XP amount for an event verb (ADR-P03-003).

    Nothing reads this table yet; XP_REWARDS and the card xp_map stay in force.
    """

    verb = models.CharField(max_length=60)
    conditions = models.JSONField(default=dict, blank=True)
    conditions_hash = models.CharField(max_length=64, editable=False, blank=True)
    xp = models.PositiveIntegerField()
    active = models.BooleanField(default=True)
    order = models.PositiveIntegerField(default=100)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["order", "id"]
        constraints = [
            models.UniqueConstraint(
                fields=["verb", "conditions_hash"], name="unique_xprule_verb_conditions"
            )
        ]

    def __str__(self):
        return f"{self.verb} {self.conditions or ''} = {self.xp} XP"

    def save(self, *args, **kwargs):
        if not isinstance(self.conditions, dict):
            raise ValidationError("conditions must be an object")
        unknown = set(self.conditions) - XP_RULE_CONDITION_KEYS
        if unknown:
            raise ValidationError(f"unknown condition keys: {sorted(unknown)}")
        self.conditions_hash = conditions_hash(self.conditions)
        update_fields = kwargs.get("update_fields")
        if update_fields is not None and "conditions" in update_fields:
            kwargs["update_fields"] = {*update_fields, "conditions_hash"}
        super().save(*args, **kwargs)

    @classmethod
    def lookup(cls, verb, conditions=None):
        """Active rule for an exact (verb, conditions) pair, else None."""
        return cls.objects.filter(
            verb=verb, conditions_hash=conditions_hash(conditions), active=True
        ).first()


class RoomPoint(models.Model):
    """One room point award for one real live-session action (E4, P21-A6-T1).

    Written only by gamification/room_points.py after a real answer or an approved text. The amount comes
    from an active XPRule (verbs room.choice, room.text_approved); no rule means no row. One row per
    (user, session, card, kind): a repeat tap never pays twice. Rows go with the user (CASCADE).
    session_id and card_pk are plain ids so this app does not depend on decks or courses.
    """

    KIND_CHOICE = "choice"
    KIND_TEXT = "text"
    KIND_CHOICES = [(KIND_CHOICE, "choice"), (KIND_TEXT, "text")]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="room_points"
    )
    session_id = models.PositiveIntegerField()
    card_pk = models.PositiveIntegerField()
    kind = models.CharField(max_length=8, choices=KIND_CHOICES)
    points = models.PositiveIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-id"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "session_id", "card_pk", "kind"], name="roompoint_unique_action"
            )
        ]
        indexes = [models.Index(fields=["user", "created_at"], name="roompoint_user_ts_idx")]

    def __str__(self):
        return f"room point {self.pk} user={self.user_id} session={self.session_id}"


class AchievementRule(models.Model):
    """Awards one badge when a learner has enough matching LearningEvents (P03-S2-T03).

    Counts distinct objects (object_id), so repeating one card does not count twice.
    The badge is awarded once (UserBadge is unique per user and badge).
    Evaluated by services.achievement_rules while the `achievement_rules` flag is on.
    """

    badge = models.ForeignKey(Badge, on_delete=models.CASCADE, related_name="rules")
    verb = models.CharField(max_length=20)
    object_type = models.CharField(max_length=40, blank=True, help_text="Empty = any")
    success_only = models.BooleanField(
        default=False, help_text="Count only events whose result.success is true"
    )
    min_count = models.PositiveIntegerField(default=1, help_text="Distinct objects needed")
    active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return f"{self.badge_id}: {self.verb} x{self.min_count}"


class LeagueResult(models.Model):
    """One learner's finished league week (P03 slice 2). Written by roll_leagues."""

    OUTCOMES = [("promoted", "promoted"), ("stayed", "stayed"), ("demoted", "demoted")]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="league_results"
    )
    week_start = models.DateField(db_index=True, help_text="Monday of the week (UTC)")
    tier = models.PositiveSmallIntegerField(help_text="Tier played in")
    xp = models.PositiveIntegerField()
    rank = models.PositiveIntegerField()
    cohort_size = models.PositiveIntegerField()
    outcome = models.CharField(max_length=10, choices=OUTCOMES)
    new_tier = models.PositiveSmallIntegerField(help_text="Tier for the next week")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-week_start", "tier", "rank"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "week_start"], name="unique_league_result_per_week"
            )
        ]

    def __str__(self):
        return f"{self.week_start} tier {self.tier} rank {self.rank} ({self.outcome})"
