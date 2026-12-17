"""Programs: diplomas and training (ADR-P10-001, P10-006).

No price field on purpose. Items point to courses or simulations with typed
FKs (PROTECT), so content in a program cannot be deleted by mistake.
"""
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q

from .sessions import validate_http_url as _http_url, validate_link_list


class Program(models.Model):
    KIND_DIPLOMA = "diploma"
    KIND_TRAINING = "training"
    KIND_CHOICES = [(KIND_DIPLOMA, "Diploma"), (KIND_TRAINING, "Training")]

    STATUS_DRAFT = "draft"
    STATUS_PUBLISHED = "published"
    STATUS_ARCHIVED = "archived"
    STATUS_CHOICES = [
        (STATUS_DRAFT, "Draft"),
        (STATUS_PUBLISHED, "Published"),
        (STATUS_ARCHIVED, "Archived"),
    ]

    ACCESS_FREE = "free"
    ACCESS_PAID = "paid"
    ACCESS_CHOICES = [(ACCESS_FREE, "Free"), (ACCESS_PAID, "Paid")]

    slug = models.SlugField(max_length=120, unique=True)
    kind = models.CharField(max_length=16, choices=KIND_CHOICES, default=KIND_DIPLOMA)
    title_en = models.CharField(max_length=200)
    title_ar = models.CharField(max_length=200, blank=True, default="")
    description_en = models.TextField(blank=True, default="")
    description_ar = models.TextField(blank=True, default="")
    outcomes = models.JSONField(default=list, blank=True)
    level = models.CharField(max_length=32, blank=True, default="")
    duration_hours = models.PositiveIntegerField(default=0)
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default=STATUS_DRAFT, db_index=True)
    # Safe default: paid. Slice 1 refuses self-enrolment for paid (ADR-P10-006).
    access_mode = models.CharField(max_length=8, choices=ACCESS_CHOICES, default=ACCESS_PAID)
    completion_rules = models.JSONField(default=dict, blank=True)
    certificate_template = models.ForeignKey(
        "courses.CertificateTemplate",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="programs",
    )
    # P19-A5-T1: program-level mailbox. A cohort's own default_mailbox wins over it.
    default_mailbox = models.ForeignKey(
        "core.GmailAccount", null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["title_en"]

    def __str__(self):
        return self.title_en

    def clean(self):
        from .rules import validate_completion_rules

        validate_completion_rules(self.completion_rules)

    def title_for(self, lang):
        """Arabic title when asked and present, else English."""
        if (lang or "").lower().startswith("ar") and self.title_ar:
            return self.title_ar
        return self.title_en


class ProgramItem(models.Model):
    TYPE_COURSE = "course"
    TYPE_SIMULATION = "simulation"
    TYPE_CHOICES = [(TYPE_COURSE, "Course"), (TYPE_SIMULATION, "Simulation")]

    program = models.ForeignKey(Program, on_delete=models.CASCADE, related_name="items")
    order = models.PositiveIntegerField(default=0)
    item_type = models.CharField(max_length=16, choices=TYPE_CHOICES)
    course = models.ForeignKey(
        "courses.Course", null=True, blank=True, on_delete=models.PROTECT, related_name="program_items"
    )
    simulation_template = models.ForeignKey(
        "simulations.SimulationTemplate",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="program_items",
    )
    required = models.BooleanField(default=True)
    unlock_rule = models.CharField(max_length=32, blank=True, default="")
    # P10-S2-T01: the capstone is a required simulation. The program cannot
    # complete until it is done, whatever min_required_items says.
    is_capstone = models.BooleanField(default=False)

    class Meta:
        ordering = ["program_id", "order", "id"]
        constraints = [
            models.UniqueConstraint(
                fields=["program"],
                condition=Q(is_capstone=True),
                name="programs_item_one_capstone",
            ),
            models.CheckConstraint(
                name="programs_item_capstone_sim_required",
                check=Q(is_capstone=False) | Q(item_type="simulation", required=True),
            ),
            models.UniqueConstraint(fields=["program", "order"], name="programs_item_order_uniq"),
            models.CheckConstraint(
                name="programs_item_exactly_one_ref",
                check=(
                    Q(item_type="course", course__isnull=False, simulation_template__isnull=True)
                    | Q(item_type="simulation", course__isnull=True, simulation_template__isnull=False)
                ),
            ),
        ]

    def __str__(self):
        return f"{self.program_id}#{self.order} {self.item_type}"

    def clean(self):
        if self.item_type == self.TYPE_COURSE:
            ok = self.course_id and not self.simulation_template_id
        elif self.item_type == self.TYPE_SIMULATION:
            ok = self.simulation_template_id and not self.course_id
        else:
            ok = False
        if not ok:
            raise ValidationError("Set exactly one reference that matches the item type.")
        if self.is_capstone and (self.item_type != self.TYPE_SIMULATION or not self.required):
            raise ValidationError("A capstone must be a required simulation.")


class ProgramEnrollment(models.Model):
    STATUS_ACTIVE = "active"
    STATUS_COMPLETED = "completed"
    STATUS_DROPPED = "dropped"
    STATUS_CHOICES = [
        (STATUS_ACTIVE, "Active"),
        (STATUS_COMPLETED, "Completed"),
        (STATUS_DROPPED, "Dropped"),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="program_enrollments")
    program = models.ForeignKey(Program, on_delete=models.CASCADE, related_name="enrollments")
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default=STATUS_ACTIVE)
    progress_percentage = models.PositiveSmallIntegerField(default=0)
    enrolled_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    # P19-A1-T1: NULL is the legacy "default cohort".
    cohort = models.ForeignKey("programs.Cohort", null=True, blank=True, on_delete=models.PROTECT, related_name="enrollments")

    class Meta:
        ordering = ["-enrolled_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "program"],
                condition=Q(cohort__isnull=True),
                name="programs_enrollment_user_program_legacy_uniq",
            ),
            models.UniqueConstraint(
                fields=["user", "program", "cohort"],
                condition=Q(cohort__isnull=False),
                name="programs_enrollment_user_program_cohort_uniq",
            ),
            models.CheckConstraint(
                name="programs_enrollment_progress_0_100",
                check=Q(progress_percentage__lte=100),
            ),
        ]

    def __str__(self):
        return f"{self.user_id} in {self.program_id} ({self.status})"


class ProgramItemProgress(models.Model):
    """One row per enrollment and item. Rebuilt by services.recompute()."""

    STATUS_NOT_STARTED = "not_started"
    STATUS_IN_PROGRESS = "in_progress"
    STATUS_COMPLETED = "completed"
    STATUS_CHOICES = [
        (STATUS_NOT_STARTED, "Not started"),
        (STATUS_IN_PROGRESS, "In progress"),
        (STATUS_COMPLETED, "Completed"),
    ]

    enrollment = models.ForeignKey(ProgramEnrollment, on_delete=models.CASCADE, related_name="item_progress")
    item = models.ForeignKey(ProgramItem, on_delete=models.CASCADE, related_name="progress_rows")
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default=STATUS_NOT_STARTED)
    completed_at = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["enrollment_id", "item__order"]
        constraints = [
            models.UniqueConstraint(fields=["enrollment", "item"], name="programs_itemprogress_uniq"),
        ]

    def __str__(self):
        return f"{self.enrollment_id}/{self.item_id} {self.status}"


class ProgramSession(models.Model):
    """P10-S2-T06: one live or scheduled session of a program, with pre-work and materials.

    Only published sessions of a published program reach learners, and the
    links only reach enrolled learners.
    """

    program = models.ForeignKey(Program, on_delete=models.CASCADE, related_name="sessions")
    order = models.PositiveIntegerField(default=0)
    title_en = models.CharField(max_length=200)
    title_ar = models.CharField(max_length=200, blank=True, default="")
    description_en = models.TextField(blank=True, default="")
    description_ar = models.TextField(blank=True, default="")
    starts_at = models.DateTimeField(null=True, blank=True)
    duration_minutes = models.PositiveIntegerField(default=60)
    join_url = models.URLField(max_length=500, blank=True, default="", validators=[_http_url])
    prework_links = models.JSONField(default=list, blank=True, validators=[validate_link_list])
    materials = models.JSONField(default=list, blank=True, validators=[validate_link_list])
    is_published = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    # P19-A1-T1: NULL means shared by the program (legacy and default cohort).
    cohort = models.ForeignKey("programs.Cohort", null=True, blank=True, on_delete=models.PROTECT, related_name="sessions")

    # P19-A8-T1 (additive block): how the session runs, where, and the recording.
    MODE_ONLINE = "online"
    MODE_IN_PERSON = "in_person"
    MODE_HYBRID = "hybrid"
    MODE_CHOICES = [(MODE_ONLINE, "Online"), (MODE_IN_PERSON, "In person"), (MODE_HYBRID, "Hybrid")]
    mode = models.CharField(max_length=10, choices=MODE_CHOICES, default=MODE_ONLINE)
    location = models.CharField(max_length=200, blank=True, default="")
    recording_url = models.URLField(max_length=500, blank=True, default="", validators=[_http_url])
    # A cancelled session never releases materials tied to it.
    is_cancelled = models.BooleanField(default=False)

    class Meta:
        ordering = ["program_id", "order", "id"]
        constraints = [
            models.UniqueConstraint(
                fields=["program", "order"],
                condition=Q(cohort__isnull=True),
                name="programs_session_order_legacy_uniq",
            ),
            models.UniqueConstraint(
                fields=["program", "cohort", "order"],
                condition=Q(cohort__isnull=False),
                name="programs_session_order_cohort_uniq",
            ),
        ]

    def __str__(self):
        return f"{self.program_id}#{self.order} {self.title_en}"

    def title_for(self, lang):
        if (lang or "").lower().startswith("ar") and self.title_ar:
            return self.title_ar
        return self.title_en

    def description_for(self, lang):
        if (lang or "").lower().startswith("ar") and self.description_ar:
            return self.description_ar
        return self.description_en


def _new_verification_code():
    """64 hex chars (SHA256 of random bytes), same shape as Certificate.verification_code."""
    import hashlib
    import secrets

    return hashlib.sha256(secrets.token_bytes(32)).hexdigest()


class ProgramCertificate(models.Model):
    """Diploma record (ADR-P10-002). No PDF and no email in slice 1."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="program_certificates")
    program = models.ForeignKey(Program, on_delete=models.PROTECT, related_name="certificates")
    enrollment = models.ForeignKey(
        ProgramEnrollment, null=True, blank=True, on_delete=models.SET_NULL, related_name="certificates"
    )
    issued_at = models.DateTimeField(auto_now_add=True)
    verification_code = models.CharField(max_length=64, unique=True, editable=False, default=_new_verification_code)
    is_revoked = models.BooleanField(default=False)
    revoked_reason = models.TextField(blank=True, default="")
    revoked_at = models.DateTimeField(null=True, blank=True)
    metadata = models.JSONField(default=dict, blank=True)
    # P19-A1-T1: the cohort the certificate was earned in. NULL is legacy.
    cohort = models.ForeignKey("programs.Cohort", null=True, blank=True, on_delete=models.PROTECT, related_name="certificates")
    # P19-A9-T1: the template used for this certificate. NULL (legacy, or no template set) keeps the old behaviour.
    template = models.ForeignKey(
        "courses.CertificateTemplate", null=True, blank=True, on_delete=models.SET_NULL, related_name="program_certificates"
    )
    # P19-A9-T3: who approved the batch that issued it. NULL = issued automatically (no rule) or legacy.
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    approved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-issued_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "program"],
                condition=Q(cohort__isnull=True),
                name="programs_certificate_user_program_legacy_uniq",
            ),
            models.UniqueConstraint(
                fields=["user", "program", "cohort"],
                condition=Q(cohort__isnull=False),
                name="programs_certificate_user_program_cohort_uniq",
            ),
        ]

    def __str__(self):
        return f"{self.program_id} certificate for {self.user_id}"

    @property
    def is_valid(self):
        return not self.is_revoked

    def revoke(self, reason=""):
        from django.utils import timezone

        self.is_revoked = True
        self.revoked_reason = reason
        self.revoked_at = timezone.now()
        self.save(update_fields=["is_revoked", "revoked_reason", "revoked_at"])


# P19-A1-T1: later P19 models go in their own modules, one import line each.
from .models_cohort import Cohort, CohortMember, CohortSignup  # noqa: E402,F401
from .models_version import ProgramVersion, ProgramVersionOffer  # noqa: E402,F401
from .models_session import SessionAttendance, SessionChecklistItem, SessionSurvey  # noqa: E402,F401
from .models_state import AtRiskTask, LearnerCohortState, LearnerStateChange, SessionJoinClick  # noqa: E402,F401
from .models_masar import MasarDailyUsage, MasarProgramSettings  # noqa: E402,F401
from .models_material import ProgramMaterial  # noqa: E402,F401
from .models_assignment import Assignment, Grade, Rubric, Submission  # noqa: E402,F401
from .models_assessment import GradeDispute, GradeSuggestion, IntegrityFlag  # noqa: E402,F401
from .models_automation import CohortAutomation  # noqa: E402,F401
from .models_certrules import CertificateRule  # noqa: E402,F401
from .models_sponsor import SeatAssignment, SeatPool, Sponsor  # noqa: E402,F401
from .models_proposal import SponsorProposal  # noqa: E402,F401
from .models_builder import (  # noqa: E402,F401
    BuilderCostLog, BuilderJob, BuilderOutline, BuilderPriceBand, BuilderSessionJob,
)
