"""
Gamification Models - XP, Badges, Levels, Streaks, Challenges
"""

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
    ]

    title = models.CharField(max_length=100)
    title_ar = models.CharField(max_length=100, blank=True)
    description = models.TextField()
    description_ar = models.TextField(blank=True)

    icon = models.CharField(max_length=50, help_text="Emoji or icon name")
    color_hex = models.CharField(max_length=7, default="#FFD700")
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

    source_type = models.CharField(max_length=30, blank=True)
    source_id = models.PositiveIntegerField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "XP Transaction"
        verbose_name_plural = "XP Transactions"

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
