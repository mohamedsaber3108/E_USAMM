import uuid
import logging

from django.core.cache import cache
from django.utils.text import slugify
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response

from api.courses.models import Domain
from services.simulation_ai_service import SimulationAIService
from services.simulation_quality_service import (
    calculate_quality_score_from_dict,
    MIN_QUALITY_SCORE,
)
from services.arabic_quality_gate import (
    validate_arabic_quality_simulation,
    quality_result_to_dict,
)
from .models import SimulationTemplate, SimulationPhase, DomainSpecialization

logger = logging.getLogger(__name__)

PREVIEW_CACHE_TTL = 600  # 10 minutes


@api_view(['POST'])
@permission_classes([IsAdminUser])
def generate_simulation(request):
    """
    Step 1: AI-powered simulation generation with quality gate.

    Generates content, scores it, and returns a preview. Nothing is
    saved to the database until the admin confirms via /confirm/.
    """
    data = request.data

    required_fields = ['domain', 'specialization', 'difficulty',
                       'simulation_type', 'learning_objectives']
    for field in required_fields:
        if field not in data:
            return Response(
                {'error': f'Missing required field: {field}'},
                status=status.HTTP_400_BAD_REQUEST,
            )

    try:
        domain = Domain.objects.get(slug=data['domain'])

        specialization, _ = DomainSpecialization.objects.get_or_create(
            domain=domain,
            slug=slugify(data['specialization']),
            defaults={'name': data['specialization']},
        )

        ai_service = SimulationAIService()
        generated = ai_service.generate_complete_simulation(
            domain=domain,
            specialization=specialization,
            difficulty=data['difficulty'],
            simulation_type=data['simulation_type'],
            learning_objectives=data['learning_objectives'],
            scenario_context=data.get('scenario_context', ''),
            duration_weeks=data.get('duration_weeks', 4),
        )

        # --- Quality gate (before any DB write) ---
        quality_score = calculate_quality_score_from_dict(generated)
        arabic_result = validate_arabic_quality_simulation(generated)
        quality_passed = quality_score.passed and arabic_result.passed

        # Store preview in cache
        preview_id = str(uuid.uuid4())
        cache.set(
            f"sim_preview:{preview_id}",
            {
                'generated': generated,
                'user_id': request.user.id,
                'request_data': {
                    'domain_slug': data['domain'],
                    'specialization_slug': slugify(data['specialization']),
                    'specialization_name': data['specialization'],
                    'difficulty': data['difficulty'],
                    'simulation_type': data['simulation_type'],
                    'learning_objectives': data['learning_objectives'],
                    'scenario_context': data.get('scenario_context', ''),
                },
            },
            PREVIEW_CACHE_TTL,
        )

        phases = generated.get('phases', [])

        return Response({
            'preview_id': preview_id,
            'title': generated.get('title', ''),
            'title_ar': generated.get('title_ar', ''),
            'description': generated.get('description', ''),
            'description_ar': generated.get('description_ar', ''),
            'slug': slugify(generated.get('title', '')),
            'learner_role': generated.get('learner_role', ''),
            'phases_count': len(phases),
            'phases': [
                {
                    'id': p.get('id', i + 1),
                    'title': p.get('title', ''),
                    'title_ar': p.get('title_ar', ''),
                    'input_mode': p.get('input_mode', 'choices'),
                    'is_terminal': p.get('is_terminal', False),
                }
                for i, p in enumerate(phases)
            ],
            'endings_count': len(generated.get('endings', [])),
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

    except Domain.DoesNotExist:
        return Response(
            {'error': 'Domain not found'},
            status=status.HTTP_404_NOT_FOUND,
        )
    except Exception as e:
        logger.error(f"Simulation generation failed: {e}")
        return Response(
            {'error': str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )


@api_view(['POST'])
@permission_classes([IsAdminUser])
def confirm_simulation(request):
    """
    Step 2: Confirm a previewed simulation and persist to database.

    Expects: { "preview_id": "<uuid>" }
    """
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

    generated = cached['generated']
    req_data = cached['request_data']

    try:
        domain = Domain.objects.get(slug=req_data['domain_slug'])

        specialization, _ = DomainSpecialization.objects.get_or_create(
            domain=domain,
            slug=req_data['specialization_slug'],
            defaults={'name': req_data['specialization_name']},
        )

        template = SimulationTemplate.objects.create(
            title=generated['title'],
            title_ar=generated.get('title_ar', ''),
            slug=slugify(generated['title']),
            description=generated['description'],
            description_ar=generated.get('description_ar', ''),
            domain=domain,
            specialization=specialization,
            difficulty=req_data['difficulty'],
            experience_type=req_data['simulation_type'],
            simulation_mode='guided',
            scenario_context=generated['scenario_context'],
            learner_role=generated['learner_role'],
            resources_config=generated.get('resources_config', []),
            personas=generated.get('personas', []),
            endings=generated.get('endings', []),
            random_events=generated.get('random_events', []),
            learning_objectives=generated.get(
                'learning_objectives',
                req_data.get('learning_objectives', []),
            ),
            target_skills=generated.get('target_skills', []),
            xp_reward=generated.get('xp_reward', 100),
            estimated_minutes=generated.get('estimated_minutes', 30),
            is_active=False,
        )

        for i, phase_data in enumerate(generated['phases']):
            SimulationPhase.objects.create(
                template=template,
                phase_id=phase_data['id'],
                title=phase_data['title'],
                title_ar=phase_data.get('title_ar', ''),
                narrative_prompt=phase_data['narrative_prompt'],
                input_mode=phase_data.get('input_mode', 'choices'),
                available_actions=phase_data.get('available_actions', []),
                evaluation_criteria=phase_data.get('evaluation_criteria', []),
                transitions=phase_data.get('transitions', {}),
                is_terminal=phase_data.get('is_terminal', False),
                max_phase_score=phase_data.get('max_phase_score', 20),
                order=i,
            )

        cache.delete(f"sim_preview:{preview_id}")

        return Response({
            'id': template.id,
            'slug': template.slug,
            'title': template.title,
            'phases_count': len(generated['phases']),
            'message': 'Simulation created successfully. Review in admin before activating.',
        }, status=status.HTTP_201_CREATED)

    except Domain.DoesNotExist:
        return Response(
            {'error': 'Domain not found'},
            status=status.HTTP_404_NOT_FOUND,
        )
    except Exception as e:
        logger.error(f"Simulation confirm failed: {e}")
        return Response(
            {'error': str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )
