"""P19-A6-T1..T3: learner state per cohort, join clicks, at-risk tasks.

Imported at the bottom of models.py. All three tables hang off a cohort, and
nothing here stores an IP address or a user agent.
"""
from django.conf import settings
from django.db import models
from django.db.models import Q


class LearnerCohortState(models.Model):
    ENROLLED = "enrolled"
    ACTIVE = "active"
    AT_RISK = "at_risk"
    COMPLETED = "completed"
    CERTIFIED = "certified"
    WITHDRAWN = "withdrawn"
    STATE_CHOICES = [
        (ENROLLED, "Enrolled"),
        (ACTIVE, "Active"),
        (AT_RISK, "At risk"),
        (COMPLETED, "Completed"),
        (CERTIFIED, "Certified"),
        (WITHDRAWN, "Withdrawn"),
    ]

    cohort = models.ForeignKey("programs.Cohort", on_delete=models.CASCADE, related_name="learner_states")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="cohort_learner_states")
    state = models.CharField(max_length=12, choices=STATE_CHOICES, db_index=True)
    # Rule codes behind an at_risk state (empty otherwise).
    reasons = models.JSONField(default=list, blank=True)
    since = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["cohort_id", "user_id"]
        constraints = [
            models.UniqueConstraint(fields=["cohort", "user"], name="programs_learnerstate_uniq"),
        ]

    def __str__(self):
        return f"{self.user_id} in cohort {self.cohort_id}: {self.state}"


class LearnerStateChange(models.Model):
    """Append-only history of state changes. The audit log gets a row for each one too."""

    cohort = models.ForeignKey("programs.Cohort", on_delete=models.CASCADE, related_name="+")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")
    from_state = models.CharField(max_length=12, blank=True, default="")
    to_state = models.CharField(max_length=12)
    reasons = models.JSONField(default=list, blank=True)
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )  # NULL: the nightly job
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["cohort_id", "user_id", "id"]


class SessionJoinClick(models.Model):
    """One click on the join link of an online session. No IP, no user agent."""

    session = models.ForeignKey("programs.ProgramSession", on_delete=models.CASCADE, related_name="join_clicks")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="session_join_clicks")
    clicked_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["session_id", "id"]
        indexes = [models.Index(fields=["session", "user"], name="programs_joinclick_su")]


class AtRiskTask(models.Model):
    STATUS_OPEN = "open"
    STATUS_DONE = "done"
    STATUS_DISMISSED = "dismissed"
    STATUS_AUTO_CLOSED = "auto_closed"  # the learner recovered, withdrew or finished
    STATUS_CHOICES = [
        (STATUS_OPEN, "Open"),
        (STATUS_DONE, "Done"),
        (STATUS_DISMISSED, "Dismissed"),
        (STATUS_AUTO_CLOSED, "Closed automatically"),
    ]

    cohort = models.ForeignKey("programs.Cohort", on_delete=models.CASCADE, related_name="at_risk_tasks")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")
    reason = models.CharField(max_length=24)
    status = models.CharField(max_length=12, choices=STATUS_CHOICES, default=STATUS_OPEN, db_index=True)
    note = models.CharField(max_length=500, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    resolved_at = models.DateTimeField(null=True, blank=True)
    resolved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )

    class Meta:
        ordering = ["cohort_id", "-created_at", "id"]
        constraints = [
            models.UniqueConstraint(
                fields=["cohort", "user", "reason"],
                condition=Q(status="open"),
                name="programs_atrisk_one_open_uniq",
            ),
        ]
