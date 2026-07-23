from django.db import models
from django.contrib.auth import get_user_model
from django.utils.text import slugify
from django.core.validators import MinValueValidator, MaxValueValidator

User = get_user_model()


class SimulationAIConfig(models.Model):
    """Domain-specific AI behavior configuration."""

    domain = models.CharField(max_length=30, unique=True, db_index=True)

    # System prompts (the "instruction files")
    narrator_prompt = models.TextField(
        help_text='System prompt for AI narrator - generates phase narratives')
    evaluator_prompt = models.TextField(
        help_text='System prompt for AI evaluator - scores decisions')
    coach_prompt = models.TextField(
        help_text='System prompt for AI coach - provides hints')
    npc_base_prompt = models.TextField(
        blank=True,
        help_text='Base system prompt for NPCs in this domain')

    # Evaluation rubric
    evaluation_rubric = models.JSONField(
        default=list,
        help_text='[{criterion, weight, description, score_examples}]')

    # Domain-specific settings
    feedback_style = models.CharField(
        max_length=20,
        default='balanced',
        choices=[
            ('direct', 'Direct'),
            ('socratic', 'Socratic'),
            ('balanced', 'Balanced'),
            ('encouraging', 'Encouraging')
        ])
    typical_resources = models.JSONField(
        default=list,
        help_text='Default resource types for this domain')
    typical_personas = models.JSONField(
        default=list,
        help_text='Common NPC archetypes for this domain')

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Simulation AI Config'
        verbose_name_plural = 'Simulation AI Configs'
        ordering = ['domain']

    def __str__(self):
        return f'{self.domain} AI Config'


class SimulationTemplate(models.Model):
    """Blueprint for a simulation experience."""

    EXPERIENCE_TYPES = [
        ('scenario', 'Decision Scenario'),
        ('debug', 'Debug Challenge'),
        ('incident', 'Incident Response'),
        ('conversation', 'Negotiation/Conversation'),
        ('campaign', 'Campaign Builder'),
        ('case_study', 'Case Study'),
        ('audit', 'Audit/Review'),
        ('build', 'Build/Create'),
    ]

    INTERFACE_TYPES = [
        ('narrative', 'Narrative + Choices'),
        ('dashboard', 'Metrics Dashboard'),
        ('code', 'Code Editor'),
        ('conversation', 'Chat/Conversation'),
        ('command_center', 'Command Center'),
        ('data', 'Data Explorer'),
    ]

    TIME_MODES = [
        ('relaxed', 'No Time Pressure'),
        ('soft', 'Timer No Penalty'),
        ('hard', 'Timer + Penalty')
    ]

    DIFFICULTY_LEVELS = [
        ('beginner', 'Beginner'),
        ('intermediate', 'Intermediate'),
        ('advanced', 'Advanced')
    ]

    # Identity
    title = models.CharField(max_length=255)
    title_ar = models.CharField(max_length=255, blank=True)
    slug = models.SlugField(unique=True, max_length=100, db_index=True)
    description = models.TextField()
    description_ar = models.TextField(blank=True)
    thumbnail = models.ImageField(
        upload_to='simulations/thumbnails/',
        null=True,
        blank=True)

    # Classification
    domain = models.ForeignKey(
        'courses.Domain',
        on_delete=models.SET_NULL,
        null=True,
        related_name='simulations')
    category = models.ForeignKey(
        'courses.CourseCategory',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='simulations')
    difficulty = models.CharField(
        max_length=20,
        choices=DIFFICULTY_LEVELS,
        default='intermediate',
        db_index=True)

    # Experience type
    experience_type = models.CharField(
        max_length=30,
        choices=EXPERIENCE_TYPES,
        default='scenario',
        db_index=True)

    # Interface
    interface_type = models.CharField(
        max_length=20,
        choices=INTERFACE_TYPES,
        default='narrative',
        db_index=True)

    # World Setup
    scenario_context = models.JSONField(
        default=dict,
        help_text='{"en": "...", "ar": "..."} — Initial world description')
    learner_role = models.JSONField(
        default=dict,
        help_text='{"title", "title_ar", "responsibilities", "constraints"}')
    resources_config = models.JSONField(
        default=list,
        help_text='[{id, name, name_ar, icon, initial_value, min, max, unit, visual_type}]')
    personas = models.JSONField(
        default=list,
        help_text='[{id, name, name_ar, role, personality_traits, communication_style}]')

    # Endings
    endings = models.JSONField(
        default=list,
        help_text='[{id, title, title_ar, conditions, grade, xp_multiplier, narrative, narrative_ar}]')

    # Events
    random_events = models.JSONField(
        default=list,
        help_text='[{id, trigger, probability, title, title_ar, description, impact}]')

    # Time & Scoring
    time_mode = models.CharField(
        max_length=15,
        choices=TIME_MODES,
        default='relaxed')
    max_score = models.IntegerField(
        default=100,
        validators=[MinValueValidator(1)])
    passing_score = models.IntegerField(
        default=60,
        validators=[MinValueValidator(0)])
    xp_reward = models.IntegerField(
        default=100,
        validators=[MinValueValidator(0)])
    estimated_minutes = models.IntegerField(
        default=20,
        validators=[MinValueValidator(1)])

    # AI Config (links to domain config, can override)
    ai_config = models.ForeignKey(
        SimulationAIConfig,
        on_delete=models.SET_NULL,
        null=True,
        related_name='templates')
    ai_config_overrides = models.JSONField(
        default=dict,
        blank=True,
        help_text='Override specific AI config fields for this simulation')

    # Course Integration
    course = models.ForeignKey(
        'courses.Course',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='simulations')
    is_capstone = models.BooleanField(
        default=False,
        help_text='Required for course certificate')

    # Status & Meta
    is_active = models.BooleanField(default=True, db_index=True)
    is_featured = models.BooleanField(default=False, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    # Cached stats
    completion_count = models.IntegerField(
        default=0,
        validators=[MinValueValidator(0)])
    average_score = models.FloatField(
        default=0.0,
        validators=[MinValueValidator(0.0), MaxValueValidator(100.0)])

    class Meta:
        ordering = ['-is_featured', '-created_at']
        indexes = [
            models.Index(fields=['is_active', 'is_featured']),
            models.Index(fields=['domain', 'difficulty']),
            models.Index(fields=['experience_type', 'interface_type']),
        ]

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title)
        super().save(*args, **kwargs)


class SimulationPhase(models.Model):
    """A single step within a simulation."""

    INPUT_MODES = [
        ('choices', 'Structured Choices'),
        ('open_ended', 'Free-form Text'),
        ('code', 'Code Submission'),
        ('conversation', 'NPC Conversation'),
        ('hybrid', 'Choices + Custom'),
    ]

    TIMEOUT_ACTIONS = [
        ('auto_worst', 'Auto worst'),
        ('auto_advance', 'Advance'),
        ('penalty_only', 'Penalty'),
        ('game_over', 'Game Over')
    ]

    template = models.ForeignKey(
        SimulationTemplate,
        on_delete=models.CASCADE,
        related_name='phases')
    phase_id = models.CharField(max_length=20, db_index=True)

    # Content
    title = models.CharField(max_length=255)
    title_ar = models.CharField(max_length=255, blank=True)
    narrative_prompt = models.TextField(
        help_text='Prompt for AI to generate this phase narrative dynamically')
    narrative_prompt_ar = models.TextField(blank=True)
    static_narrative = models.TextField(
        blank=True,
        help_text='If set, use this instead of AI generation (for hand-crafted phases)')
    static_narrative_ar = models.TextField(blank=True)

    # Input
    input_mode = models.CharField(
        max_length=15,
        choices=INPUT_MODES,
        default='choices')
    available_actions = models.JSONField(
        default=list,
        help_text='[{id, label, label_ar, description, hidden_consequences}]')
    evaluation_criteria = models.JSONField(
        default=list,
        help_text='For open_ended: [{criterion, weight, description}]')

    # Flow
    transitions = models.JSONField(
        default=dict,
        help_text='{"action_id": "next_phase_id"} or {"default": "next_phase_id"}')
    is_terminal = models.BooleanField(default=False)

    # Time
    time_limit_seconds = models.IntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1)])
    timeout_action = models.CharField(
        max_length=20,
        default='penalty_only',
        choices=TIMEOUT_ACTIONS)

    # Scoring
    max_phase_score = models.IntegerField(
        default=20,
        validators=[MinValueValidator(0)])

    # Persona active in this phase (optional)
    active_persona_id = models.CharField(max_length=50, blank=True)

    # Order
    order = models.IntegerField(default=0)

    class Meta:
        unique_together = ['template', 'phase_id']
        ordering = ['order']
        indexes = [
            models.Index(fields=['template', 'order']),
        ]

    def __str__(self):
        return f'{self.template.title} - {self.title}'


class SimulationSession(models.Model):
    """A user's active or completed simulation run."""

    STATUS_CHOICES = [
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
        ('abandoned', 'Abandoned'),
        ('timed_out', 'Timed Out'),
    ]

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='simulation_sessions')
    template = models.ForeignKey(
        SimulationTemplate,
        on_delete=models.CASCADE,
        related_name='sessions')

    # State
    current_phase = models.ForeignKey(
        SimulationPhase,
        on_delete=models.SET_NULL,
        null=True,
        related_name='active_sessions')
    environment_state = models.JSONField(default=dict)
    resources_state = models.JSONField(default=dict)
    decision_history = models.JSONField(
        default=list,
        help_text='[{phase_id, decision, ai_feedback, score, timestamp}]')
    npc_states = models.JSONField(
        default=dict,
        help_text='{"persona_id": {emotional_state, memory[]}}')
    active_events = models.JSONField(default=list)

    # Scoring
    current_score = models.IntegerField(
        default=0,
        validators=[MinValueValidator(0)])
    decisions_made = models.IntegerField(
        default=0,
        validators=[MinValueValidator(0)])
    hints_used = models.IntegerField(
        default=0,
        validators=[MinValueValidator(0)])

    # Status
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='in_progress',
        db_index=True)

    # Timing
    started_at = models.DateTimeField(auto_now_add=True, db_index=True)
    last_activity_at = models.DateTimeField(auto_now=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    total_time_seconds = models.IntegerField(
        default=0,
        validators=[MinValueValidator(0)])

    # Result
    ending_achieved = models.CharField(max_length=50, blank=True)
    final_grade = models.CharField(max_length=2, blank=True)
    attempt_number = models.IntegerField(
        default=1,
        validators=[MinValueValidator(1)])

    class Meta:
        ordering = ['-started_at']
        indexes = [
            models.Index(fields=['user', 'status']),
            models.Index(fields=['template', 'status']),
            models.Index(fields=['-started_at']),
        ]

    def __str__(self):
        return f'{self.user.username} - {self.template.title} ({self.status})'


class SimulationResult(models.Model):
    """Completed simulation analysis."""

    session = models.OneToOneField(
        SimulationSession,
        on_delete=models.CASCADE,
        related_name='result')
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='simulation_results')
    template = models.ForeignKey(
        SimulationTemplate,
        on_delete=models.CASCADE,
        related_name='results')

    # Scores
    final_score = models.IntegerField(validators=[MinValueValidator(0)])
    final_grade = models.CharField(max_length=2)
    score_breakdown = models.JSONField(default=list)

    # AI Analysis
    strengths = models.JSONField(default=list)
    weaknesses = models.JSONField(default=list)
    recommendations = models.JSONField(default=list)
    decision_patterns = models.JSONField(default=dict)

    # Metrics
    time_spent_seconds = models.IntegerField(validators=[MinValueValidator(0)])
    phases_completed = models.IntegerField(validators=[MinValueValidator(0)])
    hints_used = models.IntegerField(validators=[MinValueValidator(0)])
    optimal_decisions = models.IntegerField(validators=[MinValueValidator(0)])
    total_decisions = models.IntegerField(validators=[MinValueValidator(0)])

    # Gamification
    xp_awarded = models.IntegerField(
        default=0,
        validators=[MinValueValidator(0)])
    badges_earned = models.JSONField(default=list)

    completed_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ['-completed_at']
        indexes = [
            models.Index(fields=['user', '-completed_at']),
            models.Index(fields=['template', '-final_score']),
        ]

    def __str__(self):
        return f'{self.user.username} - {self.template.title} - {self.final_grade}'
