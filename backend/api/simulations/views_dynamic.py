"""
Dynamic Simulation Views - Phase 2
Handles API endpoints for AI-generated dynamic professional simulations.
"""
import logging
import traceback

from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.shortcuts import get_object_or_404
from django.utils import timezone

logger = logging.getLogger(__name__)

from .models import (
    SimulationTemplate,
    SimulationSession,
    SimulationWorld,
    SimulationTask,
    SimulationResult,
    ProfessionProfile
)
from .serializers import (
    SimulationSessionSerializer,
    SimulationResultSerializer
)
from services.simulation_ai_service import get_simulation_ai_service
from services.gamification_service import get_gamification_service


class DynamicSimulationViewSet(viewsets.ViewSet):
    """
    Handles dynamic simulation gameplay.

    Endpoints:
    - POST /start/ - Start a new dynamic simulation
    - GET /{id}/current_tasks/ - Get active tasks for current turn
    - POST /{id}/submit_task/ - Submit response to a task
    - POST /{id}/advance_time/ - Advance to next period
    - POST /{id}/complete/ - End simulation and get debrief
    """

    permission_classes = [IsAuthenticated]

    @action(detail=False, methods=['post'])
    def start(self, request):
        """
        Start a new dynamic simulation session.

        Body: {
            "template_slug": str,
            "seniority_level": "junior|mid|senior" (optional, default: mid)
        }
        """
        logger.info(f"Dynamic simulation start request from user {request.user.id}")
        try:
            return self._start_simulation(request)
        except Exception as e:
            logger.error(f"Unhandled error in start: {traceback.format_exc()}")
            return Response(
                {'error': f'Server error: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def _start_simulation(self, request):
        template_slug = request.data.get('template_slug')
        seniority_level = request.data.get('seniority_level', 'mid')

        template = get_object_or_404(
            SimulationTemplate,
            slug=template_slug,
            is_active=True,
            simulation_mode='dynamic'
        )

        if not template.profession_profile:
            return Response(
                {'error': 'This template has no profession profile configured'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Check for existing in-progress session
        existing = SimulationSession.objects.filter(
            user=request.user,
            template=template,
            mode='dynamic',
            status='in_progress'
        ).first()

        if existing:
            # Resume existing session (only if it has a valid world)
            try:
                world = existing.world
                tasks = existing.tasks.filter(status='active').order_by('order')

                return Response({
                    'session_id': existing.id,
                    'resumed': True,
                    'world_state': {
                        'week': world.simulation_week,
                        'day': world.simulation_day,
                        'kpis': world.kpi_values,
                        'company': world.company_context.get('name', 'Unknown')
                    },
                    'active_tasks': [self._serialize_task(t) for t in tasks],
                    'score': existing.current_score
                })
            except SimulationWorld.DoesNotExist:
                # Orphaned session without world - delete it and create new one
                existing.delete()

        # Create new session
        attempt_number = SimulationSession.objects.filter(
            user=request.user,
            template=template
        ).count() + 1

        session = SimulationSession.objects.create(
            user=request.user,
            template=template,
            mode='dynamic',
            status='in_progress',
            attempt_number=attempt_number,
            current_score=0,
            decisions_made=0,
            hints_used=0,
            resources_state={},
            environment_state={},
            decision_history=[],
            npc_states={},
            active_events=[]
        )

        # Generate initial world
        ai_service = get_simulation_ai_service()
        language = getattr(request.user, 'preferred_language', 'en') or 'en'

        try:
            world_data = ai_service.generate_world(
                template=template,
                profession_profile=template.profession_profile,
                user_level=seniority_level,
                language=language
            )

            world = SimulationWorld.objects.create(
                session=session,
                company_context=world_data.get('company_context', {}),
                market_state=world_data.get('market_state', {}),
                stakeholders=world_data.get('stakeholders', []),
                active_projects=[],
                kpi_values=world_data.get('kpi_values', {}),
                simulation_day=1,
                simulation_week=1,
                upcoming_events=world_data.get('upcoming_events', []),
                world_log=[]
            )

            # Generate initial tasks
            tasks_data = ai_service.generate_tasks(
                world=world,
                profession_profile=template.profession_profile,
                session_state={
                    'completed_tasks': [],
                    'decision_history': [],
                    'seniority_level': seniority_level,
                    'duration_weeks': template.duration_weeks
                },
                language=language
            )

            # Validate tasks were generated
            if not tasks_data or len(tasks_data) == 0:
                raise ValueError(f'AI failed to generate tasks. Check AWS Bedrock connection and model availability.')

            # Create task objects
            tasks = []
            for idx, task_data in enumerate(tasks_data[:3]):  # Max 3 tasks per turn
                task = SimulationTask.objects.create(
                    session=session,
                    responsibility_area=task_data.get('responsibility_area', 'general'),
                    title=task_data.get('title', 'Task'),
                    title_ar=task_data.get('title_ar', ''),
                    description=task_data.get('description', ''),
                    description_ar=task_data.get('description_ar', ''),
                    context=task_data.get('context', {}),
                    input_type=task_data.get('input_type', 'decision'),
                    options=task_data.get('options', []),
                    constraints=task_data.get('constraints', {}),
                    status='active',
                    order=idx,
                    max_score=20
                )
                tasks.append(task)

            return Response({
                'session_id': session.id,
                'resumed': False,
                'world_state': {
                    'week': world.simulation_week,
                    'day': world.simulation_day,
                    'company': world.company_context,
                    'kpis': world.kpi_values,
                    'stakeholders': world.stakeholders,
                    'market': world.market_state
                },
                'active_tasks': [self._serialize_task(t) for t in tasks],
                'message': 'Simulation started successfully'
            }, status=status.HTTP_201_CREATED)

        except Exception as e:
            logger.error(f"AI generation failed: {traceback.format_exc()}")
            session.delete()
            return Response(
                {'error': f'Failed to generate world: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @action(detail=True, methods=['get'])
    def current_tasks(self, request, pk=None):
        """Get active tasks for the current simulation turn."""
        session = get_object_or_404(
            SimulationSession,
            pk=pk,
            user=request.user,
            mode='dynamic'
        )

        if session.status != 'in_progress':
            return Response(
                {'error': 'Session is not active'},
                status=status.HTTP_400_BAD_REQUEST
            )

        tasks = session.tasks.filter(status='active').order_by('order')
        world = session.world

        return Response({
            'session_id': session.id,
            'world_state': {
                'week': world.simulation_week,
                'day': world.simulation_day,
                'kpis': world.kpi_values,
                'company_name': world.company_context.get('name', 'Unknown'),
                'stakeholders': world.stakeholders or [],
                'active_projects': world.active_projects or [],
                'upcoming_events': world.upcoming_events or [],
                'world_log': world.world_log or [],
            },
            'tasks': [self._serialize_task(t) for t in tasks],
            'score': session.current_score,
            'tasks_completed': session.tasks.filter(status='completed').count(),
            'template_duration_weeks': session.template.duration_weeks if session.template else 12,
            'seniority_level': session.config.get('seniority_level', 'mid') if session.config else 'mid',
        })

    @action(detail=True, methods=['post'])
    def submit_task(self, request, pk=None):
        """
        Submit response to a specific task.

        Body: {
            "task_id": int,
            "response": {...}  # Structure varies by input_type
        }
        """
        session = get_object_or_404(
            SimulationSession,
            pk=pk,
            user=request.user,
            mode='dynamic'
        )

        if session.status != 'in_progress':
            return Response(
                {'error': 'Session is not active'},
                status=status.HTTP_400_BAD_REQUEST
            )

        task_id = request.data.get('task_id')
        response_data = request.data.get('response', {})

        task = get_object_or_404(
            SimulationTask,
            pk=task_id,
            session=session,
            status='active'
        )

        # Evaluate response
        ai_service = get_simulation_ai_service()
        language = getattr(request.user, 'preferred_language', 'en') or 'en'
        world = session.world

        try:
            evaluation = ai_service.evaluate_task_response(
                task=task,
                response=response_data,
                world=world,
                profession_profile=session.template.profession_profile,
                language=language
            )

            # Update task
            task.learner_response = response_data
            task.ai_evaluation = evaluation
            task.score = evaluation.get('score', 0)
            task.status = 'completed'
            task.completed_at = timezone.now()
            task.save()

            # Update session score
            session.current_score += task.score
            session.decisions_made += 1
            session.save()

            # Apply KPI changes to world
            kpi_changes = evaluation.get('kpi_changes', {})
            for kpi_id, change in kpi_changes.items():
                if kpi_id in world.kpi_values:
                    world.kpi_values[kpi_id] += change

            # Apply stakeholder reactions
            stakeholder_reactions = evaluation.get('stakeholder_reactions', {})
            for stakeholder_id, reaction in stakeholder_reactions.items():
                for stakeholder in world.stakeholders:
                    if stakeholder.get('id') == stakeholder_id:
                        stakeholder['trust_level'] = stakeholder.get('trust_level', 50) + reaction.get('trust_change', 0)
                        break

            world.save()

            # Check if all active tasks are complete
            remaining_tasks = session.tasks.filter(status='active').count()

            return Response({
                'task_id': task.id,
                'score': task.score,
                'max_score': task.max_score,
                'feedback': evaluation.get('feedback', ''),
                'consequence': evaluation.get('consequence', ''),
                'kpi_changes': kpi_changes,
                'stakeholder_reactions': stakeholder_reactions,
                'world_changes': evaluation.get('world_changes', {}),
                'remaining_tasks': remaining_tasks,
                'total_score': session.current_score,
                'can_advance': remaining_tasks == 0
            })

        except Exception as e:
            return Response(
                {'error': f'Failed to evaluate task: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @action(detail=True, methods=['post'])
    def advance_time(self, request, pk=None):
        """
        Advance to next time period, generate new tasks.
        Can only be called when all active tasks are completed.
        """
        session = get_object_or_404(
            SimulationSession,
            pk=pk,
            user=request.user,
            mode='dynamic'
        )

        if session.status != 'in_progress':
            return Response(
                {'error': 'Session is not active'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Check if all tasks are completed
        active_tasks = session.tasks.filter(status='active').count()
        if active_tasks > 0:
            return Response(
                {'error': f'{active_tasks} tasks still pending. Complete them first.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        world = session.world
        ai_service = get_simulation_ai_service()
        language = getattr(request.user, 'preferred_language', 'en') or 'en'

        try:
            # Advance world state
            completed_tasks = list(session.tasks.filter(status='completed').order_by('-completed_at')[:5])
            world_update = ai_service.advance_world(
                world=world,
                completed_tasks=completed_tasks,
                profession_profile=session.template.profession_profile,
                language=language
            )

            # Update world
            world.simulation_day = world_update.get('new_day', world.simulation_day + 1)
            world.simulation_week = world_update.get('new_week', world.simulation_week)
            world.kpi_values.update(world_update.get('kpi_updates', {}))
            world.upcoming_events = world_update.get('new_events', [])

            # Update market state
            market_updates = world_update.get('market_updates', {})
            if market_updates:
                world.market_state.update(market_updates)

            # Update stakeholders
            for stakeholder_update in world_update.get('stakeholder_updates', []):
                for stakeholder in world.stakeholders:
                    if stakeholder.get('id') == stakeholder_update.get('id'):
                        stakeholder['trust_level'] = stakeholder.get('trust_level', 50) + stakeholder_update.get('trust_delta', 0)
                        break

            # Append to world log
            if world_update.get('world_log_entry'):
                world.world_log.append(world_update['world_log_entry'])

            world.save()

            # Check if simulation should end
            max_weeks = session.template.duration_weeks
            if world.simulation_week > max_weeks:
                return Response({
                    'simulation_complete': True,
                    'message': 'Simulation duration reached. Call /complete/ to get final debrief.',
                    'final_week': world.simulation_week,
                    'final_score': session.current_score
                })

            # Generate new tasks
            tasks_data = ai_service.generate_tasks(
                world=world,
                profession_profile=session.template.profession_profile,
                session_state={
                    'completed_tasks': [
                        {'responsibility_area': t.responsibility_area, 'score': t.score}
                        for t in completed_tasks
                    ],
                    'decision_history': []
                },
                language=language
            )

            # Create new task objects
            next_order = session.tasks.count()
            new_tasks = []
            for idx, task_data in enumerate(tasks_data[:3]):
                task = SimulationTask.objects.create(
                    session=session,
                    responsibility_area=task_data.get('responsibility_area', 'general'),
                    title=task_data.get('title', 'Task'),
                    title_ar=task_data.get('title_ar', ''),
                    description=task_data.get('description', ''),
                    description_ar=task_data.get('description_ar', ''),
                    context=task_data.get('context', {}),
                    input_type=task_data.get('input_type', 'decision'),
                    options=task_data.get('options', []),
                    constraints=task_data.get('constraints', {}),
                    status='active',
                    order=next_order + idx,
                    max_score=20
                )
                new_tasks.append(task)

            return Response({
                'world_state': {
                    'week': world.simulation_week,
                    'day': world.simulation_day,
                    'kpis': world.kpi_values,
                    'stakeholders': world.stakeholders[:3]  # Summary
                },
                'triggered_events': world_update.get('triggered_events', []),
                'new_tasks': [self._serialize_task(t) for t in new_tasks],
                'message': f'Advanced to Week {world.simulation_week}, Day {world.simulation_day}'
            })

        except Exception as e:
            return Response(
                {'error': f'Failed to advance time: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @action(detail=True, methods=['post'])
    def hint(self, request, pk=None):
        """Request a hint for the current task."""
        session = get_object_or_404(
            SimulationSession,
            pk=pk,
            user=request.user,
            mode='dynamic'
        )

        task_id = request.data.get('task_id')
        hint_level = request.data.get('hint_level', 1)  # 1=subtle, 2=moderate, 3=direct

        if not task_id:
            return Response(
                {'error': 'task_id is required'},
                status=status.HTTP_400_BAD_REQUEST
            )

        task = get_object_or_404(
            SimulationTask,
            pk=task_id,
            session=session,
            status='active'
        )

        # Get AI service
        ai_service = get_simulation_ai_service()
        language = getattr(request.user, 'preferred_language', 'en') or 'en'

        try:
            # Generate hint for this task
            world = session.world
            hint = ai_service.generate_task_hint(
                task=task,
                world=world,
                profession_profile=session.template.profession_profile,
                hint_level=hint_level,
                language=language
            )

            # Track hint usage
            session.hints_used += 1
            session.save()

            return Response({
                'hint': hint,
                'hint_level': hint_level,
                'hints_used': session.hints_used
            })

        except Exception as e:
            return Response(
                {'error': f'Failed to generate hint: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @action(detail=True, methods=['post'])
    def complete(self, request, pk=None):
        """End simulation and generate comprehensive debrief."""
        session = get_object_or_404(
            SimulationSession,
            pk=pk,
            user=request.user,
            mode='dynamic'
        )

        if session.status != 'in_progress':
            return Response(
                {'error': 'Session is not active'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Mark session as completed
        session.status = 'completed'
        session.completed_at = timezone.now()
        session.save()

        world = session.world
        all_tasks = list(session.tasks.filter(status='completed'))

        # Generate debrief
        ai_service = get_simulation_ai_service()
        language = getattr(request.user, 'preferred_language', 'en') or 'en'

        try:
            debrief = ai_service.generate_comprehensive_debrief(
                session=session,
                world=world,
                all_tasks=all_tasks,
                profession_profile=session.template.profession_profile,
                language=language
            )
        except Exception as e:
            debrief = {
                'strengths': ['Completed the simulation'],
                'weaknesses': ['Could improve decision speed'],
                'recommendations': ['Practice similar scenarios'],
                'decision_patterns': {'key_insight': 'Keep learning!'}
            }

        # Calculate grade
        max_possible = len(all_tasks) * 20  # Each task max 20
        percentage = (session.current_score / max_possible * 100) if max_possible > 0 else 0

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

        session.final_grade = grade
        session.save()

        # Calculate XP (A=1.5x, B=1.2x, C=1.0x, D=0.7x, F=0.5x)
        grade_multipliers = {'A': 1.5, 'B': 1.2, 'C': 1.0, 'D': 0.7, 'F': 0.5}
        xp_awarded = int(session.template.xp_reward * grade_multipliers.get(grade, 1.0))

        # Award XP
        gamification_service = get_gamification_service()
        try:
            gamification_service.award_xp(
                user=session.user,
                source='simulation_complete',
                amount=xp_awarded,
                source_id=session.id,
                source_type='dynamic_simulation',
                description=f'Completed: {session.template.title}'
            )
        except Exception:
            pass

        # Create result
        result = SimulationResult.objects.create(
            session=session,
            user=session.user,
            template=session.template,
            final_score=session.current_score,
            final_grade=grade,
            score_breakdown=[],
            strengths=debrief.get('strengths', []),
            weaknesses=debrief.get('weaknesses', []),
            recommendations=debrief.get('recommendations', []),
            decision_patterns=debrief.get('decision_patterns', {}),
            time_spent_seconds=session.total_time_seconds,
            phases_completed=len(all_tasks),
            hints_used=session.hints_used,
            optimal_decisions=0,
            total_decisions=session.decisions_made,
            xp_awarded=xp_awarded,
            badges_earned=[]
        )

        # Update template stats
        session.template.completion_count += 1
        session.template.save()

        return Response({
            'result_id': result.id,
            'final_score': session.current_score,
            'max_possible': max_possible,
            'percentage': round(percentage, 1),
            'grade': grade,
            'xp_awarded': xp_awarded,
            'debrief': {
                'strengths': debrief.get('strengths', []),
                'weaknesses': debrief.get('weaknesses', []),
                'recommendations': debrief.get('recommendations', []),
                'decision_patterns': debrief.get('decision_patterns', {}),
                'what_senior_would_do': debrief.get('what_senior_would_do', []),
                'alternative_strategies': debrief.get('alternative_strategies', [])
            },
            'final_world_state': {
                'week': world.simulation_week,
                'kpis': world.kpi_values,
                'company_outcome': world.company_context.get('situation', '')
            }
        })

    def _serialize_task(self, task):
        """Helper to serialize a task for API response."""
        return {
            'id': task.id,
            'title': task.title,
            'title_ar': task.title_ar,
            'description': task.description,
            'description_ar': task.description_ar,
            'responsibility_area': task.responsibility_area,
            'input_type': task.input_type,
            'options': task.options,
            'constraints': task.constraints,
            'context': task.context,
            'status': task.status,
            'score': task.score if task.status == 'completed' else None,
            'max_score': task.max_score
        }
