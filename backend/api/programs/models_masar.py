"""P22-A4-T1: per-cohort Masar settings and the daily message counter.

A cohort with no settings row keeps today's behaviour. The settings are read only
when the module flag masar.programs is on (see masar_settings.py).
Imported at the bottom of models.py.
"""
from django.conf import settings
from django.db import models
from django.db.models import Q


class MasarProgramSettings(models.Model):
    cohort = models.OneToOneField("programs.Cohort", on_delete=models.CASCADE, related_name="masar_settings")
    masar_enabled = models.BooleanField(default=True)
    guide_enabled = models.BooleanField(default=True)
    tutor_enabled = models.BooleanField(default=True)
    coach_enabled = models.BooleanField(default=True)
    # Tutor strictness: the highest hint level a learner can reach (1 subtle, 3 strong). 3 = today.
    tutor_max_hint_level = models.PositiveSmallIntegerField(default=3)
    proactive_nudges = models.BooleanField(default=True)
    # NULL means no cohort cap (the package limit still applies).
    daily_message_cap = models.PositiveIntegerField(null=True, blank=True)
    # Nothing uses the staff assistant yet, so it starts off.
    staff_assistant_enabled = models.BooleanField(default=False)
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                name="programs_masar_cap_max",
                check=Q(daily_message_cap__isnull=True) | Q(daily_message_cap__lte=1000),
            ),
            models.CheckConstraint(
                name="programs_masar_hint_level_range",
                check=Q(tutor_max_hint_level__gte=1, tutor_max_hint_level__lte=3),
            ),
        ]

    def __str__(self):
        return f"masar settings for cohort {self.cohort_id}"


class MasarDailyUsage(models.Model):
    """One counter per user, cohort and Cairo day. Written only by masar_settings.consume_daily."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")
    cohort = models.ForeignKey("programs.Cohort", on_delete=models.CASCADE, related_name="+")
    day = models.CharField(max_length=10)
    used = models.PositiveIntegerField(default=0)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["user", "cohort", "day"], name="programs_masarusage_uniq"),
        ]
