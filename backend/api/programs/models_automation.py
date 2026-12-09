"""P19-A5-T3: per-cohort switch for one program mail automation.

One row per cohort and automation key. A missing row means OFF. Rows are created
OFF and in draft mode, so nothing sends until staff turn a row on.
Imported at the bottom of models.py.
"""
from django.db import models


class CohortAutomation(models.Model):
    cohort = models.ForeignKey("programs.Cohort", on_delete=models.CASCADE, related_name="automations")
    key = models.CharField(max_length=40)
    enabled = models.BooleanField(default=False)
    # One of the P20 outbox modes. Never "auto" for money, dispute or sponsor mail (outbox enforces it).
    send_mode = models.CharField(max_length=14, default="draft")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["cohort_id", "key"]
        constraints = [
            models.UniqueConstraint(fields=["cohort", "key"], name="programs_cohortautomation_uniq"),
        ]

    def __str__(self):
        return f"{self.cohort_id}/{self.key} ({'on' if self.enabled else 'off'})"
