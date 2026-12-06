from rest_framework import serializers
from api.core.engines.localization import LocalizedSerializerMixin, get_request_language
from .action_public import public_actions
from .models import (
    SimulationAIConfig,
    SimulationTemplate,
    SimulationPhase,
    SimulationSession,
    SimulationResult,
    DomainSpecialization,
    SimulationSequence,
    CareerJourney,
    JourneySimulation,
    UserCareerJourney,
    UserRecommendation,
    RecommendationReason,
    SimulationVersion,
    DomainUpdateCycle,
    SimulationFeedback
)


class SimulationAIConfigSerializer(serializers.ModelSerializer):
    class Meta:
        model = SimulationAIConfig
        fields = '__all__'


# Learner-visible phase fields. Rubric, transitions, AI prompts, scores and
# timeout_action are server-only.
PUBLIC_PHASE_FIELDS = (
    'phase_id', 'title', 'title_ar', 'static_narrative', 'static_narrative_ar',
    'input_mode', 'available_actions', 'is_terminal', 'time_limit_seconds', 'order',
)

# Template fields hidden from non-staff: AI wiring, and outcomes/events that
# spoil the simulation. The frontend does not read them.
STAFF_ONLY_TEMPLATE_FIELDS = ('ai_config', 'ai_config_overrides', 'endings', 'random_events')


def _is_staff(context):
    user = getattr(context.get('request'), 'user', None)
    return bool(user and user.is_authenticated and user.is_staff)


class SimulationPhaseSerializer(serializers.ModelSerializer):
    class Meta:
        model = SimulationPhase
        fields = '__all__'

    def to_representation(self, instance):
        data = super().to_representation(instance)
        if not _is_staff(self.context):
            # Allow-list: new model fields stay private until added here.
            data = {k: data[k] for k in PUBLIC_PHASE_FIELDS if k in data}
            data['available_actions'] = public_actions(data.get('available_actions'))
        return data


class SimulationTemplateListSerializer(LocalizedSerializerMixin, serializers.ModelSerializer):
    """Lightweight serializer for list views — title/description in request language."""

    localized_fields = ['title', 'description']
    domain_name = serializers.SerializerMethodField()
    category_name = serializers.CharField(source='category.name', read_only=True, default=None)
    phase_count = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = SimulationTemplate
        fields = [
            'id', 'slug', 'title', 'description',
            'thumbnail', 'domain_name', 'category_name', 'difficulty',
            'experience_type', 'interface_type', 'estimated_minutes',
            'xp_reward', 'is_featured', 'completion_count', 'average_score',
            'simulation_mode', 'phase_count'
        ]

    def get_domain_name(self, obj):
        if not obj.domain:
            return None
        lang = get_request_language(self.context)
        if lang == 'ar':
            name_ar = getattr(obj.domain, 'name_ar', None)
            if name_ar:
                return name_ar
        return obj.domain.name


class SimulationTemplateDetailSerializer(serializers.ModelSerializer):
    """Full simulation template with all phases."""

    phases = SimulationPhaseSerializer(many=True, read_only=True)
    domain_name = serializers.CharField(source='domain.name', read_only=True, default=None)
    category_name = serializers.CharField(source='category.name', read_only=True, default=None)

    class Meta:
        model = SimulationTemplate
        fields = '__all__'

    def to_representation(self, instance):
        data = super().to_representation(instance)
        if not _is_staff(self.context):
            for key in STAFF_ONLY_TEMPLATE_FIELDS:
                data.pop(key, None)
            ctx = data.get('scenario_context')
            if isinstance(ctx, dict):
                # PR 208 stores a balance report here; learners must not see it.
                data['scenario_context'] = {k: v for k, v in ctx.items() if k != 'balance'}
        return data


class SimulationSessionSerializer(serializers.ModelSerializer):
    """Session state for active simulations."""

    template_title = serializers.CharField(source='template.title', read_only=True)
    template_slug = serializers.SlugRelatedField(
        source='template', slug_field='slug', read_only=True
    )
    current_phase_title = serializers.CharField(
        source='current_phase.title',
        read_only=True,
        allow_null=True
    )

    class Meta:
        model = SimulationSession
        fields = '__all__'
        read_only_fields = ['user', 'started_at', 'last_activity_at']


class SimulationStartRequestSerializer(serializers.Serializer):
    """Request to start a new simulation."""
    template_slug = serializers.SlugField()


class SimulationDecisionRequestSerializer(serializers.Serializer):
    """Request to submit a decision."""

    decision_type = serializers.ChoiceField(
        choices=['choice', 'open_ended', 'code', 'conversation', 'hybrid'],
        required=True
    )
    decision_data = serializers.JSONField(required=True)
    time_spent_seconds = serializers.IntegerField(required=False, default=0)


class SimulationHintRequestSerializer(serializers.Serializer):
    """Request for a hint."""

    hint_level = serializers.IntegerField(min_value=1, max_value=3, default=1)


class SimulationNPCRequestSerializer(serializers.Serializer):
    """Request to chat with NPC."""

    persona_id = serializers.CharField(required=True)
    message = serializers.CharField(required=True)


class SimulationResultSerializer(serializers.ModelSerializer):
    """Full simulation result with AI analysis."""

    template_title = serializers.CharField(source='template.title', read_only=True)
    user_email = serializers.EmailField(source='user.email', read_only=True)

    class Meta:
        model = SimulationResult
        fields = '__all__'


class LeaderboardEntrySerializer(serializers.Serializer):
    """Leaderboard entry."""

    user_id = serializers.IntegerField(allow_null=True, required=False)  # staff only
    is_self = serializers.BooleanField(default=False)
    username = serializers.CharField()
    avatar = serializers.URLField(allow_null=True)
    score = serializers.IntegerField()
    grade = serializers.CharField()
    time_spent = serializers.IntegerField()
    completed_at = serializers.DateTimeField()
    rank = serializers.IntegerField()


# ============================================================================
# DOMAIN SPECIALIZATION SERIALIZERS
# ============================================================================

class DomainSpecializationSerializer(LocalizedSerializerMixin, serializers.ModelSerializer):
    """Serializer for domain specializations — name/description in request language."""

    localized_fields = ['name', 'description']
    domain_name = serializers.CharField(source='domain.name', read_only=True)
    simulation_count = serializers.SerializerMethodField()

    class Meta:
        model = DomainSpecialization
        fields = [
            'id', 'domain', 'domain_name', 'name', 'slug',
            'description', 'icon', 'color_hex',
            'display_order', 'is_active', 'simulation_count', 'created_at'
        ]
        read_only_fields = ['created_at']

    def get_simulation_count(self, obj):
        return obj.simulations.filter(is_active=True).count()


class DomainSpecializationListSerializer(LocalizedSerializerMixin, serializers.ModelSerializer):
    """Lightweight serializer for specialization lists — name in request language."""

    localized_fields = ['name']
    domain_name = serializers.CharField(source='domain.name', read_only=True)
    simulation_count = serializers.SerializerMethodField()

    class Meta:
        model = DomainSpecialization
        fields = [
            'id', 'domain', 'domain_name', 'name', 'slug',
            'icon', 'color_hex', 'simulation_count'
        ]

    def get_simulation_count(self, obj):
        return obj.simulations.filter(is_active=True).count()


# ============================================================================
# CAREER JOURNEY SERIALIZERS
# ============================================================================

class CareerJourneyListSerializer(LocalizedSerializerMixin, serializers.ModelSerializer):
    """Lightweight serializer for career journey lists — title/description in request language."""

    localized_fields = ['title', 'description']
    domain_name = serializers.CharField(source='domain.name', read_only=True)
    specialization_name = serializers.CharField(source='specialization.name', read_only=True, allow_null=True)
    simulation_count = serializers.SerializerMethodField()

    class Meta:
        model = CareerJourney
        fields = [
            'id', 'domain', 'domain_name', 'specialization', 'specialization_name',
            'title', 'slug', 'description', 'thumbnail',
            'journey_type', 'duration_weeks', 'estimated_hours',
            'is_active', 'is_featured', 'simulation_count', 'created_at'
        ]
        read_only_fields = ['created_at']

    def get_simulation_count(self, obj):
        return obj.journey_simulations.count()


class CareerJourneyDetailSerializer(serializers.ModelSerializer):
    """Full serializer for career journey details."""
    
    domain_name = serializers.CharField(source='domain.name', read_only=True)
    specialization_name = serializers.CharField(source='specialization.name', read_only=True, allow_null=True)
    journey_simulations = serializers.SerializerMethodField()
    
    class Meta:
        model = CareerJourney
        fields = [
            'id', 'domain', 'domain_name', 'specialization', 'specialization_name',
            'title', 'title_ar', 'slug', 'description', 'description_ar', 'thumbnail',
            'journey_type', 'duration_weeks', 'estimated_hours',
            'difficulty_progression', 'recurring_clients', 'recurring_projects', 'recurring_team_members',
            'is_active', 'is_featured', 'journey_simulations', 'created_at'
        ]
        read_only_fields = ['created_at']
    
    def get_journey_simulations(self, obj):
        from .serializers import JourneySimulationSerializer
        return JourneySimulationSerializer(obj.journey_simulations.select_related('simulation').all(), many=True).data


class JourneySimulationSerializer(serializers.ModelSerializer):
    """Serializer for journey simulation links."""
    
    simulation_title = serializers.CharField(source='simulation.title', read_only=True)
    simulation_slug = serializers.SlugField(source='simulation.slug', read_only=True)
    simulation_thumbnail = serializers.ImageField(source='simulation.thumbnail', read_only=True)
    simulation_difficulty = serializers.CharField(source='simulation.difficulty', read_only=True)
    
    class Meta:
        model = JourneySimulation
        fields = [
            'id', 'journey', 'simulation', 'simulation_title', 'simulation_slug',
            'simulation_thumbnail', 'simulation_difficulty', 'week_number',
            'phase_in_journey', 'client_id', 'project_id', 'team_member_id',
            'context_override', 'order'
        ]


class UserCareerJourneySerializer(serializers.ModelSerializer):
    """Serializer for user career journey progress."""
    
    journey_title = serializers.CharField(source='journey.title', read_only=True)
    journey_slug = serializers.SlugField(source='journey.slug', read_only=True)
    domain_name = serializers.CharField(source='journey.domain.name', read_only=True)
    current_simulation_title = serializers.CharField(source='current_simulation.title', read_only=True, allow_null=True)
    
    class Meta:
        model = UserCareerJourney
        fields = [
            'id', 'user', 'journey', 'journey_title', 'journey_slug',
            'domain_name', 'current_week', 'completed_simulations',
            'current_simulation', 'current_simulation_title', 'status',
            'started_at', 'last_activity_at', 'completed_at',
            'total_xp_earned', 'badges_earned'
        ]
        read_only_fields = ['started_at', 'last_activity_at', 'completed_at']


class UserCareerJourneyCreateSerializer(serializers.Serializer):
    """Serializer for creating a user career journey."""
    journey_slug = serializers.SlugField()


# ============================================================================
# SIMULATION SEQUENCE SERIALIZERS
# ============================================================================

class SimulationSequenceSerializer(serializers.ModelSerializer):
    """Serializer for simulation sequences."""
    
    specialization_name = serializers.CharField(source='specialization.name', read_only=True)
    
    class Meta:
        model = SimulationSequence
        fields = [
            'id', 'specialization', 'specialization_name', 'title', 'title_ar',
            'description', 'description_ar', 'sequence_data', 'total_weeks',
            'estimated_hours', 'xp_total', 'is_active', 'created_at'
        ]
        read_only_fields = ['created_at']


# ============================================================================
# RISK MITIGATION SERIALIZERS (Part 6)
# ============================================================================

class UserRecommendationSerializer(serializers.ModelSerializer):
    """Serializer for user recommendations."""
    
    simulation_title = serializers.CharField(source='simulation.title', read_only=True)
    simulation_slug = serializers.SlugField(source='simulation.slug', read_only=True)
    simulation_thumbnail = serializers.ImageField(source='simulation.thumbnail', read_only=True)
    simulation_difficulty = serializers.CharField(source='simulation.difficulty', read_only=True)
    
    class Meta:
        model = UserRecommendation
        fields = [
            'id', 'user', 'simulation', 'simulation_title', 'simulation_slug',
            'simulation_thumbnail', 'simulation_difficulty', 'reason', 'priority',
            'is_viewed', 'is_clicked', 'is_completed', 'session_data',
            'recommended_at', 'created_at', 'updated_at'
        ]
        read_only_fields = ['user', 'recommended_at', 'created_at', 'updated_at']


class RecommendationReasonSerializer(serializers.ModelSerializer):
    """Serializer for recommendation reasons."""
    
    class Meta:
        model = RecommendationReason
        fields = ['id', 'name', 'description', 'is_active', 'created_at']
        read_only_fields = ['created_at']


class SimulationVersionSerializer(serializers.ModelSerializer):
    """Serializer for simulation versions."""
    
    simulation_title = serializers.CharField(source='simulation.title', read_only=True)
    reviewed_by_name = serializers.CharField(source='reviewed_by.get_full_name', read_only=True, allow_null=True)
    
    class Meta:
        model = SimulationVersion
        fields = [
            'id', 'simulation', 'simulation_title', 'version_number',
            'created_at', 'updated_at', 'is_active', 'changelog',
            'reviewed_by', 'reviewed_by_name'
        ]
        read_only_fields = ['created_at', 'updated_at']


class DomainUpdateCycleSerializer(serializers.ModelSerializer):
    """Serializer for domain update cycles."""
    
    domain_name = serializers.CharField(source='domain.name', read_only=True)
    reviewed_by_name = serializers.CharField(source='reviewed_by.get_full_name', read_only=True, allow_null=True)
    
    class Meta:
        model = DomainUpdateCycle
        fields = [
            'id', 'domain', 'domain_name', 'review_cycle',
            'last_reviewed_at', 'next_review_due', 'review_notes',
            'is_reviewed', 'reviewed_by', 'reviewed_by_name',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['created_at', 'updated_at']


class SimulationFeedbackSerializer(serializers.ModelSerializer):
    """Serializer for simulation feedback."""
    
    simulation_title = serializers.CharField(source='simulation.title', read_only=True)
    user_email = serializers.EmailField(source='user.email', read_only=True)
    resolved_by_name = serializers.CharField(source='resolved_by.get_full_name', read_only=True, allow_null=True)
    
    class Meta:
        model = SimulationFeedback
        fields = [
            'id', 'user', 'user_email', 'simulation', 'simulation_title',
            'feedback_type', 'description', 'is_resolved', 'resolution_notes',
            'resolved_at', 'resolved_by', 'resolved_by_name',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['user', 'created_at', 'updated_at']
