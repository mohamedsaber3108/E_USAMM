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


class ReviewItem(models.Model):
    """One thing a learner reviews on a schedule (J02 / P27-02). The server owns every date here.

    The columns hold the FSRS card state (see services/fsrs_scheduler.py). `source_type` is "card" and
    `source_id` a courses.Card id for now; there is no foreign key to the source so a later source kind
    needs no migration. One row per (user, source). Learner data: CASCADE on user.
    """

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="review_items")
    course = models.ForeignKey("courses.Course", on_delete=models.CASCADE, related_name="review_items")
    source_type = models.CharField(max_length=20, default="card")
    source_id = models.PositiveIntegerField()
    state = models.PositiveSmallIntegerField(default=1)  # fsrs State: 1 learning, 2 review, 3 relearning
    step = models.PositiveSmallIntegerField(null=True, blank=True)
    stability = models.FloatField(null=True, blank=True)
    difficulty = models.FloatField(null=True, blank=True)
    due_at = models.DateTimeField()
    last_review_at = models.DateTimeField(null=True, blank=True)
    reps = models.PositiveIntegerField(default=0)
    lapses = models.PositiveIntegerField(default=0)
    suspended = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["user", "source_type", "source_id"], name="uniq_reviewitem_user_source"
            )
        ]
        indexes = [models.Index(fields=["user", "due_at"], name="reviewitem_user_due")]


class ReviewLog(models.Model):
    """One rating of a ReviewItem. Numbers and dates only, never free text."""

    item = models.ForeignKey(ReviewItem, on_delete=models.CASCADE, related_name="logs")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="review_logs")
    rating = models.PositiveSmallIntegerField()  # 1 again, 2 hard, 3 good, 4 easy
    state_before = models.PositiveSmallIntegerField()
    due_before = models.DateTimeField()
    due_after = models.DateTimeField()
    stability_after = models.FloatField(null=True, blank=True)
    difficulty_after = models.FloatField(null=True, blank=True)
    reviewed_at = models.DateTimeField()
    was_new = models.BooleanField(default=False)  # first rating of the item: counts against the daily new-card cap
    state_after = models.PositiveSmallIntegerField(default=1)
    reps_after = models.PositiveIntegerField(default=0)
    idempotency_key = models.CharField(max_length=64, blank=True, default="")  # client retry key; "" = none

    class Meta:
        indexes = [models.Index(fields=["user", "reviewed_at"], name="reviewlog_user_reviewed")]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "item", "idempotency_key"], condition=~models.Q(idempotency_key=""),
                name="uniq_reviewlog_user_item_key",
            )
        ]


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
