from rest_framework import serializers
from .models import (
    SimulationAIConfig,
    SimulationTemplate,
    SimulationPhase,
    SimulationSession,
    SimulationResult
)


class SimulationAIConfigSerializer(serializers.ModelSerializer):
    class Meta:
        model = SimulationAIConfig
        fields = '__all__'


class SimulationPhaseSerializer(serializers.ModelSerializer):
    class Meta:
        model = SimulationPhase
        fields = '__all__'


class SimulationTemplateListSerializer(serializers.ModelSerializer):
    """Lightweight serializer for list views."""

    domain_name = serializers.CharField(source='domain.name', read_only=True, default=None)
    category_name = serializers.CharField(source='category.name', read_only=True, default=None)

    class Meta:
        model = SimulationTemplate
        fields = [
            'id', 'slug', 'title', 'title_ar', 'description',
            'thumbnail', 'domain_name', 'category_name', 'difficulty',
            'experience_type', 'interface_type', 'estimated_minutes',
            'xp_reward', 'is_featured', 'completion_count', 'average_score',
            'simulation_mode'
        ]


class SimulationTemplateDetailSerializer(serializers.ModelSerializer):
    """Full simulation template with all phases."""

    phases = SimulationPhaseSerializer(many=True, read_only=True)
    domain_name = serializers.CharField(source='domain.name', read_only=True, default=None)
    category_name = serializers.CharField(source='category.name', read_only=True, default=None)

    class Meta:
        model = SimulationTemplate
        fields = '__all__'


class SimulationSessionSerializer(serializers.ModelSerializer):
    """Session state for active simulations."""

    template_title = serializers.CharField(source='template.title', read_only=True)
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
        choices=['choice', 'open_ended', 'code', 'conversation'],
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

    user_id = serializers.IntegerField()
    username = serializers.CharField()
    avatar = serializers.URLField(allow_null=True)
    score = serializers.IntegerField()
    grade = serializers.CharField()
    time_spent = serializers.IntegerField()
    completed_at = serializers.DateTimeField()
    rank = serializers.IntegerField()
