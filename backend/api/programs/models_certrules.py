"""P19-A9-T3: per-cohort certificate issue rule.

No rule row means the old behaviour (a completed enrolment gets its certificate at once).
With a rule, the learner must meet it, and when require_approval is on, a staff member
issues the certificate in a batch (never for themself).
"""
from django.db import models
from django.core.validators import MaxValueValidator


class CertificateRule(models.Model):
    cohort = models.OneToOneField("programs.Cohort", on_delete=models.CASCADE, related_name="certificate_rule")
    # Share of the cohort's sessions the learner attended (present). 0 = not required.
    min_attendance_percent = models.PositiveSmallIntegerField(default=0, validators=[MaxValueValidator(100)])
    # Every learner-visible plain assignment submitted.
    require_assignments = models.BooleanField(default=False)
    # A learner-visible final exam exists and the learner passed it.
    require_exam = models.BooleanField(default=False)
    # Staff approve in a batch. True is the safe default.
    require_approval = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"certificate rule for cohort {self.cohort_id}"
