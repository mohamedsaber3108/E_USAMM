"""P25-A2-T5: one round of a stakeholder run. A run has practice rounds, then scored rounds.

The world is never stored. It is rebuilt from the spec, `seed` and `actions`, so the
hidden engine values (styles, weights, goal, RNG) never sit in a row a learner can read.
"""
from django.db import models


class SimulationRound(models.Model):
    KIND_PRACTICE = 'practice'
    KIND_SCORED = 'scored'
    KIND_CHOICES = [(KIND_PRACTICE, 'Practice'), (KIND_SCORED, 'Scored')]
    STATUS_OPEN = 'open'
    STATUS_CLOSED = 'closed'
    STATUS_CHOICES = [(STATUS_OPEN, 'Open'), (STATUS_CLOSED, 'Closed')]

    session = models.ForeignKey(
        'simulations.SimulationSession', on_delete=models.CASCADE, related_name='rounds')
    number = models.PositiveSmallIntegerField()
    kind = models.CharField(max_length=10, choices=KIND_CHOICES)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=STATUS_OPEN)
    seed = models.BigIntegerField()
    # [{id, tick, stakeholder, approach, reaction, text, source}]. text is words only.
    actions = models.JSONField(default=list, blank=True)
    report_card = models.JSONField(default=dict, blank=True)
    score = models.FloatField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    closed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['session_id', 'number']
        constraints = [
            models.UniqueConstraint(fields=['session', 'number'], name='sim_round_session_number_unique'),
        ]

    def __str__(self):
        return f'{self.session_id}/round {self.number} ({self.kind}, {self.status})'
