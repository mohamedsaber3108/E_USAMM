"""
AI Workspace - Intelligent learning environment integrated into all interactive cards.
Uses Amazon Bedrock for context-aware AI assistance, evaluation, and feedback.
"""

import json
import logging
from django.db import models
from django.conf import settings
from api.core.models import TimeStampedModel
from api.users.models import User
from api.courses.models import Course, Card

logger = logging.getLogger(__name__)


class WorkspaceSession(TimeStampedModel):
    """Persistent AI workspace conversation session per user+card."""

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="workspace_sessions")
    card = models.ForeignKey(Card, on_delete=models.CASCADE, related_name="workspace_sessions")
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name="workspace_sessions")

    messages = models.JSONField(default=list, help_text="Conversation history [{role, content, timestamp}]")
    context_snapshot = models.JSONField(default=dict, help_text="Cached context at session start")

    # Evaluation
    score = models.FloatField(null=True, blank=True, help_text="AI evaluation score 0-100")
    feedback_summary = models.TextField(blank=True, help_text="Last AI feedback summary")
    attempts = models.PositiveIntegerField(default=0)
    best_score = models.FloatField(null=True, blank=True)

    # Status
    is_active = models.BooleanField(default=True)

    class Meta:
        unique_together = ["user", "card"]
        ordering = ["-updated_at"]
        indexes = [
            models.Index(fields=["user", "card"]),
            models.Index(fields=["user", "course"]),
        ]

    def __str__(self):
        return f"{self.user.email} - {self.card.title}"

    def add_message(self, role, content):
        from django.utils import timezone
        self.messages.append({
            "role": role,
            "content": content,
            "timestamp": timezone.now().isoformat(),
        })
        self.save(update_fields=["messages", "updated_at"])


class CourseTemplate(models.Model):
    """AI behavior template per course category/type."""

    CATEGORY_TYPES = [
        ("technical", "Technical (Programming, Data, Engineering)"),
        ("non_technical", "Non-Technical (Humanities, General)"),
        ("marketing", "Marketing & Content"),
        ("business", "Business & Strategy"),
        ("design", "UI/UX & Design"),
        ("soft_skills", "Soft Skills & Communication"),
        ("default", "Default"),
    ]

    name = models.CharField(max_length=100)
    category_type = models.CharField(max_length=20, choices=CATEGORY_TYPES, unique=True)
    system_prompt = models.TextField(help_text="System prompt for AI behavior")
    evaluation_criteria = models.JSONField(
        default=list,
        help_text="Criteria for evaluating submissions [{name, weight, description}]",
    )
    feedback_style = models.TextField(blank=True, help_text="How feedback should be delivered")
    hint_strategy = models.TextField(blank=True, help_text="How hints should be graduated")
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "AI Course Template"

    def __str__(self):
        return f"{self.name} ({self.category_type})"
