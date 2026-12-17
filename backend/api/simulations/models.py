from django.db import models
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.utils.text import slugify
from django.core.validators import MinValueValidator, MaxValueValidator
from datetime import timedelta

User = get_user_model()


class DomainSpecialization(models.Model):
    """Specialization within a domain (e.g., Performance Marketing within Marketing)"""
    
    domain = models.ForeignKey(
        'courses.Domain',
        on_delete=models.CASCADE,
        related_name='specializations'
    )
    name = models.CharField(max_length=200)
    name_ar = models.CharField(max_length=200, blank=True)
    slug = models.SlugField(unique=True, max_length=200)
    description = models.TextField()
    description_ar = models.TextField(blank=True)
    icon = models.CharField(max_length=50, blank=True)
    color_hex = models.CharField(max_length=7, default='#3B82F6')
    display_order = models.PositiveSmallIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['domain', 'display_order', 'name']
        verbose_name = 'Domain Specialization'
        verbose_name_plural = 'Domain Specializations'
        indexes = [
            models.Index(fields=['domain', 'slug']),
            models.Index(fields=['is_active']),
        ]
    
    def __str__(self):
        return f"{self.domain.name} → {self.name}"
    
    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)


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
    specialization = models.ForeignKey(
        'DomainSpecialization',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='simulations',
        help_text='Specialization within the domain (e.g., Performance Marketing)')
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

    # Simulation mode (Phase 1 addition)
    simulation_mode = models.CharField(
        max_length=10,
        choices=[('guided', 'Guided'), ('dynamic', 'Dynamic')],
        default='guided',
        help_text='Guided = predefined phases, Dynamic = AI-generated tasks')

    # For dynamic simulations
    profession_profile = models.ForeignKey(
        'ProfessionProfile',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='templates',
        help_text='Links to profession profile for dynamic simulation generation')
    duration_weeks = models.IntegerField(
        default=4,
        validators=[MinValueValidator(1)],
        help_text='Duration in weeks for dynamic simulations')

    # Interface
    interface_type = models.CharField(
        max_length=20,
        choices=INTERFACE_TYPES,
        default='narrative',
        db_index=True)

    # Learning Objectives & Skills
    learning_objectives = models.JSONField(
        default=list,
        blank=True,
        help_text='["Objective 1", "Objective 2", ...] — What the learner will achieve')
    target_skills = models.JSONField(
        default=list,
        blank=True,
        help_text='["Skill 1", "Skill 2", ...] — Skills practiced in this simulation')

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

    # P04: 1 = legacy engine, 2 = deterministic engine (behind SIM_ENGINE_V2_ENABLED)
    engine_version = models.PositiveSmallIntegerField(default=1)

    class Meta:
        ordering = ['-is_featured', '-created_at']
        indexes = [
            models.Index(fields=['is_active', 'is_featured']),
            models.Index(fields=['domain', 'difficulty']),
            models.Index(fields=['specialization', 'difficulty']),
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
    phase_id = models.CharField(max_length=50, db_index=True)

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

    # Simulation mode (Phase 1 addition)
    mode = models.CharField(
        max_length=10,
        choices=[('guided', 'Guided'), ('dynamic', 'Dynamic')],
        default='guided')

    # State (for guided mode)
    current_phase = models.ForeignKey(
        SimulationPhase,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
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

    # P04: engine pin and RNG seed (null/1 for every legacy session)
    engine_version = models.PositiveSmallIntegerField(default=1)
    seed = models.BigIntegerField(null=True, blank=True)
    # P05 T10: a branch made by rewinding another session of the same user.
    parent_session = models.ForeignKey(
        'self', null=True, blank=True, on_delete=models.SET_NULL, related_name='branches')
    branch_point_tick = models.PositiveIntegerField(null=True, blank=True)

    class Meta:
        ordering = ['-started_at']
        indexes = [
            models.Index(fields=['user', 'status']),
            models.Index(fields=['template', 'status']),
            models.Index(fields=['-started_at']),
        ]

    def __str__(self):
        return f'{self.user.username} - {self.template.title} ({self.status})'


class SimulationTickSnapshot(models.Model):
    """P04 (ADR-P04-005): engine state after one tick, zlib-compressed JSON."""
    session = models.ForeignKey(
        SimulationSession, on_delete=models.CASCADE, related_name='tick_snapshots')
    tick = models.PositiveIntegerField()
    state = models.BinaryField()
    events = models.JSONField(default=list, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['session_id', 'tick']
        constraints = [
            models.UniqueConstraint(fields=['session', 'tick'], name='sim_tick_snapshot_unique'),
        ]

    def __str__(self):
        return f'snapshot {self.session_id}@{self.tick}'


class SimCertificationRule(models.Model):
    """P04 T8 (ADR-P04-008): what a learner must show to earn a simulation certificate."""
    DIFFICULTY_CHOICES = [('beginner', 'Beginner'), ('intermediate', 'Intermediate'),
                          ('advanced', 'Advanced')]

    name = models.CharField(max_length=120)
    slug = models.SlugField(max_length=80, unique=True)
    competencies = models.JSONField(
        default=list, help_text='Required competency names, each must reach min_estimate')
    min_scenarios = models.PositiveSmallIntegerField(
        default=3, validators=[MinValueValidator(3)])
    min_difficulty = models.CharField(
        max_length=20, choices=DIFFICULTY_CHOICES, default='intermediate')
    min_estimate = models.FloatField(
        default=0.7, validators=[MinValueValidator(0.0), MaxValueValidator(1.0)])
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def clean(self):
        super().clean()
        if not isinstance(self.competencies, list) or not self.competencies:
            raise ValidationError({'competencies': 'At least one competency is required.'})

    def __str__(self):
        return self.name


class SimulationCertificate(models.Model):
    """P04 T8: a simulation-verified certificate. One per user and rule. No PDF yet."""
    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name='simulation_certificates')
    rule = models.ForeignKey(
        SimCertificationRule, on_delete=models.PROTECT, related_name='certificates')
    scenarios_passed = models.JSONField(default=list)  # template ids
    scores = models.JSONField(default=dict)            # {competency: lowest passing estimate}
    difficulty = models.CharField(max_length=20)
    verification_code = models.CharField(max_length=40, unique=True)
    issued_at = models.DateTimeField(auto_now_add=True)
    revoked_at = models.DateTimeField(null=True, blank=True)
    revoked_reason = models.CharField(max_length=300, blank=True, default='')

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['user', 'rule'], name='sim_certificate_user_rule_unique'),
        ]

    def __str__(self):
        return f'{self.verification_code} ({self.user_id})'


class SimulationAssessment(models.Model):
    """P04 T7: one competency assessment per finished engine v2 session.

    OneToOne to the session, so finishing twice cannot write a second one.
    Separate from ConceptMastery on purpose (ADR-P04-007).
    """
    session = models.OneToOneField(
        SimulationSession, on_delete=models.CASCADE, related_name='assessment')
    competencies = models.JSONField(default=dict, blank=True)  # {name: {alpha, beta, mean, n}}
    ticks_observed = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'assessment {self.session_id}'


class CompetencyEvidence(models.Model):
    """P04 T7: one piece of evidence, with the tick it came from."""
    assessment = models.ForeignKey(
        SimulationAssessment, on_delete=models.CASCADE, related_name='evidence')
    competency = models.CharField(max_length=64)
    rule = models.CharField(max_length=64)
    tick = models.PositiveIntegerField()
    positive = models.BooleanField()
    weight = models.FloatField(default=1.0)
    detail = models.CharField(max_length=300, blank=True, default='')

    class Meta:
        ordering = ['assessment_id', 'tick', 'rule', 'id']

    def __str__(self):
        return f'{self.rule}@{self.tick}'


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


# ============================================================================
# DYNAMIC SIMULATION MODELS (Phase 1)
# ============================================================================

class ProfessionProfile(models.Model):
    """Defines what a profession covers — AI generates scenarios from this."""

    domain = models.OneToOneField(
        'courses.Domain',
        on_delete=models.CASCADE,
        related_name='profession_profile')

    # What responsibilities does this profession have?
    responsibilities = models.JSONField(
        default=list,
        help_text='List of responsibility areas, e.g. ["strategy", "budget", "analytics"]')

    # What metrics matter in this profession?
    kpis = models.JSONField(
        default=list,
        help_text='List of KPI dicts: [{"id": "roas", "name": "ROAS", "unit": "x", "good": 3.0}]')

    # What tools/platforms are used?
    tools = models.JSONField(
        default=list,
        help_text='List of tools: ["google_ads", "meta_ads", "analytics"]')

    # What external factors affect this profession?
    market_dynamics = models.JSONField(
        default=list,
        help_text='List of dynamics: ["competitor_actions", "trends", "budget_changes"]')

    # Seniority levels and what each covers
    seniority_levels = models.JSONField(
        default=list,
        help_text='[{"level": "junior", "focus": ["execution"], "weeks": 4}]')

    # Company templates for scenario generation
    company_templates = models.JSONField(
        default=list,
        help_text='[{"name": "TechCorp", "size": "50", "industry": "SaaS"}]')

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Profession Profile'
        verbose_name_plural = 'Profession Profiles'
        ordering = ['domain__name']

    def __str__(self):
        return f'{self.domain.name} Profession Profile'


class SimulationWorld(models.Model):
    """Evolving state of a dynamic simulation environment."""

    session = models.OneToOneField(
        SimulationSession,
        on_delete=models.CASCADE,
        related_name='world')

    # The company/project context
    company_context = models.JSONField(
        default=dict,
        help_text='{"name": "TechCorp", "size": "50", "industry": "SaaS", "situation": "..."}')

    # Current market/environment state
    market_state = models.JSONField(
        default=dict,
        help_text='{"competitors": [...], "trends": [...], "season": "Q4"}')

    # People/stakeholders
    stakeholders = models.JSONField(
        default=list,
        help_text='[{"name": "CEO", "role": "...", "mood": "neutral", "trust": 70}]')

    # Active projects/campaigns/initiatives
    active_projects = models.JSONField(
        default=list,
        help_text='[{"id": "campaign_1", "name": "...", "status": "active", "metrics": {...}}]')

    # Current KPI values (change with decisions)
    kpi_values = models.JSONField(
        default=dict,
        help_text='{"roas": 2.1, "cac": 45, "engagement": 3.2}')

    # Timeline
    simulation_day = models.IntegerField(default=1)
    simulation_week = models.IntegerField(default=1)

    # Upcoming scheduled events
    upcoming_events = models.JSONField(
        default=list,
        help_text='[{"day": 5, "type": "competitor_launch", "description": "..."}]')

    # History log (for AI context)
    world_log = models.JSONField(
        default=list,
        help_text='[{"week": 1, "event": "...", "impact": {...}}]')

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Simulation World'
        verbose_name_plural = 'Simulation Worlds'
        ordering = ['-updated_at']

    def __str__(self):
        return f'World for {self.session.user.email} - Week {self.simulation_week}'


class SimulationTask(models.Model):
    """A specific professional task within a dynamic simulation."""

    INPUT_TYPES = [
        ('decision', 'Make a Decision'),
        ('allocation', 'Allocate Resources/Budget'),
        ('creation', 'Create Content/Strategy/Plan'),
        ('analysis', 'Analyze Data & Report'),
        ('communication', 'Stakeholder Communication'),
        ('prioritization', 'Prioritize Competing Demands'),
    ]

    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('active', 'Active'),
        ('completed', 'Completed'),
        ('expired', 'Expired'),
    ]

    session = models.ForeignKey(
        SimulationSession,
        on_delete=models.CASCADE,
        related_name='tasks')

    # What responsibility area this task covers
    responsibility_area = models.CharField(max_length=50)

    # Task content
    title = models.CharField(max_length=255)
    title_ar = models.CharField(max_length=255, blank=True)
    description = models.TextField()
    description_ar = models.TextField(blank=True)
    context = models.JSONField(
        default=dict,
        help_text='Additional context specific to this task')

    # Input configuration
    input_type = models.CharField(max_length=20, choices=INPUT_TYPES)
    options = models.JSONField(
        default=list,
        blank=True,
        help_text='For decision type: list of choice objects')
    constraints = models.JSONField(
        default=dict,
        help_text='{"deadline_day": 5, "budget_limit": 50000}')

    # Response and evaluation
    learner_response = models.JSONField(null=True, blank=True)
    ai_evaluation = models.JSONField(null=True, blank=True)
    score = models.IntegerField(default=0)
    max_score = models.IntegerField(default=20)

    # Status
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending')
    order = models.IntegerField(default=0)

    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = 'Simulation Task'
        verbose_name_plural = 'Simulation Tasks'
        ordering = ['session', 'order']
        indexes = [
            models.Index(fields=['session', 'status']),
            models.Index(fields=['session', 'order']),
        ]

    def __str__(self):
        return f'{self.title} ({self.status})'


# ============================================================================
# CAREER JOURNEY SYSTEM (Phase 2)
# ============================================================================

class CareerJourney(models.Model):
    """A progressive career path with multiple simulations (Week 1 → Week 12 journey)."""
    
    JOURNEY_TYPES = [
        ('professional', 'Professional Journey'),
        ('specialization', 'Specialization Track'),
        ('certification', 'Certification Path'),
    ]
    
    domain = models.ForeignKey(
        'courses.Domain',
        on_delete=models.CASCADE,
        related_name='career_journeys'
    )
    specialization = models.ForeignKey(
        'DomainSpecialization',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='career_journeys',
        help_text='Optional specialization focus'
    )
    
    title = models.CharField(max_length=255)
    title_ar = models.CharField(max_length=255, blank=True)
    slug = models.SlugField(unique=True, max_length=200)
    description = models.TextField()
    description_ar = models.TextField(blank=True)
    thumbnail = models.ImageField(
        upload_to='journeys/thumbnails/',
        null=True,
        blank=True)
    
    # Journey configuration
    journey_type = models.CharField(
        max_length=20,
        choices=JOURNEY_TYPES,
        default='professional')
    duration_weeks = models.IntegerField(
        default=12,
        validators=[MinValueValidator(1), MaxValueValidator(52)])
    estimated_hours = models.IntegerField(default=20)
    
    # Progression
    difficulty_progression = models.JSONField(
        default=list,
        help_text='[{"week": 1, "difficulty": "beginner"}, {"week": 4, "difficulty": "intermediate"}, ...]')
    
    # Recurring elements
    recurring_clients = models.JSONField(
        default=list,
        help_text='[{"id": "client_1", "name": "Acme Corp", "name_ar": "شركة أكما", "type": "internal", "frequency": "every_2_weeks"}]')
    recurring_projects = models.JSONField(
        default=list,
        help_text='[{"id": "project_1", "name": "Q1 Marketing Campaign", "name_ar": "حملة التسويق الأولى", "duration_weeks": 12}]')
    recurring_team_members = models.JSONField(
        default=list,
        help_text='[{"id": "team_1", "name": "Sarah", "role": "Senior Manager", "personality": "supportive"}]')
    
    # Simulations in this journey
    simulations = models.ManyToManyField(
        SimulationTemplate,
        through='JourneySimulation',
        related_name='career_journeys')
    
    # Status
    is_active = models.BooleanField(default=True)
    is_featured = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-is_featured', '-created_at']
        verbose_name = 'Career Journey'
        verbose_name_plural = 'Career Journeys'
        indexes = [
            models.Index(fields=['domain', 'journey_type']),
            models.Index(fields=['is_active', 'is_featured']),
        ]
    
    def __str__(self):
        return f"{self.domain.name}: {self.title}"
    
    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title)
        super().save(*args, **kwargs)


class JourneySimulation(models.Model):
    """Link between CareerJourney and SimulationTemplate with progression context."""
    
    journey = models.ForeignKey(
        CareerJourney,
        on_delete=models.CASCADE,
        related_name='journey_simulations')
    simulation = models.ForeignKey(
        SimulationTemplate,
        on_delete=models.CASCADE,
        related_name='journey_links')
    
    # Progression context
    week_number = models.IntegerField(
        validators=[MinValueValidator(1)])
    phase_in_journey = models.CharField(
        max_length=50,
        help_text='e.g., "Week 1-3: Foundation", "Week 4-6: Intermediate"')
    
    # Recurring element context for this simulation
    client_id = models.CharField(
        max_length=50,
        blank=True,
        help_text='Reference to recurring client in journey.recurring_clients')
    project_id = models.CharField(
        max_length=50,
        blank=True,
        help_text='Reference to recurring project in journey.recurring_projects')
    team_member_id = models.CharField(
        max_length=50,
        blank=True,
        help_text='Reference to recurring team member in journey.recurring_team_members')
    
    # Context override
    context_override = models.JSONField(
        default=dict,
        help_text='Override simulation context for this journey phase')
    
    # Order within journey
    order = models.IntegerField(default=0)
    
    class Meta:
        unique_together = ['journey', 'week_number']
        ordering = ['journey', 'order']
        verbose_name = 'Journey Simulation'
        verbose_name_plural = 'Journey Simulations'
    
    def __str__(self):
        return f"{self.journey.title} - Week {self.week_number}: {self.simulation.title}"


class SimulationSequence(models.Model):
    """A sequence of simulations for a specialization (Week 1 → Week 12 journey)."""
    
    specialization = models.ForeignKey(
        'DomainSpecialization',
        on_delete=models.CASCADE,
        related_name='sequences'
    )
    
    title = models.CharField(max_length=255)
    title_ar = models.CharField(max_length=255, blank=True)
    slug = models.SlugField(unique=True, max_length=200, db_index=True)
    description = models.TextField()
    description_ar = models.TextField(blank=True)
    
    # Sequence configuration
    sequence_data = models.JSONField(
        default=list,
        help_text='[{week, day, simulation_template_slug, required, description}]'
    )
    total_weeks = models.IntegerField(default=12)
    estimated_hours = models.IntegerField(default=40)
    xp_total = models.IntegerField(default=10000)
    
    # Status
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['specialization', 'total_weeks']
        verbose_name = 'Simulation Sequence'
        verbose_name_plural = 'Simulation Sequences'
        indexes = [
            models.Index(fields=['specialization', 'is_active']),
        ]
    
    def __str__(self):
        return f"{self.specialization.name} Sequence: {self.title}"
    
    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title)
        super().save(*args, **kwargs)


class UserCareerJourney(models.Model):
    """A user's progress through a CareerJourney."""
    
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='career_journeys')
    journey = models.ForeignKey(
        CareerJourney,
        on_delete=models.CASCADE,
        related_name='user_journeys')
    
    # Progress
    current_week = models.IntegerField(default=1)
    completed_simulations = models.JSONField(
        default=list,
        help_text='[{"simulation_id": 1, "completed_at": "2024-01-15", "score": 85}]')
    current_simulation = models.ForeignKey(
        SimulationTemplate,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='user_active_journeys')
    
    # Status
    STATUS_CHOICES = [
        ('not_started', 'Not Started'),
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
        ('paused', 'Paused'),
    ]
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='not_started')
    
    # Timing
    started_at = models.DateTimeField(auto_now_add=True)
    last_activity_at = models.DateTimeField(auto_now=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    
    # XP and rewards
    total_xp_earned = models.IntegerField(default=0)
    badges_earned = models.JSONField(default=list)
    
    class Meta:
        unique_together = ['user', 'journey']
        ordering = ['-started_at']
        verbose_name = 'User Career Journey'
        verbose_name_plural = 'User Career Journeys'
        indexes = [
            models.Index(fields=['user', 'status']),
            models.Index(fields=['journey', 'status']),
        ]
    
    def __str__(self):
        return f"{self.user.username} - {self.journey.title}"
    
    def update_progress(self, simulation_id: int, score: int, completed: bool = True):
        """Update journey progress after simulation completion."""
        from django.utils import timezone
        
        # Check if this simulation is already completed
        completed_sims = self.completed_simulations.copy()
        existing = next((s for s in completed_sims if s.get('simulation_id') == simulation_id), None)
        
        if existing:
            # Update existing record
            existing['score'] = max(existing.get('score', 0), score)
            if completed and not existing.get('completed_at'):
                existing['completed_at'] = timezone.now().isoformat()
        else:
            # Add new record
            completed_sims.append({
                'simulation_id': simulation_id,
                'score': score,
                'completed_at': timezone.now().isoformat() if completed else None
            })
        
        self.completed_simulations = completed_sims
        
        # Update current week based on completed simulations
        if completed:
            self.current_week = min(len(completed_sims), self.journey.duration_weeks)
            if len(completed_sims) >= self.journey.duration_weeks:
                self.status = 'completed'
                self.completed_at = timezone.now()
        
        self.total_xp_earned += int(score * 0.1)  # 10% of score as XP
        self.save()


# ============================================================================
# PART 6: RISK MITIGATION MODELS
# ============================================================================


class UserRecommendation(models.Model):
    """Smart recommendations for users based on their progress and preferences."""
    
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='recommendations'
    )
    simulation = models.ForeignKey(
        SimulationTemplate,
        on_delete=models.CASCADE,
        related_name='recommendations'
    )
    reason = models.CharField(
        max_length=200,
        help_text='Why this simulation was recommended'
    )
    priority = models.IntegerField(
        default=5,
        validators=[MinValueValidator(1), MaxValueValidator(10)],
        help_text='Priority level (1=lowest, 10=highest)'
    )
    is_viewed = models.BooleanField(default=False)
    is_clicked = models.BooleanField(default=False)
    is_completed = models.BooleanField(default=False)
    session_data = models.JSONField(
        default=dict,
        help_text='Additional context for the recommendation'
    )
    recommended_at = models.DateTimeField(auto_now_add=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['-recommended_at']
        indexes = [
            models.Index(fields=['user', 'is_viewed']),
            models.Index(fields=['user', 'is_completed']),
        ]
    
    def __str__(self):
        return f"Recommendation for {self.user.username}: {self.simulation.title}"


class RecommendationReason(models.Model):
    """Predefined reasons for recommendations."""
    
    name = models.CharField(max_length=50, unique=True)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = 'Recommendation Reason'
        verbose_name_plural = 'Recommendation Reasons'
    
    def __str__(self):
        return self.name


class SimulationVersion(models.Model):
    """Version tracking for simulation templates."""
    
    simulation = models.ForeignKey(
        SimulationTemplate,
        on_delete=models.CASCADE,
        related_name='versions'
    )
    version_number = models.CharField(max_length=20)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)
    changelog = models.TextField(
        blank=True,
        help_text='What changed in this version'
    )
    reviewed_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='simulation_versions_reviewed'
    )
    
    class Meta:
        ordering = ['-version_number']
        indexes = [
            models.Index(fields=['simulation', 'is_active']),
        ]
    
    def __str__(self):
        return f"{self.simulation.title} v{self.version_number}"


class DomainUpdateCycle(models.Model):
    """Domain-specific update cycles for content maintenance."""
    
    REVIEW_CYCLES = [
        ('monthly', 'Monthly'),
        ('quarterly', 'Quarterly'),
        ('biannual', 'Bi-Annual'),
        ('annual', 'Annual')
    ]
    
    domain = models.OneToOneField(
        'courses.Domain',
        on_delete=models.CASCADE,
        related_name='update_cycle'
    )
    review_cycle = models.CharField(
        max_length=20,
        choices=REVIEW_CYCLES,
        default='quarterly',
        help_text='How often this domain should be reviewed'
    )
    last_reviewed_at = models.DateTimeField(null=True, blank=True)
    next_review_due = models.DateTimeField(null=True, blank=True)
    review_notes = models.TextField(
        blank=True,
        help_text='Notes from last review'
    )
    is_reviewed = models.BooleanField(default=False)
    reviewed_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='domains_reviewed'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Domain Update Cycle'
        verbose_name_plural = 'Domain Update Cycles'
        ordering = ['next_review_due']
    
    def __str__(self):
        return f"{self.domain.name} Update Cycle"
    
    def update_next_review(self):
        """Calculate next review date based on review cycle."""
        if not self.last_reviewed_at:
            self.last_reviewed_at = timezone.now()
        
        if self.review_cycle == 'monthly':
            self.next_review_due = self.last_reviewed_at + timedelta(days=30)
        elif self.review_cycle == 'quarterly':
            self.next_review_due = self.last_reviewed_at + timedelta(days=90)
        elif self.review_cycle == 'biannual':
            self.next_review_due = self.last_reviewed_at + timedelta(days=180)
        elif self.review_cycle == 'annual':
            self.next_review_due = self.last_reviewed_at + timedelta(days=365)
        self.save()


class SimulationFeedback(models.Model):
    """User feedback for outdated or problematic content."""
    
    FEEDBACK_TYPES = [
        ('outdated', 'Outdated Content'),
        ('inaccurate', 'Inaccurate Information'),
        ('confusing', 'Confusing Instructions'),
        ('broken', 'Broken Simulation'),
        ('other', 'Other')
    ]
    
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='simulation_feedback'
    )
    simulation = models.ForeignKey(
        SimulationTemplate,
        on_delete=models.CASCADE,
        related_name='feedback'
    )
    feedback_type = models.CharField(
        max_length=20,
        choices=FEEDBACK_TYPES
    )
    description = models.TextField()
    is_resolved = models.BooleanField(default=False)
    resolution_notes = models.TextField(
        blank=True,
        help_text='Notes from admin resolution'
    )
    resolved_at = models.DateTimeField(null=True, blank=True)
    resolved_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='feedback_resolved'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Simulation Feedback'
        verbose_name_plural = 'Simulation Feedback'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['simulation', 'is_resolved']),
            models.Index(fields=['user', 'created_at']),
        ]
    
    def __str__(self):
        return f"{self.user.username} - {self.simulation.title} ({self.feedback_type})"


# Note: Fields are added via migration 0006_risk_mitigation.py to avoid duplicate definitions
# The add_to_class approach was causing issues with Django's migration system

from .models_experience import (  # noqa: E402,F401
    AdvisorProfile, DailyChallenge, DebriefMessage, ScenarioPresentation, SimulationRunRank,
)
from .models_specs import ScenarioSpec  # noqa: E402,F401
from .models_rounds import SimulationRound  # noqa: E402,F401
from .models_instructor import InstructorRun, InstructorRunMember  # noqa: E402,F401
