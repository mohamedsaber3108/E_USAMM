"""P19-A1-T1: cohorts (one run of a program) and cohort-scoped membership.

Legacy rows keep cohort NULL, which means the "default cohort".
Imported at the bottom of models.py.
"""
from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils import timezone


class Cohort(models.Model):
    STATUS_DRAFT = "draft"
    STATUS_OPEN = "open"
    STATUS_RUNNING = "running"
    STATUS_COMPLETED = "completed"
    STATUS_ARCHIVED = "archived"
    STATUS_CHOICES = [
        (STATUS_DRAFT, "Draft"),
        (STATUS_OPEN, "Open for signup"),
        (STATUS_RUNNING, "Running"),
        (STATUS_COMPLETED, "Completed"),
        (STATUS_ARCHIVED, "Archived"),
    ]
    # Statuses a learner can still join.
    JOINABLE = (STATUS_OPEN, STATUS_RUNNING)

    program = models.ForeignKey("programs.Program", on_delete=models.PROTECT, related_name="cohorts")
    name = models.CharField(max_length=200)
    starts_on = models.DateField(null=True, blank=True)
    ends_on = models.DateField(null=True, blank=True)
    # P19-A4-T1: who may sign up. Default "open" keeps the behaviour of existing cohorts.
    SIGNUP_OPEN = "open"
    SIGNUP_APPROVAL = "approval"
    SIGNUP_INVITE_ONLY = "invite_only"
    SIGNUP_CLOSED = "closed"
    SIGNUP_CHOICES = [
        (SIGNUP_OPEN, "Open"),
        (SIGNUP_APPROVAL, "Staff approval"),
        (SIGNUP_INVITE_ONLY, "Invite only"),
        (SIGNUP_CLOSED, "Closed"),
    ]
    signup_mode = models.CharField(max_length=16, choices=SIGNUP_CHOICES, default=SIGNUP_OPEN)
    # NULL capacity means no limit.
    capacity = models.PositiveIntegerField(null=True, blank=True)
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default=STATUS_DRAFT, db_index=True)
    # P19-A3-T1: the published version this cohort runs. NULL is legacy (follows the live items).
    version = models.ForeignKey(
        "programs.ProgramVersion", null=True, blank=True, on_delete=models.PROTECT, related_name="cohorts"
    )
    # P19-A5-T1: mailbox that sends this cohort's mail. NULL falls back to the program's, then the platform's.
    default_mailbox = models.ForeignKey(
        "core.GmailAccount", null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["program_id", "starts_on", "id"]
        constraints = [
            models.UniqueConstraint(fields=["program", "name"], name="programs_cohort_name_uniq"),
            models.CheckConstraint(
                name="programs_cohort_dates_ordered",
                check=Q(starts_on__isnull=True) | Q(ends_on__isnull=True) | Q(ends_on__gte=models.F("starts_on")),
            ),
        ]

    def __str__(self):
        return f"{self.program_id}/{self.name}"


class CohortMember(models.Model):
    ROLE_LEARNER = "learner"
    ROLE_INSTRUCTOR = "instructor"
    ROLE_ASSISTANT = "assistant"
    ROLE_CHOICES = [
        (ROLE_LEARNER, "Learner"),
        (ROLE_INSTRUCTOR, "Instructor"),
        (ROLE_ASSISTANT, "Assistant"),
    ]

    cohort = models.ForeignKey(Cohort, on_delete=models.CASCADE, related_name="members")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="cohort_memberships")
    role = models.CharField(max_length=16, choices=ROLE_CHOICES, default=ROLE_LEARNER)
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["cohort_id", "role", "id"]
        constraints = [
            models.UniqueConstraint(fields=["cohort", "user", "role"], name="programs_cohortmember_uniq"),
        ]

    def __str__(self):
        return f"{self.user_id} in cohort {self.cohort_id} ({self.role})"


class CohortSignup(models.Model):
    """P19-A4-T1/T5: one signup request per user and cohort. Seats live on ProgramEnrollment."""

    STATUS_INVITED = "invited"  # staff or roster invited the user; no seat yet
    STATUS_PENDING = "pending"  # waits for staff approval
    STATUS_WAITLISTED = "waitlisted"  # allowed in, waits for a free seat
    STATUS_ENROLLED = "enrolled"
    STATUS_REJECTED = "rejected"
    STATUS_WITHDRAWN = "withdrawn"
    STATUS_PAYMENT_INTENT = "payment_intent"  # paid program: intent only, RQ-021 makes the order
    STATUS_CHOICES = [
        (STATUS_INVITED, "Invited"),
        (STATUS_PENDING, "Pending approval"),
        (STATUS_WAITLISTED, "Waitlisted"),
        (STATUS_ENROLLED, "Enrolled"),
        (STATUS_REJECTED, "Rejected"),
        (STATUS_WITHDRAWN, "Withdrawn"),
        (STATUS_PAYMENT_INTENT, "Payment intent"),
    ]

    cohort = models.ForeignKey(Cohort, on_delete=models.PROTECT, related_name="signups")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="cohort_signups")
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, db_index=True)
    decided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    decided_at = models.DateTimeField(null=True, blank=True)
    # Waitlist order is by this time, then id. Reset when a user joins the waitlist.
    queued_at = models.DateTimeField(default=timezone.now)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["cohort_id", "queued_at", "id"]
        constraints = [
            models.UniqueConstraint(fields=["cohort", "user"], name="programs_cohortsignup_uniq"),
        ]

    def __str__(self):
        return f"{self.user_id} -> cohort {self.cohort_id} ({self.status})"
