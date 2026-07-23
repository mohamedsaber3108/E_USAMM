from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.db.models import Q, F
from datetime import timedelta

from .models import (
    SimulationTemplate,
    SimulationSession,
    SimulationPhase,
    SimulationResult
)
from .serializers import (
    SimulationTemplateListSerializer,
    SimulationTemplateDetailSerializer,
    SimulationSessionSerializer,
    SimulationStartRequestSerializer,
    SimulationDecisionRequestSerializer,
    SimulationHintRequestSerializer,
    SimulationNPCRequestSerializer,
    SimulationResultSerializer,
    LeaderboardEntrySerializer
)
from services.simulation_ai_service import get_simulation_ai_service
from services.gamification_service import get_gamification_service


class SimulationTemplateViewSet(viewsets.ReadOnlyModelViewSet):
    """Browse and discover simulations."""

    permission_classes = [AllowAny]
    queryset = SimulationTemplate.objects.filter(is_active=True)
    lookup_field = 'slug'

    def get_serializer_class(self):
        if self.action == 'retrieve':
            return SimulationTemplateDetailSerializer
        return SimulationTemplateListSerializer

    def get_queryset(self):
        queryset = super().get_queryset()

        # Filters
        domain = self.request.query_params.get('domain')
        difficulty = self.request.query_params.get('difficulty')
        experience_type = self.request.query_params.get('type')
        featured = self.request.query_params.get('featured')

        if domain:
            queryset = queryset.filter(domain__slug=domain)
        if difficulty:
            queryset = queryset.filter(difficulty=difficulty)
        if experience_type:
            queryset = queryset.filter(experience_type=experience_type)
        if featured == 'true':
            queryset = queryset.filter(is_featured=True)

        return queryset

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

        results = SimulationResult.objects.filter(
            template=template
        ).select_related('user').order_by('-final_score', 'time_spent_seconds')[:50]

        leaderboard_data = []
        for rank, result in enumerate(results, 1):
            leaderboard_data.append({
                'user_id': result.user.id,
                'username': result.user.get_full_name() or result.user.email.split('@')[0],
                'avatar': getattr(result.user, 'avatar_url', None),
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
            # Count attempts
            attempt_number = SimulationSession.objects.filter(
                user=request.user,
                template=template
            ).count() + 1

            # Create new session
            first_phase = template.phases.first()

            # Initialize resources
            resources_state = {
                res['id']: res['initial_value']
                for res in template.resources_config
            }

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
            narrative = session.current_phase.static_narrative or session.current_phase.narrative_prompt

        response_data = SimulationSessionSerializer(session).data
        response_data['current_narrative'] = narrative
        response_data['current_phase_data'] = {
            'phase_id': session.current_phase.phase_id,
            'title': session.current_phase.title_ar if language == 'ar' else session.current_phase.title,
            'input_mode': session.current_phase.input_mode,
            'available_actions': session.current_phase.available_actions,
            'time_limit_seconds': session.current_phase.time_limit_seconds
        }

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

        # Update session state
        session.current_score += evaluation['score']
        session.decisions_made += 1
        session.total_time_seconds += time_spent

        # Apply resource changes
        for resource_id, change in evaluation.get('resource_changes', {}).items():
            if resource_id in session.resources_state:
                session.resources_state[resource_id] += change

        # Apply environment changes
        session.environment_state.update(evaluation.get('environment_changes', {}))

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

            # Determine ending
            # (Simplified - in production, evaluate against ending conditions)
            best_ending = session.template.endings[0] if session.template.endings else None
            if best_ending:
                session.ending_achieved = best_ending['id']
                session.final_grade = best_ending['grade']

        session.save()

        # If completed, generate result
        if session.status == 'completed':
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
                    'available_actions': session.current_phase.available_actions,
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
        ending = next((e for e in session.template.endings if e['id'] == session.ending_achieved), None)
        xp_multiplier = ending['xp_multiplier'] if ending else 1.0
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
        except:
            pass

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

        # Update template stats
        session.template.completion_count += 1
        session.template.save()

        return result
