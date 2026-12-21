"""P28-14 Strategy Studio: one row per learner attempt at a framework studio.

The learner's own text is kept so they can see their history and improve on it.
The AI feedback is advisory. It never changes a grade, a certificate or mastery by itself.
"""

from django.conf import settings
from django.db import models


class StudioAttempt(models.Model):
    KIND_CHOICES = [
        ("swot_tows", "SWOT to TOWS"),
        ("jtbd", "Jobs to be done"),
        ("five_forces", "Five forces"),
        ("board_memo", "Board recommendation memo"),
    ]
    STATUS_CHOICES = [
        ("needs_work", "Needs work"),  # failed the evidence check, no model call made
        ("evaluated", "Evaluated"),  # model feedback stored
        ("ai_unavailable", "AI unavailable"),  # switch off, budget used up or a bad model answer
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="studio_attempts")
    kind = models.CharField(max_length=20, choices=KIND_CHOICES)
    language = models.CharField(max_length=2, default="en")
    answers = models.JSONField(default=dict)
    precheck = models.JSONField(default=list, blank=True)  # problems found by the evidence check
    feedback = models.JSONField(default=dict, blank=True)  # model feedback, already validated
    score = models.PositiveSmallIntegerField(null=True, blank=True)  # 0..100, from the rubric
    status = models.CharField(max_length=20, choices=STATUS_CHOICES)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["user", "kind", "-created_at"], name="studio_user_kind_idx")]

    def __str__(self):
        return f"{self.user_id} {self.kind} {self.status}"
