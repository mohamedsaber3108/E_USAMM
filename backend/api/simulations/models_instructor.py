"""H5 (P25 A3): instructor-led run. Additive. Read only when SIM_ENGINE_V2_ENABLED and SIM_V3_KINDS_ENABLED.

An instructor opens a run for one stakeholder scenario. Learners join with a code and link
their own stakeholder run. The instructor sees counts and score buckets, never names or emails.
"""
from django.conf import settings
from django.db import models


class InstructorRun(models.Model):
    STATUS_OPEN = 'open'
    STATUS_CLOSED = 'closed'
    STATUS_CHOICES = [(STATUS_OPEN, 'Open'), (STATUS_CLOSED, 'Closed')]
    ROUND_IDLE = 'idle'
    ROUND_OPEN = 'open'
    ROUND_CLOSED = 'closed'
    ROUND_CHOICES = [(ROUND_IDLE, 'Not started'), (ROUND_OPEN, 'Round open'), (ROUND_CLOSED, 'Round closed')]

    instructor = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='sim_instructor_runs')
    scenario = models.CharField(max_length=64)
    title = models.CharField(max_length=120, blank=True)
    join_code = models.CharField(max_length=12, unique=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=STATUS_OPEN)
    round_number = models.PositiveSmallIntegerField(default=0)
    round_state = models.CharField(max_length=10, choices=ROUND_CHOICES, default=ROUND_IDLE)
    created_at = models.DateTimeField(auto_now_add=True)
    closed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-id']

    def __str__(self):
        return f'instructor run {self.pk} ({self.scenario}, {self.status})'


class InstructorRunMember(models.Model):
    run = models.ForeignKey(InstructorRun, on_delete=models.CASCADE, related_name='members')
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='sim_instructor_memberships')
    session = models.ForeignKey(
        'simulations.SimulationSession', on_delete=models.CASCADE, related_name='instructor_memberships')
    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['id']
        constraints = [
            models.UniqueConstraint(fields=['run', 'user'], name='sim_instr_member_run_user_unique'),
        ]
