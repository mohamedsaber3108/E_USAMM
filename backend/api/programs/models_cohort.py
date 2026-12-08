"""P19-A1-T1: cohorts (one run of a program) and cohort-scoped membership.

Legacy rows keep cohort NULL, which means the "default cohort".
Imported at the bottom of models.py.
"""
from django.conf import settings
from django.db import models
from django.db.models import Q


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
    # NULL capacity means no limit.
    capacity = models.PositiveIntegerField(null=True, blank=True)
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default=STATUS_DRAFT, db_index=True)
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
