from django.conf import settings
from django.db import models


class ConceptMastery(models.Model):
    """Per learner, per concept mastery (ADR-P02-003). The rule is in services/concept_mastery.py.

    `recent` keeps the last graded attempts (id, score, confidence), oldest first, so the rule
    can run again without joining CardAttempt and the same attempt id is never counted twice.
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="concept_mastery"
    )
    concept = models.ForeignKey(
        "knowledge.Concept", on_delete=models.CASCADE, related_name="mastery_rows"
    )
    p_mastery = models.FloatField(default=0.0)
    attempts = models.PositiveIntegerField(default=0)
    last_seen = models.DateTimeField(null=True, blank=True)
    misconception_flag = models.BooleanField(default=False)
    recent = models.JSONField(default=list, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["user", "concept"], name="uniq_conceptmastery_user_concept")
        ]

    def __str__(self):
        return f"{self.user_id}/{self.concept_id} p={self.p_mastery:.2f}"
