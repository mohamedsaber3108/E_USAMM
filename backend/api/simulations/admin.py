from django.contrib import admin, messages
from unfold.admin import ModelAdmin
from .models import (
    SimulationAIConfig,
    SimulationTemplate,
    SimulationPhase,
    SimulationSession,
    SimulationResult,
    ProfessionProfile,
    SimulationWorld,
    SimulationTask
)
from .models_experience import AdvisorProfile, ScenarioPresentation


class _ReadOnlyAdmin(ModelAdmin):
    """P05 T2: content is loaded by a command and reviewed, not edited here."""

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(ScenarioPresentation)
class ScenarioPresentationAdmin(_ReadOnlyAdmin):
    list_display = ('scenario', 'locale', 'status', 'is_tutorial', 'updated_at')
    list_filter = ('status', 'locale', 'is_tutorial')
    actions = ['publish_selected']

    # The form is read-only, so publishing is an action. Superusers only.
    @admin.action(description='Publish selected presentations')
    def publish_selected(self, request, queryset):
        if not request.user.is_superuser:
            self.message_user(request, 'Only a super admin can publish.', level=messages.ERROR)
            return
        n = queryset.update(status=ScenarioPresentation.STATUS_PUBLISHED)
        self.message_user(request, f'{n} published.')


@admin.register(AdvisorProfile)
class AdvisorProfileAdmin(_ReadOnlyAdmin):
    list_display = ('scenario', 'key', 'name_en', 'name_ar')


@admin.register(SimulationAIConfig)
class SimulationAIConfigAdmin(ModelAdmin):
    list_display = ['domain', 'feedback_style', 'created_at']
    search_fields = ['domain']
    readonly_fields = ['created_at', 'updated_at']


class SimulationPhaseInline(admin.TabularInline):
    model = SimulationPhase
    extra = 1
    fields = ['phase_id', 'title', 'input_mode', 'order', 'is_terminal']
    ordering = ['order']


@admin.register(SimulationTemplate)
class SimulationTemplateAdmin(ModelAdmin):
    list_display = [
        'title', 'domain', 'difficulty', 'experience_type',
        'interface_type', 'is_active', 'is_featured', 'completion_count'
    ]
    list_filter = [
        'is_active', 'is_featured', 'difficulty',
        'experience_type', 'interface_type', 'domain'
    ]
    search_fields = ['title', 'title_ar', 'description']
    prepopulated_fields = {'slug': ('title',)}
    readonly_fields = ['created_at', 'updated_at', 'completion_count', 'average_score']
    inlines = [SimulationPhaseInline]

    fieldsets = (
        ('Basic Information', {
            'fields': (
                'title', 'title_ar', 'slug', 'description', 'description_ar',
                'thumbnail', 'domain', 'category', 'difficulty'
            )
        }),
        ('Simulation Mode (Phase 1)', {
            'fields': (
                'simulation_mode', 'profession_profile', 'duration_weeks'
            ),
            'description': 'For dynamic mode, select profession_profile. Guided mode uses predefined phases below.'
        }),
        ('Experience Design', {
            'fields': (
                'experience_type', 'interface_type', 'scenario_context',
                'learner_role', 'resources_config', 'personas'
            )
        }),
        ('Gameplay', {
            'fields': (
                'endings', 'random_events', 'time_mode',
                'max_score', 'passing_score', 'xp_reward', 'estimated_minutes'
            )
        }),
        ('AI Configuration', {
            'fields': ('ai_config', 'ai_config_overrides')
        }),
        ('Course Integration', {
            'fields': ('course', 'is_capstone')
        }),
        ('Status & Stats', {
            'fields': (
                'is_active', 'is_featured',
                'completion_count', 'average_score',
                'created_at', 'updated_at'
            )
        }),
    )


@admin.register(SimulationPhase)
class SimulationPhaseAdmin(ModelAdmin):
    list_display = [
        'template', 'phase_id', 'title', 'input_mode', 'order', 'is_terminal'
    ]
    list_filter = ['input_mode', 'is_terminal', 'template']
    search_fields = ['title', 'title_ar', 'phase_id']
    readonly_fields = ['template']

    fieldsets = (
        ('Basic Info', {
            'fields': ('template', 'phase_id', 'title', 'title_ar', 'order')
        }),
        ('Narrative Content', {
            'fields': (
                'narrative_prompt', 'narrative_prompt_ar',
                'static_narrative', 'static_narrative_ar'
            )
        }),
        ('Input & Actions', {
            'fields': (
                'input_mode', 'available_actions',
                'evaluation_criteria', 'active_persona_id'
            )
        }),
        ('Flow Control', {
            'fields': ('transitions', 'is_terminal')
        }),
        ('Timing & Scoring', {
            'fields': (
                'time_limit_seconds', 'timeout_action', 'max_phase_score'
            )
        }),
    )


@admin.register(SimulationSession)
class SimulationSessionAdmin(ModelAdmin):
    list_display = [
        'user', 'template', 'mode', 'status', 'current_score',
        'decisions_made', 'started_at', 'completed_at'
    ]
    list_filter = ['status', 'template', 'started_at']
    search_fields = ['user__email', 'template__title']
    readonly_fields = [
        'user', 'template', 'started_at', 'last_activity_at', 'completed_at'
    ]

    fieldsets = (
        ('Session Info', {
            'fields': (
                'user', 'template', 'mode', 'status', 'attempt_number',
                'current_phase'
            )
        }),
        ('State', {
            'fields': (
                'environment_state', 'resources_state',
                'decision_history', 'npc_states', 'active_events'
            )
        }),
        ('Progress', {
            'fields': (
                'current_score', 'decisions_made', 'hints_used',
                'ending_achieved', 'final_grade'
            )
        }),
        ('Timestamps', {
            'fields': (
                'started_at', 'last_activity_at',
                'completed_at', 'total_time_seconds'
            )
        }),
    )


@admin.register(SimulationResult)
class SimulationResultAdmin(ModelAdmin):
    list_display = [
        'user', 'template', 'final_score', 'final_grade',
        'xp_awarded', 'completed_at'
    ]
    list_filter = ['final_grade', 'template', 'completed_at']
    search_fields = ['user__email', 'template__title']
    readonly_fields = [
        'session', 'user', 'template', 'completed_at'
    ]

    fieldsets = (
        ('Session Info', {
            'fields': ('session', 'user', 'template', 'completed_at')
        }),
        ('Scores', {
            'fields': (
                'final_score', 'final_grade', 'score_breakdown'
            )
        }),
        ('AI Analysis', {
            'fields': (
                'strengths', 'weaknesses',
                'recommendations', 'decision_patterns'
            )
        }),
        ('Metrics', {
            'fields': (
                'time_spent_seconds', 'phases_completed',
                'hints_used', 'optimal_decisions', 'total_decisions'
            )
        }),
        ('Gamification', {
            'fields': ('xp_awarded', 'badges_earned')
        }),
    )


@admin.register(ProfessionProfile)
class ProfessionProfileAdmin(ModelAdmin):
    list_display = ['domain', 'created_at', 'updated_at']
    search_fields = ['domain__name']
    readonly_fields = ['created_at', 'updated_at']

    fieldsets = (
        ('Basic', {
            'fields': ('domain',)
        }),
        ('Profession Definition', {
            'fields': (
                'responsibilities', 'kpis', 'tools',
                'market_dynamics', 'seniority_levels', 'company_templates'
            )
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at')
        }),
    )


@admin.register(SimulationWorld)
class SimulationWorldAdmin(ModelAdmin):
    list_display = ['session', 'simulation_week', 'simulation_day', 'updated_at']
    list_filter = ['simulation_week']
    search_fields = ['session__user__email', 'session__template__title']
    readonly_fields = ['session', 'updated_at']

    fieldsets = (
        ('Session', {
            'fields': ('session',)
        }),
        ('World State', {
            'fields': (
                'company_context', 'market_state', 'stakeholders',
                'active_projects', 'kpi_values'
            )
        }),
        ('Timeline', {
            'fields': ('simulation_week', 'simulation_day')
        }),
        ('Events & History', {
            'fields': ('upcoming_events', 'world_log', 'updated_at')
        }),
    )


@admin.register(SimulationTask)
class SimulationTaskAdmin(ModelAdmin):
    list_display = [
        'title', 'session', 'responsibility_area', 'input_type',
        'status', 'score', 'max_score', 'created_at'
    ]
    list_filter = ['status', 'input_type', 'responsibility_area']
    search_fields = ['title', 'session__user__email']
    readonly_fields = ['session', 'created_at', 'completed_at']

    fieldsets = (
        ('Session & Area', {
            'fields': ('session', 'responsibility_area', 'order')
        }),
        ('Task Content', {
            'fields': (
                'title', 'title_ar', 'description', 'description_ar', 'context'
            )
        }),
        ('Input Configuration', {
            'fields': ('input_type', 'options', 'constraints')
        }),
        ('Response & Evaluation', {
            'fields': (
                'learner_response', 'ai_evaluation',
                'score', 'max_score', 'status'
            )
        }),
        ('Timestamps', {
            'fields': ('created_at', 'completed_at')
        }),
    )
