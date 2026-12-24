import logging

from rest_framework import viewsets, status, serializers
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.db.models import Q, F, Count
from datetime import timedelta

from .models import (
    SimulationTemplate,
    SimulationSession,
    SimulationPhase,
    SimulationResult,
    DomainSpecialization,
    SimulationSequence,
    CareerJourney,
    JourneySimulation,
    UserCareerJourney
)
from api.courses.models import Domain
from .serializers import (
    SimulationTemplateListSerializer,
    SimulationTemplateDetailSerializer,
    SimulationSessionSerializer,
    SimulationStartRequestSerializer,
    SimulationDecisionRequestSerializer,
    SimulationHintRequestSerializer,
    SimulationNPCRequestSerializer,
    SimulationResultSerializer,
    LeaderboardEntrySerializer,
    DomainSpecializationListSerializer,
    DomainSpecializationSerializer,
    SimulationSequenceSerializer,
    CareerJourneyListSerializer,
    CareerJourneyDetailSerializer,
    UserCareerJourneySerializer,
    UserCareerJourneyCreateSerializer
)
from . import sim_bounds
from .action_public import public_actions
from services.simulation_ai_service import get_simulation_ai_service
from services.simulation_quality_service import (
    calculate_quality_score_from_dict,
    MIN_QUALITY_SCORE,
)
from services.arabic_quality_gate import (
    validate_arabic_quality_simulation,
    quality_result_to_dict,
)
from services.gamification_service import get_gamification_service
from django.utils.decorators import method_decorator

logger = logging.getLogger(__name__)


class SimulationTemplateViewSet(viewsets.ReadOnlyModelViewSet):
    """Browse and discover simulations."""

    permission_classes = [AllowAny]
    pagination_class = None
    queryset = SimulationTemplate.objects.filter(is_active=True)
    lookup_field = 'slug'

    def get_serializer_class(self):
        if self.action == 'retrieve':
            return SimulationTemplateDetailSerializer
        return SimulationTemplateListSerializer

    def get_queryset(self):
        from django.db.models import Count
        queryset = super().get_queryset().annotate(phase_count=Count('phases'))

        # Filters
        domain = self.request.query_params.get('domain')
        specialization = self.request.query_params.get('specialization')
        difficulty = self.request.query_params.get('difficulty')
        experience_type = self.request.query_params.get('type')
        featured = self.request.query_params.get('featured')
        mode = self.request.query_params.get('mode')

        if domain:
            queryset = queryset.filter(domain__slug=domain)
        if specialization:
            queryset = queryset.filter(specialization__slug=specialization)
        if difficulty:
            queryset = queryset.filter(difficulty=difficulty)
        if experience_type:
            queryset = queryset.filter(experience_type=experience_type)
        if featured == 'true':
            queryset = queryset.filter(is_featured=True)
        if mode:
            queryset = queryset.filter(simulation_mode=mode)

        return queryset

    def list(self, request, *args, **kwargs):
        """Override list to handle empty state with fallback content."""
        queryset = self.filter_queryset(self.get_queryset())

        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            data = serializer.data
        else:
            serializer = self.get_serializer(queryset, many=True)
            data = serializer.data

        # Handle empty state - return fallback content
        if not data:
            domain = request.query_params.get('domain')
            difficulty = request.query_params.get('difficulty')
            experience_type = request.query_params.get('type')

            return Response({
                'results': [],
                'count': 0,
                'empty_state': {
                    'has_results': False,
                    'filters_applied': bool(domain or difficulty or experience_type),
                    'message': self._get_empty_state_message(domain, difficulty, experience_type),
                    'suggestions': self._get_empty_state_suggestions(domain, difficulty, experience_type)
                }
            })

        return Response(data)

    def _get_empty_state_message(self, domain: str, difficulty: str, experience_type: str) -> str:
        """Get appropriate empty state message based on filters."""
        if domain and difficulty and experience_type:
            return f"No {experience_type} simulations found for {domain} at {difficulty} level."
        elif domain and difficulty:
            return f"No simulations found for {domain} at {difficulty} level."
        elif domain:
            return f"No simulations found for {domain} domain."
        elif difficulty:
            return f"No simulations found at {difficulty} level."
        else:
            return "No simulations found. Check back soon for new content!"

    def _get_empty_state_suggestions(self, domain: str, difficulty: str, experience_type: str) -> list:
        """Get suggestions for users when no results found."""
        suggestions = []

        if domain:
            suggestions.append({
                'type': 'other_difficulty',
                'text': f'Try {difficulty} simulations in other domains',
                'url': f'/simulations?difficulty={difficulty}'
            })

        if difficulty:
            suggestions.append({
                'type': 'other_difficulty',
                'text': f'Try {difficulty} level simulations',
                'url': f'/simulations?difficulty={difficulty}'
            })

        if experience_type:
            suggestions.append({
                'type': 'other_type',
                'text': f'Try different simulation types',
                'url': '/simulations'
            })

        if not suggestions:
            suggestions = [
                {
                    'type': 'browse_all',
                    'text': 'Browse all simulations',
                    'url': '/simulations'
                },
                {
                    'type': 'featured',
                    'text': 'Check out featured simulations',
                    'url': '/simulations?featured=true'
                }
            ]

        return suggestions

    @action(detail=False, methods=['get'])
    def featured(self, request):
        """Get featured simulations for homepage."""
        featured = self.get_queryset().filter(is_featured=True)[:6]
        serializer = self.get_serializer(featured, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['get'])
    def leaderboard(self, request, slug=None):
        """Get leaderboard for a specific simulation."""
        template = self.get_object()

        from api.gamification.leaderboard_privacy import (
            display_name, is_staff_viewer, request_language,
        )
        lang = request_language(request)
        staff = is_staff_viewer(request)
        me = request.user.id if request.user.is_authenticated else None

        results = SimulationResult.objects.filter(
            template=template
        ).exclude(
            user__profile__leaderboard_opt_out=True
        ).select_related('user').order_by('-final_score', 'time_spent_seconds')[:50]

        leaderboard_data = []
        for rank, result in enumerate(results, 1):
            leaderboard_data.append({
                'user_id': result.user.id if staff else None,
                'is_self': result.user.id == me,
                'username': display_name(result.user, rank, lang),
                'avatar': getattr(result.user, 'avatar_url', None) if staff else None,
                'score': result.final_score,
                'grade': result.final_grade,
                'time_spent': result.time_spent_seconds,
                'completed_at': result.completed_at,
                'rank': rank
            })

        serializer = LeaderboardEntrySerializer(leaderboard_data, many=True)
        return Response(serializer.data)


class SimulationSessionViewSet(viewsets.ModelViewSet):
    """Manage simulation gameplay sessions."""

    permission_classes = [IsAuthenticated]
    serializer_class = SimulationSessionSerializer

    def get_queryset(self):
        return SimulationSession.objects.filter(user=self.request.user)

    @action(detail=False, methods=['post'])
    def start(self, request):
        """Start a new simulation session."""
        serializer = SimulationStartRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        template_slug = serializer.validated_data['template_slug']
        template = get_object_or_404(SimulationTemplate, slug=template_slug, is_active=True)

        # If template has no phases, redirect to dynamic mode or return error
        first_phase = template.phases.first()
        if not first_phase and template.simulation_mode == 'dynamic':
            return Response(
                {'redirect': 'dynamic', 'template_slug': template_slug},
                status=status.HTTP_200_OK
            )

        if not first_phase:
            return Response(
                {
                    'error': 'This simulation is not available.',
                    'code': 'no_phases',
                    'template_slug': template_slug
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        # Check for existing in-progress session
        existing = SimulationSession.objects.filter(
            user=request.user,
            template=template,
            status='in_progress'
        ).first()

        if existing:
            # Resume existing session
            session = existing
        else:
            from .experience import sim_access
            sim_access.enforce_run_start(request.user)  # P13B-S2-T03; flag off does nothing
            # Count attempts
            attempt_number = SimulationSession.objects.filter(
                user=request.user,
                template=template
            ).count() + 1

            # Initialize resources
            resources_state = {
                res['id']: res['initial_value']
                for res in template.resources_config
            } if template.resources_config else {}

            session = SimulationSession.objects.create(
                user=request.user,
                template=template,
                current_phase=first_phase,
                resources_state=resources_state,
                environment_state={},
                decision_history=[],
                npc_states={},
                attempt_number=attempt_number
            )

        # Get AI to generate first phase narrative
        ai_service = get_simulation_ai_service()
        language = request.user.preferred_language if hasattr(request.user, 'preferred_language') else 'en'

        try:
            narrative = ai_service.generate_phase_narrative(
                phase=session.current_phase,
                session_state={
                    'resources_state': session.resources_state,
                    'environment_state': session.environment_state,
                    'decision_history': session.decision_history
                },
                language=language
            )
        except Exception as e:
            # Fallback to static narrative if AI fails
            if session.current_phase:
                narrative = session.current_phase.static_narrative or session.current_phase.narrative_prompt
            else:
                narrative = template.description

        response_data = SimulationSessionSerializer(session).data
        response_data['current_narrative'] = narrative

        if session.current_phase:
            response_data['current_phase_data'] = {
                'phase_id': session.current_phase.phase_id,
                'title': session.current_phase.title_ar if language == 'ar' else session.current_phase.title,
                'input_mode': session.current_phase.input_mode,
                'available_actions': public_actions(session.current_phase.available_actions),
                'time_limit_seconds': session.current_phase.time_limit_seconds
            }
        else:
            response_data['current_phase_data'] = None
            response_data['simulation_mode'] = 'dynamic'

        return Response(response_data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'])
    def decide(self, request, pk=None):
        """Submit a decision for the current phase."""
        session = self.get_object()

        if session.status != 'in_progress':
            return Response(
                {'error': 'Session is not active'},
                status=status.HTTP_400_BAD_REQUEST
            )

        serializer = SimulationDecisionRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        decision_data = serializer.validated_data['decision_data']
        time_spent = serializer.validated_data.get('time_spent_seconds', 0)

        # Get AI evaluation
        ai_service = get_simulation_ai_service()
        language = request.user.preferred_language if hasattr(request.user, 'preferred_language') else 'en'

        try:
            evaluation = ai_service.evaluate_decision(
                phase=session.current_phase,
                decision=decision_data,
                session_state={
                    'resources_state': session.resources_state,
                    'environment_state': session.environment_state,
                    'decision_history': session.decision_history
                },
                language=language
            )
        except Exception as e:
            # Fallback evaluation
            evaluation = {
                'score': session.current_phase.max_phase_score // 2,
                'consequence_narrative': 'Your decision has been recorded.',
                'impact_summary': 'Moving forward...',
                'resource_changes': {},
                'environment_changes': {},
                'feedback_points': []
            }

        # Bound every AI-parsed number before it is saved (P04 task 1)
        evaluation = sim_bounds.as_dict(evaluation)
        evaluation['score'] = sim_bounds.clamp_score(
            evaluation.get('score', 0), session.current_phase.max_phase_score)
        evaluation['consequence_narrative'] = str(evaluation.get('consequence_narrative') or '')
        # the response echoes evaluation: keep NaN and oversize values out of it
        evaluation = {**sim_bounds.cap_json(evaluation), 'score': evaluation['score']}

        # Update session state
        session.current_score += evaluation['score']
        session.decisions_made += 1
        session.total_time_seconds += time_spent

        # Apply resource changes
        sim_bounds.apply_resource_changes(
            session.resources_state, evaluation.get('resource_changes'),
            session.template.resources_config)

        # Apply environment changes
        session.environment_state = sim_bounds.cap_json({
            **sim_bounds.as_dict(session.environment_state),
            **sim_bounds.cap_json(sim_bounds.as_dict(evaluation.get('environment_changes'))),
        })

        # Record decision
        session.decision_history.append({
            'phase_id': session.current_phase.phase_id,
            'decision': decision_data,
            'score': evaluation['score'],
            'consequence': evaluation['consequence_narrative'],
            'timestamp': timezone.now().isoformat()
        })

        # Determine next phase
        current_phase = session.current_phase
        transitions = current_phase.transitions

        # Simple transition logic (can be enhanced)
        if 'action_id' in decision_data:
            next_phase_id = transitions.get(decision_data['action_id'], transitions.get('default'))
        else:
            next_phase_id = transitions.get('default')

        if next_phase_id and not current_phase.is_terminal:
            next_phase = session.template.phases.filter(phase_id=next_phase_id).first()
            session.current_phase = next_phase
        else:
            # Simulation complete
            session.status = 'completed'
            session.completed_at = timezone.now()

            # Determine ending based on session performance
            best_ending = self._select_ending(session)
            if best_ending:
                session.ending_achieved = best_ending['id']
                session.final_grade = best_ending['grade']

        session.save()

        # If completed, generate result
        if session.status == 'completed':
            try:
                from api.core.engines.event_bus import EventBus
                EventBus.emit('simulation.completed', event_type='simulation.completed', user=request.user, simulation=session.template, session=session)
            except Exception:
                logging.getLogger(__name__).debug("ignored error", exc_info=True)  # EDU-SEC-11: was a silent pass
            result = self._generate_result(session, language)
            response_data = SimulationResultSerializer(result).data
        else:
            # Generate next phase narrative
            try:
                next_narrative = ai_service.generate_phase_narrative(
                    phase=session.current_phase,
                    session_state={
                        'resources_state': session.resources_state,
                        'environment_state': session.environment_state,
                        'decision_history': session.decision_history
                    },
                    language=language
                )
            except:
                next_narrative = session.current_phase.static_narrative or session.current_phase.narrative_prompt

            response_data = {
                'session': SimulationSessionSerializer(session).data,
                'evaluation': evaluation,
                'next_phase': {
                    'phase_id': session.current_phase.phase_id,
                    'title': session.current_phase.title_ar if language == 'ar' else session.current_phase.title,
                    'narrative': next_narrative,
                    'input_mode': session.current_phase.input_mode,
                    'available_actions': public_actions(session.current_phase.available_actions),
                    'time_limit_seconds': session.current_phase.time_limit_seconds
                }
            }

        return Response(response_data)

    @action(detail=True, methods=['post'])
    def hint(self, request, pk=None):
        """Request a hint for the current phase."""
        session = self.get_object()

        if session.status != 'in_progress':
            return Response({'error': 'Session not active'}, status=status.HTTP_400_BAD_REQUEST)

        serializer = SimulationHintRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        hint_level = serializer.validated_data['hint_level']
        language = request.user.preferred_language if hasattr(request.user, 'preferred_language') else 'en'

        ai_service = get_simulation_ai_service()

        try:
            hint_text = ai_service.generate_hint(
                phase=session.current_phase,
                session_state={
                    'resources_state': session.resources_state,
                    'environment_state': session.environment_state,
                    'decision_history': session.decision_history
                },
                hint_level=hint_level,
                language=language
            )
        except:
            hint_text = "Consider all available information carefully before deciding."

        # Track hint usage
        session.hints_used += 1
        session.save()

        return Response({'hint': hint_text, 'hints_used': session.hints_used})

    @action(detail=True, methods=['post'])
    def abandon(self, request, pk=None):
        """Abandon the current simulation."""
        session = self.get_object()
        session.status = 'abandoned'
        session.save()

        return Response({'message': 'Session abandoned'})

    @action(detail=True, methods=['get'])
    def result(self, request, pk=None):
        """Get result for a completed session."""
        session = self.get_object()

        if session.status != 'completed':
            return Response({'error': 'Session not completed'}, status=status.HTTP_400_BAD_REQUEST)

        result = SimulationResult.objects.filter(session=session).first()
        if not result:
            language = request.user.preferred_language if hasattr(request.user, 'preferred_language') else 'en'
            result = self._generate_result(session, language)

        return Response(SimulationResultSerializer(result).data)

    def _select_ending(self, session):
        """Select the appropriate ending based on session performance."""
        endings = session.template.endings
        if not endings:
            return None

        max_score = session.template.max_score or 100
        score_pct = (session.current_score / max_score) * 100

        # Separate default endings from conditional ones
        default_ending = None
        conditional_endings = []
        for ending in endings:
            conditions = ending.get('conditions', {})
            if conditions.get('default'):
                default_ending = ending
            else:
                conditional_endings.append(ending)

        # Sort by min_score descending so we match the highest threshold first
        sorted_endings = sorted(
            conditional_endings,
            key=lambda e: e.get('conditions', {}).get('min_score', 0),
            reverse=True,
        )

        for ending in sorted_endings:
            conditions = ending.get('conditions', {})
            if self._ending_conditions_met(conditions, session, score_pct):
                return ending

        # Fallback: explicit default ending, or lowest-threshold conditional
        if default_ending:
            return default_ending
        return sorted_endings[-1] if sorted_endings else endings[-1]

    def _ending_conditions_met(self, conditions, session, score_pct):
        """Check if all conditions for an ending are satisfied."""
        if not conditions:
            return True

        # Score threshold (percentage of max_score)
        min_score = conditions.get('min_score')
        if min_score is not None and score_pct < min_score:
            return False

        # Resource thresholds: {"min_resources": {"budget": 20, "reputation": 50}}
        min_resources = conditions.get('min_resources')
        if min_resources:
            for resource_id, threshold in min_resources.items():
                current = session.resources_state.get(resource_id, 0)
                if current < threshold:
                    return False

        # Required choices: {"required_choices": ["action_id_1", "action_id_2"]}
        required_choices = conditions.get('required_choices')
        if required_choices:
            made = {
                d.get('decision', {}).get('action_id')
                for d in session.decision_history
                if isinstance(d.get('decision'), dict)
            }
            if not all(c in made for c in required_choices):
                return False

        # Max hints: {"max_hints": 2}
        max_hints = conditions.get('max_hints')
        if max_hints is not None and session.hints_used > max_hints:
            return False

        # Decision pattern: ordered sequence of action_ids taken
        decision_pattern = conditions.get('decision_pattern')
        if decision_pattern:
            made_sequence = [
                d.get('decision', {}).get('action_id')
                for d in session.decision_history
                if isinstance(d.get('decision'), dict)
            ]
            if not all(action in made_sequence for action in decision_pattern):
                return False

        # Default ending (always matches — used as catch-all)
        if conditions.get('default'):
            return True

        return True

    def _generate_result(self, session, language='en'):
        """Generate comprehensive result with AI debrief."""
        ai_service = get_simulation_ai_service()
        gamification_service = get_gamification_service()

        # Calculate final score
        final_score = session.current_score
        max_possible = sum(phase.max_phase_score for phase in session.template.phases.all())
        percentage = (final_score / max_possible * 100) if max_possible > 0 else 0

        # Determine grade
        if percentage >= 90:
            grade = 'A'
        elif percentage >= 80:
            grade = 'B'
        elif percentage >= 70:
            grade = 'C'
        elif percentage >= 60:
            grade = 'D'
        else:
            grade = 'F'

        # Get AI debrief
        try:
            debrief = ai_service.generate_debrief(session, language)
        except:
            debrief = {
                'strengths': ['Completed the simulation'],
                'weaknesses': ['Could improve decision speed'],
                'recommendations': ['Practice similar scenarios'],
                'decision_patterns': {}
            }

        # Calculate XP with multiplier
        endings = session.template.endings or []
        ending = next((e for e in endings if e.get('id') == session.ending_achieved), None)
        xp_multiplier = ending.get('xp_multiplier', 1.0) if ending else 1.0
        xp_awarded = int(session.template.xp_reward * xp_multiplier)

        # Award XP
        try:
            gamification_service.award_xp(
                user=session.user,
                source='simulation_complete',
                amount=xp_awarded,
                source_id=session.id,
                source_type='simulation',
                description=f'Completed: {session.template.title}'
            )
        except Exception:
            logger.warning(
                "XP award failed for simulation session %s (user %s)",
                session.id, session.user_id,
                exc_info=True,
            )

        # Create result
        result = SimulationResult.objects.create(
            session=session,
            user=session.user,
            template=session.template,
            final_score=final_score,
            final_grade=grade,
            score_breakdown=[],
            strengths=debrief.get('strengths', []),
            weaknesses=debrief.get('weaknesses', []),
            recommendations=debrief.get('recommendations', []),
            decision_patterns=debrief.get('decision_patterns', {}),
            time_spent_seconds=session.total_time_seconds,
            phases_completed=session.decisions_made,
            hints_used=session.hints_used,
            optimal_decisions=session.tasks.filter(
                status='completed', score__gte=F('max_score') * 0.8
            ).count(),
            total_decisions=session.decisions_made,
            xp_awarded=xp_awarded,
            badges_earned=[]
        )

        # Update template stats atomically
        SimulationTemplate.objects.filter(pk=session.template_id).update(
            completion_count=F('completion_count') + 1
        )

        return result


# ============================================================================
# DOMAIN SPECIALIZATION VIEWSET
# ============================================================================

class DomainSpecializationViewSet(viewsets.ReadOnlyModelViewSet):
    """Browse and discover domain specializations."""
    
    permission_classes = [AllowAny]
    queryset = DomainSpecialization.objects.filter(is_active=True)
    lookup_field = 'slug'
    
    def get_serializer_class(self):
        if self.action == 'list':
            return DomainSpecializationListSerializer
        return DomainSpecializationSerializer
    
    def get_queryset(self):
        queryset = super().get_queryset()
        
        # Filter by domain
        domain = self.request.query_params.get('domain')
        if domain:
            queryset = queryset.filter(domain__slug=domain)
        
        return queryset


# ============================================================================
# CAREER JOURNEY VIEWSET
# ============================================================================

class CareerJourneyViewSet(viewsets.ReadOnlyModelViewSet):
    """Browse and discover career journeys."""
    
    permission_classes = [AllowAny]
    queryset = CareerJourney.objects.filter(is_active=True)
    lookup_field = 'slug'
    
    def get_serializer_class(self):
        if self.action == 'list':
            return CareerJourneyListSerializer
        return CareerJourneyDetailSerializer
    
    def get_queryset(self):
        queryset = super().get_queryset()
        
        # Filters
        domain = self.request.query_params.get('domain')
        journey_type = self.request.query_params.get('type')
        featured = self.request.query_params.get('featured')
        
        if domain:
            queryset = queryset.filter(domain__slug=domain)
        if journey_type:
            queryset = queryset.filter(journey_type=journey_type)
        if featured == 'true':
            queryset = queryset.filter(is_featured=True)
        
        return queryset


# ============================================================================
# SIMULATION SEQUENCE VIEWSET
# ============================================================================

class SimulationSequenceViewSet(viewsets.ReadOnlyModelViewSet):
    """Browse and discover simulation sequences."""
    
    permission_classes = [AllowAny]
    queryset = SimulationSequence.objects.filter(is_active=True)
    lookup_field = 'slug'
    
    def get_serializer_class(self):
        return SimulationSequenceSerializer
    
    def get_queryset(self):
        queryset = super().get_queryset()
        
        # Filter by specialization
        specialization = self.request.query_params.get('specialization')
        if specialization:
            queryset = queryset.filter(specialization__slug=specialization)
        
        return queryset


# ============================================================================
# USER CAREER JOURNEY VIEWSET
# ============================================================================

class UserCareerJourneyViewSet(viewsets.ModelViewSet):
    """Manage user career journey progress."""
    
    permission_classes = [IsAuthenticated]
    serializer_class = UserCareerJourneySerializer
    lookup_field = 'journey__slug'
    lookup_url_kwarg = 'journey_slug'
    
    def get_queryset(self):
        return UserCareerJourney.objects.filter(user=self.request.user)
    
    def create(self, request, *args, **kwargs):
        """Start a new career journey."""
        serializer = UserCareerJourneyCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        journey_slug = serializer.validated_data['journey_slug']
        journey = get_object_or_404(CareerJourney, slug=journey_slug, is_active=True)
        
        # Check for existing journey
        existing = UserCareerJourney.objects.filter(
            user=request.user,
            journey=journey
        ).first()
        
        if existing:
            return Response(
                {'error': 'You are already on this career journey'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Create new journey
        user_journey = UserCareerJourney.objects.create(
            user=request.user,
            journey=journey,
            status='in_progress'
        )
        
        # Set first simulation as current
        first_journey_sim = journey.journey_simulations.first()
        if first_journey_sim:
            user_journey.current_simulation = first_journey_sim.simulation
            user_journey.save()
        
        return Response(
            UserCareerJourneySerializer(user_journey).data,
            status=status.HTTP_201_CREATED
        )
    
    @action(detail=True, methods=['post'])
    def complete_simulation(self, request, journey_slug=None):
        """Mark a simulation as completed in the journey."""
        user_journey = self.get_object()

        class _CompleteSimSerializer(serializers.Serializer):
            simulation_slug = serializers.CharField()
            score = serializers.IntegerField(required=False, default=0)

        serializer = _CompleteSimSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        simulation_slug = serializer.validated_data['simulation_slug']
        score = serializer.validated_data['score']
        
        simulation = get_object_or_404(SimulationTemplate, slug=simulation_slug, is_active=True)
        
        # Update progress
        user_journey.update_progress(simulation.id, score, completed=True)
        
        # Set next simulation if available
        current_week = user_journey.current_week
        next_journey_sim = user_journey.journey.journey_simulations.filter(
            week_number=current_week + 1
        ).first()
        
        if next_journey_sim:
            user_journey.current_simulation = next_journey_sim.simulation
            user_journey.save()
        
        return Response(
            UserCareerJourneySerializer(user_journey).data
        )
    
    @action(detail=True, methods=['post'])
    def abandon(self, request, journey_slug=None):
        """Abandon the current career journey."""
        user_journey = self.get_object()
        user_journey.status = 'paused'
        user_journey.save()
        
        return Response({'message': 'Career journey paused'})
    
    @action(detail=False, methods=['get'], url_path='my-journeys')
    def my_journeys(self, request):
        """Get all active career journeys for the current user."""
        journeys = UserCareerJourney.objects.filter(
            user=request.user,
            status__in=['in_progress', 'not_started']
        ).select_related('journey__domain')
        
        serializer = self.get_serializer(journeys, many=True)
        return Response(serializer.data)


# ============================================================================
# ADMIN SIMULATION GENERATOR VIEWSET
# ============================================================================

class AdminSimulationGeneratorViewSet(viewsets.ViewSet):
    """
    Admin endpoint for AI-assisted simulation generation.

    Two-step flow:
      1. POST /generate/  → AI generates content, quality gate scores it,
         returns a preview with scores (nothing saved to DB yet).
      2. POST /generate/confirm/  → admin reviews preview, confirms,
         and the template + phases are persisted.
    """

    permission_classes = [IsAuthenticated]

    # ------------------------------------------------------------------
    # Step 1 — Generate + score (preview only, no DB write)
    # ------------------------------------------------------------------

    def create(self, request):
        """Generate a simulation preview with quality scores."""
        if not request.user.is_staff:
            return Response(
                {'error': 'Admin access required'},
                status=status.HTTP_403_FORBIDDEN,
            )

        domain = request.data.get('domain')
        specialization = request.data.get('specialization')
        difficulty = request.data.get('difficulty', 'intermediate')
        simulation_type = request.data.get('simulation_type', 'scenario')
        learning_objectives = request.data.get('learning_objectives', [])
        scenario_context = request.data.get('scenario_context', '')

        if not domain or not specialization:
            return Response(
                {'error': 'Domain and specialization are required'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        ai_service = get_simulation_ai_service()

        try:
            simulation_data = ai_service.generate_simulation_template(
                domain=domain,
                specialization=specialization,
                difficulty=difficulty,
                simulation_type=simulation_type,
                learning_objectives=learning_objectives,
                scenario_context=scenario_context,
                language=(
                    request.user.preferred_language
                    if hasattr(request.user, 'preferred_language')
                    else 'en'
                ),
            )

            # --- Quality gate (before any DB write) ---
            quality_score = calculate_quality_score_from_dict(simulation_data)
            arabic_result = validate_arabic_quality_simulation(simulation_data)

            quality_passed = quality_score.passed and arabic_result.passed

            # Store preview in cache for confirmation step
            import uuid
            from django.core.cache import cache

            preview_id = str(uuid.uuid4())
            cache.set(
                f"sim_preview:{preview_id}",
                {
                    "simulation_data": simulation_data,
                    "user_id": request.user.id,
                    "domain": domain,
                    "specialization": specialization,
                    "difficulty": difficulty,
                    "simulation_type": simulation_type,
                    "learning_objectives": learning_objectives,
                    "scenario_context": scenario_context,
                },
                600,  # 10-minute TTL
            )

            phases_data = simulation_data.get('phases', [])

            return Response({
                'preview_id': preview_id,
                'title': simulation_data.get('title', ''),
                'title_ar': simulation_data.get('title_ar', ''),
                'description': simulation_data.get('description', ''),
                'slug': simulation_data.get('slug', ''),
                'phases_count': len(phases_data),
                'phases': [
                    {
                        'phase_id': p.get('phase_id'),
                        'title': p.get('title', ''),
                        'title_ar': p.get('title_ar', ''),
                        'input_mode': p.get('input_mode', 'text'),
                        'is_terminal': p.get('is_terminal', False),
                    }
                    for p in phases_data
                ],
                'endings_count': len(simulation_data.get('endings', [])),
                'quality': {
                    'passed': quality_passed,
                    'total_score': quality_score.total,
                    'min_score': MIN_QUALITY_SCORE,
                    'breakdown': {
                        'phase_variety': quality_score.phase_variety,
                        'choice_diversity': quality_score.choice_diversity,
                        'consequence_depth': quality_score.consequence_depth,
                        'ai_prompt_quality': quality_score.ai_prompt_quality,
                        'objective_alignment': quality_score.objective_alignment,
                    },
                    'recommendations': quality_score.recommendations,
                },
                'arabic_quality': quality_result_to_dict(arabic_result),
            })

        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

    # ------------------------------------------------------------------
    # Step 2 — Confirm preview → persist to DB
    # ------------------------------------------------------------------

    @action(detail=False, methods=['post'], url_path='confirm')
    def confirm(self, request):
        """Confirm a previewed simulation and save to database."""
        if not request.user.is_staff:
            return Response(
                {'error': 'Admin access required'},
                status=status.HTTP_403_FORBIDDEN,
            )

        from django.core.cache import cache

        preview_id = request.data.get('preview_id')
        if not preview_id:
            return Response(
                {'error': 'preview_id is required'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        cached = cache.get(f"sim_preview:{preview_id}")
        if not cached:
            return Response(
                {'error': 'Preview expired or not found. Please generate again.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        if cached['user_id'] != request.user.id:
            return Response(
                {'error': 'Preview belongs to another user'},
                status=status.HTTP_403_FORBIDDEN,
            )

        simulation_data = cached['simulation_data']
        domain = cached['domain']
        specialization = cached['specialization']
        difficulty = cached['difficulty']
        simulation_type = cached['simulation_type']
        learning_objectives = cached['learning_objectives']
        scenario_context = cached['scenario_context']

        try:
            specialization_obj, _ = DomainSpecialization.objects.get_or_create(
                slug=specialization.lower().replace(' ', '-'),
                defaults={
                    'name': specialization,
                    'description': f'Specialization in {specialization}',
                    'is_active': True,
                },
            )

            domain_slug = domain.lower().replace(' ', '-')
            domain_obj, _ = Domain.objects.get_or_create(
                slug=domain_slug,
                defaults={
                    'name': domain.title(),
                    'description': f'Domain for {domain}',
                    'active': True,
                },
            )

            template = SimulationTemplate.objects.create(
                title=simulation_data.get('title', f'{specialization} Simulation'),
                slug=simulation_data.get('slug', specialization.lower().replace(' ', '-')),
                domain=domain_obj,
                specialization=specialization_obj,
                difficulty=difficulty,
                experience_type=simulation_type,
                description=simulation_data.get('description', ''),
                scenario_context={
                    'en': scenario_context,
                    'ar': (
                        f'سياق محاكاة: {scenario_context}'
                        if scenario_context
                        else ''
                    ),
                },
                is_active=True,
                is_featured=False,
                xp_reward=simulation_data.get('xp_reward', 100),
                estimated_minutes=simulation_data.get('completion_time_minutes', 30),
            )

            if learning_objectives:
                template.scenario_context['learning_objectives'] = learning_objectives
                template.save()

            phases_data = simulation_data.get('phases', [])
            for phase_data in phases_data:
                SimulationPhase.objects.create(
                    template=template,
                    phase_id=phase_data.get('phase_id', 1),
                    title=phase_data.get('title', ''),
                    title_ar=phase_data.get('title_ar', ''),
                    narrative_prompt=phase_data.get('narrative_prompt', ''),
                    static_narrative=phase_data.get('static_narrative', ''),
                    input_mode=phase_data.get('input_mode', 'text'),
                    available_actions=phase_data.get('available_actions', []),
                    transitions=phase_data.get('transitions', {}),
                    max_phase_score=phase_data.get('max_phase_score', 100),
                    time_limit_seconds=phase_data.get('time_limit_seconds', 300),
                    is_terminal=phase_data.get('is_terminal', False),
                )

            template.endings = simulation_data.get('endings', [])
            template.save()

            # Clear the preview from cache
            cache.delete(f"sim_preview:{preview_id}")

            return Response({
                'id': template.id,
                'title': template.title,
                'slug': template.slug,
                'phases_count': len(phases_data),
                'url': f'/django-admin/simulations/template/{template.id}/',
            }, status=status.HTTP_201_CREATED)

        except Exception as e:
            return Response(
                {'error': str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
