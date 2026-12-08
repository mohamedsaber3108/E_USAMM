"""
Practice models — a standalone problem bank for deliberate, low-stakes
practice, distinct from graded course Cards and from Simulations.

Design (reuse, don't duplicate):
  PracticeProblem   one self-contained exercise. Bilingual first-class.
                    Optionally linked to a Domain / Course / Card so existing
                    content can seed the bank without copying.
  PracticeAttempt   one user submission + the AI evaluation result. The AI
                    evaluation reuses the same services.ai_service used by the
                    AI Workspace; XP is awarded through the existing
                    gamification service (never a parallel XP system).

Nothing here replaces course Cards, the AI Workspace, the code Sandbox, or
Simulations — it composes them for free-form practice.
"""

from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.conf import settings
from api.core.models import TimeStampedModel
from api.courses.models import ITEM_VISIBILITY_CHOICES


DIFFICULTY_CHOICES = [
    ("beginner", "Beginner"),
    ("intermediate", "Intermediate"),
    ("advanced", "Advanced"),
]

PROBLEM_TYPE_CHOICES = [
    ("coding", "Coding"),          # solved in the code Sandbox
    ("written", "Written"),        # free-form written answer, AI-evaluated
    ("conceptual", "Conceptual"),  # short-answer / explanation
]


class PracticeProblem(TimeStampedModel):
    """A single practice exercise. Self-contained and reusable."""

    title = models.CharField(max_length=200)
    title_ar = models.CharField(max_length=200, blank=True, verbose_name="Title (Arabic)")

    prompt = models.TextField(help_text="The problem statement / instructions")
    prompt_ar = models.TextField(blank=True, verbose_name="Prompt (Arabic)")

    problem_type = models.CharField(max_length=20, choices=PROBLEM_TYPE_CHOICES, default="written")
    difficulty = models.CharField(max_length=20, choices=DIFFICULTY_CHOICES, default="beginner")

    # Coding-problem support (mirrors the Card action-card sandbox contract).
    language = models.CharField(
        max_length=30, blank=True,
        help_text="Programming language for coding problems (e.g. 'python'). Blank for non-coding.",
    )
    starter_code = models.TextField(blank=True)
    expected_output = models.TextField(blank=True)

    # Guidance the AI evaluator should use, and an optional model solution.
    evaluation_guidance = models.TextField(
        blank=True,
        help_text="What a strong answer demonstrates — steers the AI evaluation.",
    )
    solution = models.TextField(blank=True, help_text="Reference solution (not shown to learners).")

    tags = models.JSONField(default=list, blank=True, help_text="Freeform topic tags")

    # Optional links so existing content can seed practice without duplication.
    domain = models.ForeignKey(
        "courses.Domain", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="practice_problems",
    )
    course = models.ForeignKey(
        "courses.Course", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="practice_problems",
    )
    source_card = models.ForeignKey(
        "courses.Card", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="practice_problems",
        help_text="Card this problem was derived from, if any.",
    )

    # EDU-O19-PRACTICE-STD: Objective -> Action -> Result -> Evaluation -> Feedback -> Completion.
    objective = models.TextField(blank=True, help_text="What the learner can do after solving this.")
    objective_ar = models.TextField(blank=True, verbose_name="Objective (Arabic)")
    skill = models.CharField(max_length=120, blank=True, help_text="The one skill this problem practises.")
    prerequisites = models.ManyToManyField(
        "self", symmetrical=False, blank=True, related_name="unlocks",
        help_text="Problems to pass first. Shown to the learner; not enforced.",
    )
    completion_criteria = models.TextField(blank=True, help_text="What counts as done, in plain words.")
    completion_criteria_ar = models.TextField(blank=True, verbose_name="Completion criteria (Arabic)")
    pass_score = models.PositiveSmallIntegerField(
        default=60, validators=[MinValueValidator(1), MaxValueValidator(100)],
        help_text="Score (0-100) at or above which an attempt counts as passed. The server decides, not the AI.",
    )

    xp_reward = models.PositiveIntegerField(default=15, help_text="Max XP for a strong solution.")
    is_active = models.BooleanField(default=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="authored_practice_problems",
    )

    class Meta:
        ordering = ["difficulty", "-created_at"]
        verbose_name = "Practice Problem"
        verbose_name_plural = "Practice Problems"
        indexes = [
            models.Index(fields=["is_active", "difficulty"]),
            models.Index(fields=["problem_type", "is_active"]),
            models.Index(fields=["domain", "is_active"]),
        ]

    def __str__(self):
        return f"[{self.get_difficulty_display()}] {self.title}"


ITEM_STATUS_CHOICES = [
    ("draft", "Draft"),
    ("review", "In review"),
    ("published", "Published"),
    ("retired", "Retired"),
]


class ItemTemplate(TimeStampedModel):
    """Parameterised practice item (ADR-P14-002). Declarative JSON only: no stored code.

    Content is draft until the owner publishes it. Instances (P14 T2) keep the
    version they were made from; an edit after publish bumps ``version``.
    """

    code = models.SlugField(max_length=80, unique=True)
    family = models.CharField(max_length=30, help_text="e.g. mcq_param, numeric_calc")

    title = models.CharField(max_length=200)
    title_ar = models.CharField(max_length=200, blank=True, verbose_name="Title (Arabic)")
    stem = models.TextField(help_text="Question text. Slots look like {name}.")
    stem_ar = models.TextField(blank=True, verbose_name="Stem (Arabic)")

    param_schema = models.JSONField(default=dict, blank=True)
    answer_spec = models.JSONField(default=dict, blank=True, help_text="Server-only. Never sent to learners.")
    hints = models.JSONField(default=list, blank=True)
    worked_solution = models.TextField(blank=True)
    worked_solution_ar = models.TextField(blank=True, verbose_name="Worked solution (Arabic)")

    concepts = models.ManyToManyField("knowledge.Concept", blank=True, related_name="practice_item_templates")
    domain = models.ForeignKey(
        "courses.Domain", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="practice_item_templates",
    )
    course = models.ForeignKey(
        "courses.Course", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="practice_item_templates",
    )
    bloom = models.CharField(max_length=20, blank=True)
    estimated_seconds = models.PositiveIntegerField(default=60)

    status = models.CharField(max_length=20, choices=ITEM_STATUS_CHOICES, default="draft", db_index=True)
    version = models.PositiveIntegerField(default=1)
    validation_report = models.JSONField(default=dict, blank=True)
    source_citations = models.JSONField(default=list, blank=True)

    # P20-A6 (ADR-P02-005): who may see the item. Learner endpoints serve "learner" rows only.
    visibility = models.CharField(
        max_length=20, choices=ITEM_VISIBILITY_CHOICES, default="learner", db_index=True,
    )
    lesson = models.ForeignKey(
        "courses.Lesson", on_delete=models.SET_NULL, null=True, blank=True,
        related_name="practice_item_templates",
    )
    ai_generated = models.BooleanField(default=False, help_text="Made by the item generator. Draft until staff publish.")

    class Meta:
        ordering = ["code"]
        verbose_name = "Item Template"
        verbose_name_plural = "Item Templates"

    def _check_publish_gate(self):
        """Publishing needs a passing validation_report for this content (P14 T7).

        Applies when the row is new as published, or its stored status is not
        published yet. A row that is already published is not re-checked here.
        shortcut: QuerySet.update() and raw SQL skip this guard; the admin and
        every service go through save(). Upgrade to a DB trigger if bulk
        publish paths appear.
        """
        from django.core.exceptions import ValidationError

        from services.practice_validator import report_allows_publish

        if self.status != "published":
            return
        if not self._state.adding:
            before = type(self).objects.filter(pk=self.pk).values_list("status", flat=True).first()
            if before == "published":
                return
        if not report_allows_publish(self):
            raise ValidationError(
                {"status": "Cannot publish: run validate_practice_templates first. "
                           "The validation_report must pass for the current content."}
            )

    def clean(self):
        super().clean()
        self._check_publish_gate()

    def save(self, *args, **kwargs):
        self._check_publish_gate()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.code} v{self.version} ({self.status})"


class ItemInstance(TimeStampedModel):
    """One rendered draw of a published ItemTemplate (ADR-P14-003).

    ``answer_key`` is server-only. Any learner serializer must use an explicit
    allow-list that leaves out answer_key (and the template's answer_spec,
    worked_solution and validation_report).
    """

    template = models.ForeignKey(ItemTemplate, on_delete=models.PROTECT, related_name="instances")
    template_version = models.PositiveIntegerField(default=1)
    seed = models.BigIntegerField(default=0)
    params = models.JSONField(default=dict, blank=True)
    stem = models.TextField(blank=True)
    stem_ar = models.TextField(blank=True, verbose_name="Stem (Arabic)")
    answer_key = models.JSONField(default=dict, blank=True, help_text="Server-only. Never sent to learners.")
    difficulty = models.FloatField(default=0.0, help_text="Difficulty rating.")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, null=True, blank=True,
        related_name="practice_item_instances",
    )
    attempt_no = models.PositiveIntegerField(default=1)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Item Instance"
        verbose_name_plural = "Item Instances"
        constraints = [
            models.UniqueConstraint(
                fields=["user", "template", "attempt_no"], name="uniq_item_instance_user_template_attempt",
            ),
        ]

    def clean(self):
        from django.core.exceptions import ValidationError

        if self.template_id and self._state.adding and self.template.status != "published":
            raise ValidationError({"template": "Instances can only be made from a published template."})

    def save(self, *args, **kwargs):
        # Enforced on create only, so later edits of old rows are not blocked
        # when their template is retired.
        if self._state.adding:
            self.clean()
            self.template_version = self.template.version
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.template_id} #{self.attempt_no} (seed {self.seed})"


class PracticeAttemptV2(TimeStampedModel):
    """One graded try at an ItemInstance (ADR-P14-003). Server-graded, never AI.

    ``idempotency_key`` is unique per user, so a replay returns the stored row.
    Rows whose key starts with ``state:`` are the per-instance state row (hints
    used, solution revealed); they hold no answer. History code must skip them.
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="practice_attempts_v2",
    )
    instance = models.ForeignKey(ItemInstance, on_delete=models.CASCADE, related_name="attempts")
    submission = models.JSONField(default=dict, blank=True)
    results = models.JSONField(default=dict, blank=True)
    score = models.PositiveSmallIntegerField(default=0, help_text="0-100")
    correct = models.BooleanField(default=False)
    hints_used = models.PositiveSmallIntegerField(default=0)
    time_spent_ms = models.PositiveIntegerField(default=0)
    confidence = models.PositiveSmallIntegerField(
        null=True, blank=True, validators=[MinValueValidator(1), MaxValueValidator(4)],
    )
    idempotency_key = models.CharField(max_length=80)
    revealed_solution = models.BooleanField(default=False)
    xp_awarded = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Practice Attempt (v2)"
        verbose_name_plural = "Practice Attempts (v2)"
        indexes = [models.Index(fields=["user", "-created_at"], name="practice_pa2_user_created")]
        constraints = [
            models.UniqueConstraint(fields=["user", "idempotency_key"], name="uniq_practice_attempt_v2_user_key"),
        ]

    def __str__(self):
        return f"{self.user_id} -> instance {self.instance_id} ({self.score}/100)"


class LearnerSkillRating(TimeStampedModel):
    """Elo rating of one learner on one concept (ADR-P14-004, plan T13). P14's own data.

    Mastery is not stored here: that belongs to the P02 service.
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="practice_skill_ratings",
    )
    concept = models.ForeignKey("knowledge.Concept", on_delete=models.CASCADE, related_name="practice_skill_ratings")
    rating = models.FloatField(default=1000.0)
    attempts = models.PositiveIntegerField(default=0)

    class Meta:
        verbose_name = "Learner Skill Rating"
        verbose_name_plural = "Learner Skill Ratings"
        constraints = [
            models.UniqueConstraint(fields=["user", "concept"], name="uniq_learner_skill_rating_user_concept"),
        ]

    def __str__(self):
        return f"{self.user_id}/{self.concept_id}: {self.rating:.0f} ({self.attempts})"


class ItemStats(TimeStampedModel):
    """Per-template numbers: Elo rating of the item and calibration stats (ADR-P14-004, plan T13).

    ``rating`` moves with each first attempt (Elo). The other numbers are recomputed from
    attempt rows by ``calibrate_practice_items``. ``needs_review`` only flags: staff decides.
    """

    template = models.OneToOneField(ItemTemplate, on_delete=models.CASCADE, related_name="stats")
    rating = models.FloatField(default=1000.0)
    rating_attempts = models.PositiveIntegerField(default=0)
    attempts = models.PositiveIntegerField(default=0)
    p_correct = models.FloatField(default=0.0)
    avg_time_ms = models.PositiveIntegerField(default=0)
    hint_rate = models.FloatField(default=0.0)
    needs_review = models.BooleanField(default=False)
    last_calibrated = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "Item Stats"
        verbose_name_plural = "Item Stats"

    def __str__(self):
        return f"{self.template_id}: {self.rating:.0f} p={self.p_correct:.2f}"


class PracticeAttempt(TimeStampedModel):
    """One user submission against a PracticeProblem, with AI evaluation."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="practice_attempts",
    )
    problem = models.ForeignKey(
        PracticeProblem, on_delete=models.CASCADE, related_name="attempts",
    )

    submission = models.TextField(help_text="The learner's answer or code.")
    output = models.TextField(blank=True, help_text="Program output for coding problems.")

    score = models.PositiveSmallIntegerField(default=0, help_text="0-100")
    passed = models.BooleanField(default=False)
    feedback = models.TextField(blank=True)
    evaluation = models.JSONField(
        default=dict, blank=True,
        help_text="Full AI evaluation payload (strengths, improvements, next_steps).",
    )
    xp_awarded = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Practice Attempt"
        verbose_name_plural = "Practice Attempts"
        indexes = [
            models.Index(fields=["user", "problem"]),
            models.Index(fields=["user", "-created_at"]),
        ]

    def __str__(self):
        return f"{self.user} → {self.problem_id} ({self.score}/100)"
