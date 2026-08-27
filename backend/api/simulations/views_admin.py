from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response
from rest_framework import status
from services.simulation_ai_service import SimulationAIService
from .models import SimulationTemplate, SimulationPhase, DomainSpecialization
from api.courses.models import Domain
from django.utils.text import slugify

@api_view(['POST'])
@permission_classes([IsAdminUser])
def generate_simulation(request):
    """
    AI-powered simulation generation endpoint.
    
    Input:
    {
        "domain": "marketing",
        "specialization": "Performance Marketing",
        "difficulty": "intermediate",
        "simulation_type": "scenario",
        "duration_weeks": 4,
        "learning_objectives": ["Optimize ad campaigns", "Analyze metrics"],
        "scenario_context": "E-commerce company with $50K monthly ad budget"
    }
    
    Output:
    {
        "id": 123,
        "slug": "performance-marketing-campaign-optimization",
        "title": "Ad Campaign Performance Crisis",
        "phases_count": 5
    }
    """
    data = request.data
    
    # Validate inputs
    required_fields = ['domain', 'specialization', 'difficulty', 'simulation_type', 'learning_objectives']
    for field in required_fields:
        if field not in data:
            return Response({'error': f'Missing required field: {field}'}, status=status.HTTP_400_BAD_REQUEST)
    
    try:
        # Get domain
        domain = Domain.objects.get(slug=data['domain'])
        
        # Get or create specialization
        specialization, _ = DomainSpecialization.objects.get_or_create(
            domain=domain,
            slug=slugify(data['specialization']),
            defaults={'name': data['specialization']}
        )
        
        # Generate simulation using AI
        ai_service = SimulationAIService()
        generated = ai_service.generate_complete_simulation(
            domain=domain,
            specialization=specialization,
            difficulty=data['difficulty'],
            simulation_type=data['simulation_type'],
            learning_objectives=data['learning_objectives'],
            scenario_context=data.get('scenario_context', ''),
            duration_weeks=data.get('duration_weeks', 4)
        )
        
        # Create SimulationTemplate
        template = SimulationTemplate.objects.create(
            title=generated['title'],
            title_ar=generated.get('title_ar', ''),
            slug=slugify(generated['title']),
            description=generated['description'],
            description_ar=generated.get('description_ar', ''),
            domain=domain,
            specialization=specialization,
            difficulty=data['difficulty'],
            experience_type=data['simulation_type'],
            simulation_mode='guided',
            scenario_context=generated['scenario_context'],
            learner_role=generated['learner_role'],
            resources_config=generated.get('resources_config', []),
            personas=generated.get('personas', []),
            endings=generated.get('endings', []),
            random_events=generated.get('random_events', []),
            learning_objectives=generated.get('learning_objectives', data.get('learning_objectives', [])),
            target_skills=generated.get('target_skills', []),
            xp_reward=generated.get('xp_reward', 100),
            estimated_minutes=generated.get('estimated_minutes', 30),
            is_active=False,
        )
        
        # Create phases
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
                order=i
            )
        
        return Response({
            'id': template.id,
            'slug': template.slug,
            'title': template.title,
            'phases_count': len(generated['phases']),
            'message': 'Simulation generated successfully. Please review in admin before activating.'
        }, status=status.HTTP_201_CREATED)
        
    except Domain.DoesNotExist:
        return Response({'error': 'Domain not found'}, status=status.HTTP_404_NOT_FOUND)
    except Exception as e:
        return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)