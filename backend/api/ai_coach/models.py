"""
AI Coach Models - Career coaching and tutoring sessions
"""

from django.db import models
from django.conf import settings

# Import learning analytics models
from .learning_analytics import (
    UserLearningPattern,
    StudySession,
    SmartNudge,
)


class CoachSession(models.Model):
    """AI Career Coach conversation session"""

    SESSION_TYPES = [
        ("career", "Career Guidance"),
        ("learning", "Learning Help"),
        ("assessment", "Assessment Review"),
        ("general", "General Chat"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="coach_sessions",
    )

    session_type = models.CharField(
        max_length=20, choices=SESSION_TYPES, default="career"
    )
    title = models.CharField(max_length=200, blank=True)

    # Context
    career_goal = models.ForeignKey(
        "careers.CareerGoal",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="coach_sessions",
    )
    course = models.ForeignKey(
        "courses.Course",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="coach_sessions",
    )

    # Messages stored as JSON array
    messages = models.JSONField(
        default=list, help_text="List of {role, content, timestamp} objects"
    )

    # Metadata
    message_count = models.PositiveIntegerField(default=0)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    active = models.BooleanField(default=True)

    class Meta:
        ordering = ["-updated_at"]
        verbose_name = "Coach Session"
        verbose_name_plural = "Coach Sessions"

    def __str__(self):
        return f"{self.user.email} - {self.get_session_type_display()} ({self.id})"


class TutorSession(models.Model):
    """AI Tutor session for course-specific help"""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="tutor_sessions",
    )

    course = models.ForeignKey(
        "courses.Course", on_delete=models.CASCADE, related_name="tutor_sessions"
    )
    card = models.ForeignKey(
        "courses.Card",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="tutor_sessions",
    )

    # Messages stored as JSON array
    messages = models.JSONField(default=list)

    # Context
    current_topic = models.CharField(max_length=200, blank=True)

    message_count = models.PositiveIntegerField(default=0)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    active = models.BooleanField(default=True)

    class Meta:
        ordering = ["-updated_at"]
        verbose_name = "Tutor Session"
        verbose_name_plural = "Tutor Sessions"

    def __str__(self):
        return f"{self.user.email} - Tutor: {self.course.title}"


class AIInsight(models.Model):
    """AI-generated insights about user's learning"""

    INSIGHT_TYPES = [
        ("strength", "Strength Identified"),
        ("gap", "Knowledge Gap"),
        ("recommendation", "Recommendation"),
        ("milestone", "Milestone Prediction"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="ai_insights"
    )

    insight_type = models.CharField(max_length=20, choices=INSIGHT_TYPES)
    title = models.CharField(max_length=200)
    description = models.TextField()

    # Related data
    related_course = models.ForeignKey(
        "courses.Course",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="ai_insights",
    )
    related_skill = models.CharField(max_length=100, blank=True)

    # Confidence score (0-100)
    confidence = models.PositiveSmallIntegerField(default=50)

    # Action suggested
    action_suggested = models.TextField(blank=True)
    action_url = models.CharField(max_length=200, blank=True)

    # Status
    is_dismissed = models.BooleanField(default=False)
    is_actioned = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "AI Insight"
        verbose_name_plural = "AI Insights"

    def __str__(self):
        return f"{self.user.email} - {self.insight_type}: {self.title}"
