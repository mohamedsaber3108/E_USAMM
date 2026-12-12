"""P19-A7-T4..T7: AI grading suggestion (draft), grade dispute, integrity flag.

Imported at the bottom of models.py. None of these rows is ever shown to a learner except
the learner's own dispute (status, outcome and note). Suggestions and flags are staff only.
"""
from django.conf import settings
from django.db import models
from django.utils import timezone

from .models_assignment import Submission

DISPUTE_WINDOW_DAYS = 7  # after the grade was released


class GradeSuggestion(models.Model):
    """A model's draft for the grader. It never becomes a Grade by itself."""

    submission = models.ForeignKey(Submission, on_delete=models.CASCADE, related_name="ai_suggestions")
    requested_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+")
    rubric_scores = models.JSONField(default=dict)  # {criterion key: points}, validated against the rubric
    feedback = models.TextField(blank=True, default="")
    evidence = models.JSONField(default=dict)  # {criterion key: quote}, each quote is found in the submission
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-created_at", "-id"]


class GradeDispute(models.Model):
    STATUS_OPEN, STATUS_UPHELD, STATUS_ADJUSTED = "open", "upheld", "adjusted"
    STATUS_CHOICES = [(STATUS_OPEN, "Open"), (STATUS_UPHELD, "Grade upheld"), (STATUS_ADJUSTED, "Grade adjusted")]

    # OneToOne: one dispute per submission, enforced by the database.
    submission = models.OneToOneField(Submission, on_delete=models.CASCADE, related_name="dispute")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")
    reason = models.TextField()
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=STATUS_OPEN, db_index=True)
    created_at = models.DateTimeField(default=timezone.now)
    resolved_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    resolved_at = models.DateTimeField(null=True, blank=True)
    resolution_note = models.TextField(blank=True, default="")
    old_points = models.DecimalField(max_digits=7, decimal_places=2, null=True, blank=True)
    new_points = models.DecimalField(max_digits=7, decimal_places=2, null=True, blank=True)

    class Meta:
        ordering = ["created_at", "id"]


class IntegrityFlag(models.Model):
    """Advisory for staff. No code reads a flag to change a grade, a state or a certificate."""

    KIND_SIMILARITY = "similarity"
    STATUS_OPEN, STATUS_DISMISSED, STATUS_NOTED = "open", "dismissed", "noted"

    submission = models.ForeignKey(Submission, on_delete=models.CASCADE, related_name="integrity_flags")
    other_submission = models.ForeignKey(Submission, null=True, on_delete=models.CASCADE, related_name="+")
    kind = models.CharField(max_length=16, default=KIND_SIMILARITY)
    score = models.DecimalField(max_digits=4, decimal_places=3)  # 0..1
    status = models.CharField(max_length=10, default=STATUS_OPEN, db_index=True)
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ["-score", "id"]
        constraints = [
            models.UniqueConstraint(fields=["submission", "other_submission", "kind"], name="programs_integrity_pair_uniq"),
        ]
