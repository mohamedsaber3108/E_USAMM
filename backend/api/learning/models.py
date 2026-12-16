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


class HintUse(models.Model):
    """One hint served to a learner on a card (P27-04a). The server counts these, never the client.

    No unique key: after a wrong attempt the ladder starts again and the same level can be served again.
    The level in force is the number of rows newer than the learner's last attempt on the card.
    """

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="hint_uses")
    card = models.ForeignKey("courses.Card", on_delete=models.CASCADE, related_name="hint_uses")
    level = models.PositiveSmallIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [models.Index(fields=["user", "card", "created_at"], name="hintuse_user_card_created")]


class ConceptMasteryShadow(models.Model):
    """Hint-weighted mastery written next to the real one while HINT_WEIGHTS_MODE is "shadow".

    Nothing reads this table to decide anything. `weights` maps attempt id -> hint weight so the
    weighted value can be rebuilt from ConceptMastery.recent. `n` is the window size used.
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="concept_mastery_shadow"
    )
    concept = models.ForeignKey(
        "knowledge.Concept", on_delete=models.CASCADE, related_name="mastery_shadow_rows"
    )
    p_mastery_old = models.FloatField(default=0.0)
    p_mastery_weighted = models.FloatField(default=0.0)
    n = models.PositiveIntegerField(default=0)
    weights = models.JSONField(default=dict, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["user", "concept"], name="uniq_masteryshadow_user_concept")
        ]
