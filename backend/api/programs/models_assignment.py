"""P19-A7-T1: assignments, rubric, submissions and grades of a cohort.

Imported at the bottom of models.py. Visibility reuses the ProgramMaterial enum
(published, scheduled, instructor_only, internal). A learner reaches only
published or scheduled rows that are released. A grade reaches the learner only
after staff release it (status "released").
"""
import uuid

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q
from django.utils import timezone

from .models_material import ProgramMaterial

SUBMISSION_TYPES = ("text", "link", "file")


def submission_upload_to(instance, filename):
    """Random stored name. The learner's file name never reaches the storage path."""
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else "bin"
    ext = "".join(ch for ch in ext if ch.isalnum())[:8] or "bin"
    return f"programs/assignments/{instance.assignment_id}/{uuid.uuid4().hex}.{ext}"


class Assignment(models.Model):
    LATE_REJECT = "reject"
    LATE_ALLOW = "allow"
    LATE_CHOICES = [(LATE_REJECT, "No submissions after the deadline"), (LATE_ALLOW, "Late submissions allowed, marked late")]

    program = models.ForeignKey("programs.Program", on_delete=models.CASCADE, related_name="assignments")
    cohort = models.ForeignKey("programs.Cohort", on_delete=models.PROTECT, related_name="assignments")
    session = models.ForeignKey(
        "programs.ProgramSession", null=True, blank=True, on_delete=models.SET_NULL, related_name="assignments"
    )
    title_en = models.CharField(max_length=200)
    title_ar = models.CharField(max_length=200, blank=True, default="")
    instructions_en = models.TextField(blank=True, default="")
    instructions_ar = models.TextField(blank=True, default="")
    submission_types = models.JSONField(default=list)  # subset of SUBMISSION_TYPES
    visibility = models.CharField(
        max_length=16, choices=ProgramMaterial.VISIBILITY_CHOICES, default=ProgramMaterial.VIS_INTERNAL, db_index=True
    )
    release_at = models.DateTimeField(null=True, blank=True)
    due_at = models.DateTimeField(null=True, blank=True)
    late_policy = models.CharField(max_length=8, choices=LATE_CHOICES, default=LATE_REJECT)
    late_penalty_percent = models.PositiveSmallIntegerField(default=0)  # 0..100, applied when a grade is saved
    max_attempts = models.PositiveSmallIntegerField(default=1)
    max_points = models.PositiveIntegerField(default=100)
    # P19-A7-T5: kind drives the server-side gate (pre -> post -> exam). pass_percent is used by the exam.
    KIND_ASSIGNMENT, KIND_PRE, KIND_POST, KIND_EXAM = "assignment", "pre", "post", "exam"
    KIND_CHOICES = [(KIND_ASSIGNMENT, "Assignment"), (KIND_PRE, "Pre-assessment"), (KIND_POST, "Post-assessment"),
                    (KIND_EXAM, "Final exam")]
    kind = models.CharField(max_length=10, choices=KIND_CHOICES, default=KIND_ASSIGNMENT, db_index=True)
    pass_percent = models.PositiveSmallIntegerField(default=60)  # 0..100
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["cohort_id", "due_at", "id"]
        indexes = [models.Index(fields=["cohort", "visibility"], name="programs_assign_cv")]

    def __str__(self):
        return f"{self.title_en} ({self.visibility})"

    def clean(self):
        if self.cohort_id and self.cohort.program_id != self.program_id:
            raise ValidationError({"cohort": "The cohort belongs to another program."})
        if not (1 <= self.max_attempts <= 10):
            raise ValidationError({"max_attempts": "Between 1 and 10."})
        if self.pass_percent > 100:
            raise ValidationError({"pass_percent": "Between 0 and 100."})
        if self.late_penalty_percent > 100:
            raise ValidationError({"late_penalty_percent": "Between 0 and 100."})
        types = self.submission_types
        if not isinstance(types, list) or not types or any(t not in SUBMISSION_TYPES for t in types):
            raise ValidationError({"submission_types": f"A non-empty list of {', '.join(SUBMISSION_TYPES)}."})
        if self.visibility == ProgramMaterial.VIS_SCHEDULED and not (self.release_at or self.session_id):
            raise ValidationError({"visibility": "A scheduled assignment needs a release time or a session."})

    def is_released(self, now=None):
        """Learner-visible AND released. A session with no start time never releases (safe default)."""
        now = now or timezone.now()
        if self.visibility not in ProgramMaterial.LEARNER_VISIBLE:
            return False
        if self.visibility == ProgramMaterial.VIS_SCHEDULED and not (self.release_at or self.session_id):
            return False
        if self.release_at and self.release_at > now:
            return False
        if self.visibility == ProgramMaterial.VIS_SCHEDULED and self.session_id:
            start = self.session.starts_at
            if start is None or start > now or self.session.is_cancelled:
                return False
        return True

    def is_late(self, now=None):
        return bool(self.due_at and (now or timezone.now()) > self.due_at)


class Rubric(models.Model):
    """Anchored levels per criterion. criteria: [{key, title_en, title_ar, max_points, levels: [{points, description_en, description_ar}]}]"""

    assignment = models.OneToOneField(Assignment, on_delete=models.CASCADE, related_name="rubric")
    criteria = models.JSONField(default=list)
    updated_at = models.DateTimeField(auto_now=True)


class Submission(models.Model):
    assignment = models.ForeignKey(Assignment, on_delete=models.CASCADE, related_name="submissions")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")
    attempt = models.PositiveSmallIntegerField(default=1)
    text = models.TextField(blank=True, default="")
    link_url = models.URLField(max_length=500, blank=True, default="")
    file = models.FileField(upload_to=submission_upload_to, blank=True, default="", max_length=300)
    original_name = models.CharField(max_length=120, blank=True, default="")  # sanitized, display only
    file_size = models.PositiveIntegerField(default=0)
    is_late = models.BooleanField(default=False)
    ai_use_declaration = models.CharField(max_length=300, blank=True, default="")  # P19-A7-T7, learner's own words
    submitted_at = models.DateTimeField(default=timezone.now, db_index=True)
    # Grader queue claim. A claim older than CLAIM_TTL is free again.
    claimed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    claimed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["submitted_at", "id"]
        constraints = [
            models.UniqueConstraint(fields=["assignment", "user", "attempt"], name="programs_submission_attempt_uniq"),
        ]

    def __str__(self):
        return f"submission {self.pk} of {self.user_id} for {self.assignment_id}"


class Grade(models.Model):
    STATUS_DRAFT = "draft"
    STATUS_RELEASED = "released"
    STATUS_CHOICES = [(STATUS_DRAFT, "Draft (staff only)"), (STATUS_RELEASED, "Released to the learner")]

    submission = models.OneToOneField(Submission, on_delete=models.CASCADE, related_name="grade")
    graded_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+")
    points = models.DecimalField(max_digits=7, decimal_places=2)  # before the late penalty
    final_points = models.DecimalField(max_digits=7, decimal_places=2)  # after the late penalty
    rubric_scores = models.JSONField(default=dict, blank=True)
    feedback = models.TextField(blank=True, default="")
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=STATUS_DRAFT, db_index=True)
    released_at = models.DateTimeField(null=True, blank=True)
    released_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(status="draft") | Q(released_at__isnull=False), name="programs_grade_released_has_time"
            ),
        ]
