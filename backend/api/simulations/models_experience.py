"""P05 T2: presentation data for engine v2 scenarios (ADR-P05-001).

Kept apart from the engine schema. The scenario is a string id such as
'marketing_budget_v2', the same id the v2 views use.
Anything shown to learners must go through published(); drafts are never served.
"""
from django.conf import settings
from django.db import models


class ScenarioPresentationQuerySet(models.QuerySet):
    def published(self):
        return self.filter(status=ScenarioPresentation.STATUS_PUBLISHED)


class ScenarioPresentation(models.Model):
    STATUS_DRAFT = 'draft'
    STATUS_PUBLISHED = 'published'
    STATUS_CHOICES = [(STATUS_DRAFT, 'Draft'), (STATUS_PUBLISHED, 'Published')]
    LOCALE_CHOICES = [('en', 'English'), ('ar', 'Arabic')]
    BRIEFING_KEYS = ('title', 'role', 'context', 'objectives', 'constraints', 'success_criteria', 'tools')

    scenario = models.CharField(max_length=64, db_index=True)
    locale = models.CharField(max_length=5, choices=LOCALE_CHOICES)
    # keys: role, context, objectives, constraints, success_criteria, tools
    briefing = models.JSONField(default=dict, blank=True)
    is_tutorial = models.BooleanField(default=False)
    difficulty_labels = models.JSONField(default=dict, blank=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=STATUS_DRAFT)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = ScenarioPresentationQuerySet.as_manager()

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['scenario', 'locale'], name='sim_presentation_scenario_locale_unique'),
        ]

    def __str__(self):
        return f'{self.scenario}/{self.locale} ({self.status})'

    @classmethod
    def get_published(cls, scenario, locale):
        """The published row, or None. A draft is never returned."""
        return cls.objects.published().filter(scenario=scenario, locale=locale).first()


class AdvisorProfile(models.Model):
    scenario = models.CharField(max_length=64, db_index=True)
    key = models.SlugField(max_length=40)
    name_en = models.CharField(max_length=120)
    name_ar = models.CharField(max_length=120)
    viewpoint_en = models.TextField(blank=True, default='')
    viewpoint_ar = models.TextField(blank=True, default='')
    limits_en = models.TextField(blank=True, default='')
    limits_ar = models.TextField(blank=True, default='')
    consult_cost = models.JSONField(default=dict, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['scenario', 'key'], name='sim_advisor_scenario_key_unique'),
        ]
        ordering = ['scenario', 'key']

    def __str__(self):
        return f'{self.scenario}/{self.key}'


class DebriefMessage(models.Model):
    """P05 T13: one message of the grounded debrief chat. Owner is the session's user."""
    ROLE_CHOICES = [('user', 'Learner'), ('assistant', 'Coach')]

    session = models.ForeignKey(
        'simulations.SimulationSession', on_delete=models.CASCADE, related_name='debrief_messages')
    role = models.CharField(max_length=10, choices=ROLE_CHOICES)
    text = models.TextField()
    cited_ticks = models.JSONField(default=list, blank=True)
    source = models.CharField(max_length=10, blank=True, default='')  # 'ai' or 'template' for the coach
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['session_id', 'id']


class SimulationRunRank(models.Model):
    """P05 T14: the best finished run per (user, scenario, seed, difficulty, definition version)."""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='sim_run_ranks')
    scenario = models.CharField(max_length=64)
    seed = models.BigIntegerField()
    difficulty = models.CharField(max_length=20)
    definition_version = models.PositiveIntegerField(default=1)
    composite = models.FloatField()  # mean of the competency estimates, 0 to 1
    run = models.ForeignKey('simulations.SimulationSession', null=True, on_delete=models.SET_NULL,
                            related_name='+')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'scenario', 'seed', 'difficulty', 'definition_version'],
                name='sim_run_rank_unique'),
        ]
        indexes = [models.Index(fields=['scenario', 'seed', 'difficulty', '-composite'],
                                name='sim_run_rank_board_idx')]


class DailyChallenge(models.Model):
    """P05 T14: the same scenario and seed for everyone on one date."""
    date = models.DateField(unique=True)
    scenario = models.CharField(max_length=64)
    seed = models.BigIntegerField()
    difficulty = models.CharField(max_length=20, default='standard')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date']
