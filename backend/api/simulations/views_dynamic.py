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
from django.db import IntegrityError, transaction
from django.db.models import F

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
from api.billing.errors import EntitlementDenied
from services import ai_budget
from services.simulation_ai_service import get_simulation_ai_service
from services.gamification_service import get_gamification_service
from . import sim_bounds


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
        except EntitlementDenied:
            raise  # DRF answers 402; must not become the 500 below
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
                logger.warning(f"Deleting orphaned session {existing.id} without world")
                existing.delete()

        # P13B-S2-T03: a new run counts; a resumed one (returned above) does not. Flag off does nothing.
        from .experience import sim_access
        sim_access.enforce_run_start(request.user)

        # Create new session
        attempt_number = SimulationSession.objects.filter(
            user=request.user,
            template=template
        ).count() + 1

        # Generate initial world - try AI first, fallback to static generation
        language = getattr(request.user, 'preferred_language', 'en') or 'en'
        world_data = None
        used_fallback = False

        try:
            ai_service = get_simulation_ai_service()
            with ai_budget.for_user(request.user.id):  # T-05c per-user daily cap
                world_data = ai_service.generate_world(
                    template=template,
                    profession_profile=template.profession_profile,
                    user_level=seniority_level,
                    language=language
                )
        except Exception as e:
            logger.warning(f"AI world generation failed, using fallback: {str(e)}")
            world_data = None

        if not world_data:
            used_fallback = True
            world_data = self._generate_fallback_world(template, seniority_level)

        # Wrap session + world + tasks creation in atomic transaction
        # This prevents FK constraint errors from race conditions
        try:
            with transaction.atomic():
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

                # Generate tasks - try AI, fallback to static
                tasks_data = None
                if not used_fallback:
                    try:
                        ai_service = get_simulation_ai_service()
                        with ai_budget.for_user(request.user.id):  # T-05c per-user daily cap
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
                    except Exception as e:
                        logger.warning(f"AI task generation failed, using fallback: {str(e)}")
                        tasks_data = None

                if not tasks_data or len(tasks_data) == 0:
                    tasks_data = self._generate_fallback_tasks(template, seniority_level)

                # Create task objects
                tasks = []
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
                        order=idx,
                        max_score=20
                    )
                    tasks.append(task)

                # Transaction committed here - all objects are now in the database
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

        except IntegrityError as e:
            logger.error(f"Database integrity error creating simulation: {traceback.format_exc()}")
            # Transaction is automatically rolled back by transaction.atomic()
            return Response(
                {'error': 'Database error starting simulation. Please try again or contact support if this persists.'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        except Exception as e:
            logger.error(f"Simulation creation failed: {traceback.format_exc()}")
            # Transaction is automatically rolled back by transaction.atomic()
            return Response(
                {'error': f'Failed to start simulation: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def _generate_fallback_world(self, template, seniority_level):
        """Generate a static world when AI is unavailable."""
        profile = template.profession_profile
        domain_name = template.domain.name if template.domain else 'Professional'

        # Pick company from templates
        companies = profile.company_templates or [
            {'name': 'TechVenture Inc', 'size': '50 employees', 'industry': 'Technology'}
        ]
        company = companies[0] if companies else {'name': 'GlobalCorp', 'size': '200 employees', 'industry': 'Services'}

        # Build KPIs from profile
        kpi_values = {}
        for kpi in (profile.kpis or []):
            kpi_id = kpi.get('id', 'metric')
            good_val = kpi.get('good', 75)
            kpi_values[kpi_id] = max(40, good_val - 20)

        # Stakeholders based on seniority
        stakeholders = [
            {'id': 'manager', 'name': 'Alex Morgan', 'role': 'Direct Manager', 'mood': 'neutral', 'trust_level': 60},
            {'id': 'client', 'name': 'Jordan Lee', 'role': 'Key Client', 'mood': 'neutral', 'trust_level': 50},
            {'id': 'team_lead', 'name': 'Sam Rivera', 'role': 'Team Lead', 'mood': 'happy', 'trust_level': 70},
        ]
        if seniority_level == 'senior':
            stakeholders.append({'id': 'ceo', 'name': 'Chris Taylor', 'role': 'CEO', 'mood': 'concerned', 'trust_level': 45})

        # Market dynamics
        dynamics = profile.market_dynamics or ['market_shifts', 'competitor_actions']
        market_state = {
            'trend': 'growing',
            'competition': 'moderate',
            'active_dynamics': dynamics[:3],
            'industry_news': f'New developments in {domain_name} sector are creating opportunities.'
        }

        return {
            'company_context': {
                'name': company.get('name', 'GlobalCorp'),
                'industry': company.get('industry', domain_name),
                'size': company.get('size', '100 employees'),
                'culture': 'collaborative',
                'current_challenge': f'Improving {domain_name.lower()} outcomes while managing growth'
            },
            'market_state': market_state,
            'stakeholders': stakeholders,
            'kpi_values': kpi_values,
            'upcoming_events': [
                {'week': 2, 'title': 'Quarterly Review', 'description': 'Present progress to leadership'},
                {'week': 3, 'title': 'Client Meeting', 'description': 'Key deliverable discussion'}
            ]
        }

    def _generate_fallback_tasks(self, template, seniority_level):
        """Generate static tasks when AI is unavailable."""
        profile = template.profession_profile
        domain_name = template.domain.name if template.domain else 'Professional'
        responsibilities = profile.responsibilities or ['strategy', 'planning', 'execution']

        task_templates = {
            'strategy': {
                'title': f'Strategic Decision: {domain_name} Direction',
                'title_ar': 'قرار استراتيجي',
                'description': f'Your team needs a decision on the {domain_name.lower()} approach for this quarter. Review the options and choose the best path forward considering team capacity and market conditions.',
                'description_ar': 'يحتاج فريقك إلى قرار بشأن النهج المتبع هذا الربع.',
                'input_type': 'decision',
                'options': [
                    {'id': 'a', 'text': 'Focus on innovation and new initiatives', 'risk': 'high', 'reward': 'high'},
                    {'id': 'b', 'text': 'Optimize existing processes for efficiency', 'risk': 'low', 'reward': 'medium'},
                    {'id': 'c', 'text': 'Balance both with phased implementation', 'risk': 'medium', 'reward': 'medium'},
                    {'id': 'd', 'text': 'Gather more data before deciding', 'risk': 'low', 'reward': 'low'}
                ]
            },
            'planning': {
                'title': f'Resource Allocation: {domain_name} Project',
                'title_ar': 'تخصيص الموارد',
                'description': f'You have a critical {domain_name.lower()} project starting next week. Allocate your team resources across the key workstreams to maximize impact.',
                'description_ar': 'لديك مشروع حاسم يبدأ الأسبوع المقبل. خصص موارد فريقك.',
                'input_type': 'allocation',
                'options': [
                    {'id': 'research', 'text': 'Research & Analysis', 'min': 10, 'max': 50},
                    {'id': 'execution', 'text': 'Execution & Delivery', 'min': 20, 'max': 60},
                    {'id': 'communication', 'text': 'Stakeholder Communication', 'min': 10, 'max': 30},
                    {'id': 'review', 'text': 'Quality Review', 'min': 10, 'max': 30}
                ],
                'constraints': {'total': 100, 'unit': '%'}
            },
            'execution': {
                'title': f'Priority Call: Urgent {domain_name} Issue',
                'title_ar': 'أولوية عاجلة',
                'description': f'Multiple {domain_name.lower()} issues have come up simultaneously. A key client needs attention, your team has a blocker, and leadership wants an update. Prioritize your next actions.',
                'description_ar': 'ظهرت عدة مشاكل في وقت واحد. حدد أولوياتك.',
                'input_type': 'prioritization',
                'options': [
                    {'id': '1', 'text': 'Address client needs immediately', 'urgency': 'high'},
                    {'id': '2', 'text': 'Unblock team first for momentum', 'urgency': 'high'},
                    {'id': '3', 'text': 'Prepare leadership update', 'urgency': 'medium'},
                    {'id': '4', 'text': 'Delegate and handle strategically', 'urgency': 'medium'}
                ]
            },
            'analysis': {
                'title': f'Data Review: {domain_name} Performance',
                'title_ar': 'مراجعة البيانات',
                'description': f'KPIs for the {domain_name.lower()} function are below target. Analyze the situation and recommend the best course of action to improve metrics.',
                'description_ar': 'مؤشرات الأداء أقل من المستهدف. حلل الوضع واقترح الحل.',
                'input_type': 'decision',
                'options': [
                    {'id': 'a', 'text': 'Increase team training and skill development', 'risk': 'low', 'reward': 'medium'},
                    {'id': 'b', 'text': 'Restructure workflow and processes', 'risk': 'medium', 'reward': 'high'},
                    {'id': 'c', 'text': 'Bring in external expertise', 'risk': 'medium', 'reward': 'medium'},
                    {'id': 'd', 'text': 'Set new realistic targets based on capacity', 'risk': 'low', 'reward': 'low'}
                ]
            },
            'communication': {
                'title': f'Stakeholder Communication: {domain_name} Update',
                'title_ar': 'تواصل مع أصحاب المصلحة',
                'description': f'You need to deliver a difficult update about delays in the {domain_name.lower()} deliverables. Choose your communication approach with the key stakeholder.',
                'description_ar': 'تحتاج إلى إيصال تحديث صعب عن التأخيرات.',
                'input_type': 'communication',
                'options': [
                    {'id': 'a', 'text': 'Be direct about challenges and propose solutions', 'tone': 'transparent'},
                    {'id': 'b', 'text': 'Frame positively while acknowledging delays', 'tone': 'diplomatic'},
                    {'id': 'c', 'text': 'Present data and let them draw conclusions', 'tone': 'analytical'},
                    {'id': 'd', 'text': 'Request a meeting to discuss in person', 'tone': 'personal'}
                ]
            },
            'problem_solving': {
                'title': f'Crisis Response: {domain_name} Challenge',
                'title_ar': 'استجابة للأزمات',
                'description': f'An unexpected challenge has emerged in your {domain_name.lower()} area. Quick action is needed but information is incomplete. Decide how to respond.',
                'description_ar': 'ظهر تحدي غير متوقع. يلزم اتخاذ إجراء سريع.',
                'input_type': 'decision',
                'options': [
                    {'id': 'a', 'text': 'Act quickly with available information', 'risk': 'high', 'reward': 'high'},
                    {'id': 'b', 'text': 'Contain the situation while gathering more info', 'risk': 'medium', 'reward': 'medium'},
                    {'id': 'c', 'text': 'Escalate to leadership for guidance', 'risk': 'low', 'reward': 'low'},
                    {'id': 'd', 'text': 'Assemble a task force to address collectively', 'risk': 'medium', 'reward': 'medium'}
                ]
            }
        }

        # Pick 3 tasks based on responsibilities
        tasks = []
        used_types = set()
        for resp in responsibilities[:6]:
            if resp in task_templates and resp not in used_types:
                task = task_templates[resp].copy()
                task['responsibility_area'] = resp
                task['context'] = {'seniority': seniority_level, 'domain': domain_name}
                tasks.append(task)
                used_types.add(resp)
                if len(tasks) >= 3:
                    break

        # If not enough tasks from responsibilities, fill with defaults
        defaults = ['strategy', 'execution', 'analysis']
        for d in defaults:
            if len(tasks) >= 3:
                break
            if d not in used_types and d in task_templates:
                task = task_templates[d].copy()
                task['responsibility_area'] = d
                task['context'] = {'seniority': seniority_level, 'domain': domain_name}
                tasks.append(task)

        return tasks[:3]

    @action(detail=True, methods=['get'])
    def current_tasks(self, request, pk=None):
        """Get active tasks for the current simulation turn."""
        session = get_object_or_404(
            SimulationSession.objects.select_related(
                'template', 'template__profession_profile', 'world'
            ),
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
            'seniority_level': 'mid',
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
            SimulationSession.objects.select_related(
                'template', 'template__profession_profile', 'world'
            ),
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
            with ai_budget.for_user(request.user.id):  # T-05c per-user daily cap
                evaluation = ai_service.evaluate_task_response(
                    task=task,
                    response=response_data,
                    world=world,
                    profession_profile=session.template.profession_profile,
                    language=language
                )
        except Exception as e:
            logger.warning(f"AI evaluation failed, using fallback: {str(e)}")
            evaluation = {
                'score': 12,
                'feedback': 'Your response has been recorded. Good approach to the challenge.',
                'consequence': 'The situation is developing based on your decision.',
                'kpi_changes': {},
                'stakeholder_reactions': {},
                'world_changes': {}
            }

        # Bound every AI-parsed number before it is saved (P04 task 1)
        evaluation = sim_bounds.as_dict(evaluation)
        score = sim_bounds.clamp_score(evaluation.get('score', 0), task.max_score)
        evaluation = {**sim_bounds.cap_json(evaluation), 'score': score}

        # Update task
        task.learner_response = response_data
        task.ai_evaluation = sim_bounds.cap_json(evaluation)
        task.score = evaluation['score']
        task.status = 'completed'
        task.completed_at = timezone.now()
        task.save()

        # Update session score
        session.current_score += task.score
        session.decisions_made += 1
        session.save()

        # Apply KPI changes to world
        profile_kpis = session.template.profession_profile.kpis
        kpi_changes = sim_bounds.apply_kpi_changes(
            world.kpi_values, evaluation.get('kpi_changes'), profile_kpis)

        # Apply stakeholder reactions
        stakeholder_reactions = sim_bounds.cap_json(
            sim_bounds.as_dict(evaluation.get('stakeholder_reactions')))
        for stakeholder_id, reaction in stakeholder_reactions.items():
            reaction = sim_bounds.as_dict(reaction)
            for stakeholder in world.stakeholders:
                if stakeholder.get('id') == stakeholder_id:
                    stakeholder['trust_level'] = sim_bounds.apply_trust(
                        stakeholder.get('trust_level', 50), reaction.get('trust_change', 0))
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

    @action(detail=True, methods=['post'])
    def advance_time(self, request, pk=None):
        """
        Advance to next time period, generate new tasks.
        Can only be called when all active tasks are completed.
        """
        session = get_object_or_404(
            SimulationSession.objects.select_related(
                'template', 'template__profession_profile', 'world'
            ),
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
        language = getattr(request.user, 'preferred_language', 'en') or 'en'
        completed_tasks = list(session.tasks.filter(status='completed').order_by('-completed_at')[:5])

        # Try AI world advancement, fallback to simple progression
        world_update = None
        try:
            ai_service = get_simulation_ai_service()
            with ai_budget.for_user(request.user.id):  # T-05c per-user daily cap
                world_update = ai_service.advance_world(
                    world=world,
                    completed_tasks=completed_tasks,
                    profession_profile=session.template.profession_profile,
                    language=language
                )
        except Exception as e:
            logger.warning(f"AI advance_world failed, using fallback: {str(e)}")

        if not isinstance(world_update, dict):
            world_update = None

        if not world_update:
            # Fallback: simple time progression
            new_day = world.simulation_day + 2
            new_week = world.simulation_week + (1 if new_day > 5 else 0)
            if new_day > 5:
                new_day = 1
            world_update = {
                'new_day': new_day,
                'new_week': new_week,
                'kpi_updates': {},
                'new_events': [],
                'triggered_events': [{'title': 'Time Passes', 'description': 'The week progresses as you handle your responsibilities.'}],
                'stakeholder_updates': [],
                'world_log_entry': {'week': new_week, 'event': 'Routine progression', 'impact': 'neutral'}
            }

        # Update world
        new_day = sim_bounds.as_number(world_update.get('new_day'))
        new_week = sim_bounds.as_number(world_update.get('new_week'))
        world.simulation_day = int(new_day) if new_day is not None and 1 <= new_day <= 7 else world.simulation_day + 1
        world.simulation_week = int(new_week) if new_week is not None and 1 <= new_week <= 520 else world.simulation_week
        sim_bounds.apply_kpi_updates(
            world.kpi_values, world_update.get('kpi_updates'),
            session.template.profession_profile.kpis)
        world.upcoming_events = sim_bounds.cap_json(world_update.get('new_events', []))

        market_updates = sim_bounds.cap_json(sim_bounds.as_dict(world_update.get('market_updates')))
        if market_updates:
            world.market_state = sim_bounds.cap_json(
                {**sim_bounds.as_dict(world.market_state), **market_updates})

        stakeholder_updates = world_update.get('stakeholder_updates')
        for stakeholder_update in stakeholder_updates if isinstance(stakeholder_updates, list) else []:
            if not isinstance(stakeholder_update, dict):
                continue
            for stakeholder in world.stakeholders:
                if stakeholder.get('id') == stakeholder_update.get('id'):
                    stakeholder['trust_level'] = sim_bounds.apply_trust(
                        stakeholder.get('trust_level', 50), stakeholder_update.get('trust_delta', 0))
                    break

        if world_update.get('world_log_entry'):
            world.world_log = sim_bounds.append_world_log(world.world_log, world_update['world_log_entry'])

        world.save()

        # Check if simulation should end
        max_weeks = session.template.duration_weeks or 4
        if world.simulation_week > max_weeks:
            return Response({
                'simulation_complete': True,
                'message': 'Simulation duration reached. Call /complete/ to get final debrief.',
                'final_week': world.simulation_week,
                'final_score': session.current_score
            })

        # Generate new tasks - try AI, fallback to static
        tasks_data = None
        try:
            ai_service = get_simulation_ai_service()
            with ai_budget.for_user(request.user.id):  # T-05c per-user daily cap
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
        except Exception as e:
            logger.warning(f"AI task generation failed in advance_time, using fallback: {str(e)}")

        if not tasks_data or len(tasks_data) == 0:
            tasks_data = self._generate_fallback_tasks(session.template, 'mid')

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
                'stakeholders': world.stakeholders[:3]
            },
            'triggered_events': world_update.get('triggered_events', []),
            'new_tasks': [self._serialize_task(t) for t in new_tasks],
            'message': f'Advanced to Week {world.simulation_week}, Day {world.simulation_day}'
        })

    @action(detail=True, methods=['post'])
    def hint(self, request, pk=None):
        """Request a hint for the current task."""
        session = get_object_or_404(
            SimulationSession.objects.select_related(
                'template', 'template__profession_profile', 'world'
            ),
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
        language = getattr(request.user, 'preferred_language', 'en') or 'en'

        try:
            ai_service = get_simulation_ai_service()
            world = session.world
            with ai_budget.for_user(request.user.id):  # T-05c per-user daily cap
                hint = ai_service.generate_task_hint(
                    task=task,
                    world=world,
                    profession_profile=session.template.profession_profile,
                    hint_level=hint_level,
                    language=language
                )
            if not (hint or '').strip():  # cap reached, count unknown, or AI down: same typed 503 as the coach
                return Response(
                    {'code': 'ai_unavailable', 'detail': 'The AI coach is not available right now. Please try again.'},
                    status=status.HTTP_503_SERVICE_UNAVAILABLE
                )
        except Exception as e:
            logger.warning(f"AI hint generation failed, using fallback: {str(e)}")
            hints_by_level = {
                1: 'Consider the stakeholders affected by this decision and their priorities.',
                2: 'Think about the long-term consequences. Which option balances risk and reward best?',
                3: 'Focus on the option that builds trust with stakeholders while delivering results.'
            }
            hint = hints_by_level.get(hint_level, hints_by_level[1])

        session.hints_used += 1
        session.save()

        return Response({
            'hint': hint,
            'hint_level': hint_level,
            'hints_used': session.hints_used
        })

    @action(detail=True, methods=['post'])
    def complete(self, request, pk=None):
        """End simulation and generate comprehensive debrief."""
        session = get_object_or_404(
            SimulationSession.objects.select_related(
                'template', 'template__profession_profile', 'world'
            ),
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
            with ai_budget.for_user(request.user.id):  # T-05c per-user daily cap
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
            logging.getLogger(__name__).debug("ignored error", exc_info=True)  # EDU-SEC-11: was a silent pass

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

        # Update template stats atomically
        SimulationTemplate.objects.filter(pk=session.template_id).update(
            completion_count=F('completion_count') + 1
        )

        # Emit event for analytics/gamification engines
        try:
            from api.core.engines.event_bus import EventBus
            EventBus.emit(
                'simulation.completed',
                event_type='simulation.completed',
                user=request.user,
                simulation=session.template,
                session=session
            )
        except Exception:
            logging.getLogger(__name__).debug("ignored error", exc_info=True)  # EDU-SEC-11: was a silent pass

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
