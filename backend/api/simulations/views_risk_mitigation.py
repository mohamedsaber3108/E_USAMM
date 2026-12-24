"""
Risk Mitigation API Views - Part 6 Implementation

Endpoints for:
1. Smart Recommendations
2. Progressive Unlocking
3. Version Tracking
4. User Feedback
5. Domain Update Cycles
"""

from rest_framework import viewsets, status, serializers
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from django.shortcuts import get_object_or_404
from django.utils import timezone

from .models import (
    SimulationTemplate,
    UserRecommendation,
    RecommendationReason,
    SimulationVersion,
    DomainUpdateCycle,
    SimulationFeedback,
    CareerJourney,
    UserCareerJourney,
)
from services.risk_mitigation_service import get_risk_mitigation_service
from .serializers import (
    UserRecommendationSerializer,
    RecommendationReasonSerializer,
    SimulationVersionSerializer,
    DomainUpdateCycleSerializer,
    SimulationFeedbackSerializer,
    SimulationTemplateListSerializer,
)


def _as_json(recommendations, request):
    """The service returns model objects; the API must return plain data."""
    return [
        {**r, 'simulation': SimulationTemplateListSerializer(r['simulation'], context={'request': request}).data}
        for r in recommendations
    ]


class SmartRecommendationViewSet(viewsets.ModelViewSet):
    """API for smart recommendations."""
    
    permission_classes = [IsAuthenticated]
    serializer_class = UserRecommendationSerializer
    
    def get_queryset(self):
        return UserRecommendation.objects.filter(user=self.request.user)
    
    def list(self, request, *args, **kwargs):
        """Get recommendations for the current user."""
        service = get_risk_mitigation_service()
        recommendations = service.get_smart_recommendations(
            user=request.user,
            limit=int(request.query_params.get('limit', 5)),
            include_completed=request.query_params.get('include_completed', 'false').lower() == 'true'
        )
        
        return Response({
            'recommendations': _as_json(recommendations, request),
            'count': len(recommendations)
        })
    
    @action(detail=False, methods=['get'])
    def by_priority(self, request):
        """Get recommendations sorted by priority."""
        service = get_risk_mitigation_service()
        recommendations = service.get_smart_recommendations(user=request.user)
        
        # Sort by priority
        recommendations.sort(key=lambda x: x['priority'], reverse=True)
        
        return Response({
            'recommendations': _as_json(recommendations, request),
            'count': len(recommendations)
        })
    
    @action(detail=False, methods=['get'])
    def by_career_journey(self, request):
        """Get recommendations based on career journey progress."""
        service = get_risk_mitigation_service()
        recommendations = service.get_smart_recommendations(user=request.user)
        
        # Filter to career journey recommendations
        journey_recs = [r for r in recommendations if r.get('source') == 'career_journey']
        
        return Response({
            'recommendations': _as_json(journey_recs, request),
            'count': len(journey_recs)
        })
    
    @action(detail=True, methods=['post'])
    def click(self, request, pk=None):
        """Track when user clicks on a recommendation."""
        recommendation = self.get_object()
        service = get_risk_mitigation_service()
        
        result = service.track_recommendation_click(recommendation)
        
        return Response(result)
    
    @action(detail=True, methods=['post'])
    def complete(self, request, pk=None):
        """Track when user completes a recommended simulation."""
        recommendation = self.get_object()
        service = get_risk_mitigation_service()
        
        score = request.data.get('score', 0)
        result = service.track_recommendation_completion(recommendation, score)
        
        return Response(result)


class RecommendationReasonViewSet(viewsets.ReadOnlyModelViewSet):
    """API for recommendation reasons."""
    
    permission_classes = [AllowAny]
    queryset = RecommendationReason.objects.filter(is_active=True)
    serializer_class = RecommendationReasonSerializer


class SimulationVersionViewSet(viewsets.ModelViewSet):
    """API for simulation version tracking."""
    
    permission_classes = [IsAuthenticated]
    serializer_class = SimulationVersionSerializer
    
    def get_queryset(self):
        # Admins can see all versions, regular users only see active versions
        if self.request.user.is_staff:
            return SimulationVersion.objects.all()
        return SimulationVersion.objects.filter(is_active=True)
    
    @action(detail=True, methods=['post'])
    def create_version(self, request, pk=None):
        """Create a new version of a simulation."""
        simulation = get_object_or_404(SimulationTemplate, pk=pk)
        service = get_risk_mitigation_service()
        
        version_number = request.data.get('version_number')
        changelog = request.data.get('changelog', '')
        
        if not version_number:
            return Response(
                {'error': 'version_number is required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        version = service.create_version(
            simulation=simulation,
            version_number=version_number,
            changelog=changelog,
            reviewed_by=request.user
        )
        
        return Response({
            'success': True,
            'version_id': version.id,
            'version_number': version.version_number
        })
    
    @action(detail=True, methods=['get'])
    def history(self, request, pk=None):
        """Get version history for a simulation."""
        simulation = get_object_or_404(SimulationTemplate, pk=pk)
        service = get_risk_mitigation_service()
        
        history = service.get_simulation_history(simulation)
        
        return Response({
            'simulation': simulation.title,
            'versions': history,
            'count': len(history)
        })


class DomainUpdateCycleViewSet(viewsets.ModelViewSet):
    """API for domain update cycles."""
    
    permission_classes = [IsAuthenticated]
    serializer_class = DomainUpdateCycleSerializer
    
    def get_queryset(self):
        # Admins can see all cycles, regular users only see their own
        if self.request.user.is_staff:
            return DomainUpdateCycle.objects.all()
        return DomainUpdateCycle.objects.filter(reviewed_by=self.request.user)
    
    @action(detail=False, methods=['get'])
    def due_review(self, request):
        """Get domains that need review."""
        service = get_risk_mitigation_service()
        domains = service.get_domains_needing_review()
        
        return Response({
            'domains': domains,
            'count': len(domains)
        })
    
    @action(detail=False, methods=['post'])
    def schedule_review(self, request):
        """Schedule a domain for review."""
        service = get_risk_mitigation_service()
        
        domain_slug = request.data.get('domain_slug')
        review_cycle = request.data.get('review_cycle', 'quarterly')
        
        if not domain_slug:
            return Response(
                {'error': 'domain_slug is required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        from api.courses.models import Domain
        domain = get_object_or_404(Domain, slug=domain_slug)
        
        result = service.schedule_domain_review(
            domain=domain,
            review_cycle=review_cycle,
            reviewed_by=request.user
        )
        
        return Response(result)
    
    @action(detail=False, methods=['post'])
    def mark_reviewed(self, request):
        """Mark a domain as reviewed."""
        service = get_risk_mitigation_service()
        
        domain_slug = request.data.get('domain_slug')
        review_notes = request.data.get('review_notes', '')
        
        if not domain_slug:
            return Response(
                {'error': 'domain_slug is required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        from api.courses.models import Domain
        domain = get_object_or_404(Domain, slug=domain_slug)
        
        result = service.mark_domain_reviewed(
            domain=domain,
            review_notes=review_notes,
            reviewed_by=request.user
        )
        
        return Response(result)


class SimulationFeedbackViewSet(viewsets.ModelViewSet):
    """API for simulation feedback."""
    
    permission_classes = [IsAuthenticated]
    serializer_class = SimulationFeedbackSerializer
    
    def get_queryset(self):
        # Users can see their own feedback, admins can see all
        if self.request.user.is_staff:
            return SimulationFeedback.objects.all()
        return SimulationFeedback.objects.filter(user=self.request.user)
    
    def create(self, request, *args, **kwargs):
        """Submit feedback about a simulation."""
        service = get_risk_mitigation_service()
        
        simulation_slug = request.data.get('simulation_slug')
        feedback_type = request.data.get('feedback_type')
        description = request.data.get('description')
        
        if not all([simulation_slug, feedback_type, description]):
            return Response(
                {'error': 'simulation_slug, feedback_type, and description are required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        simulation = get_object_or_404(SimulationTemplate, slug=simulation_slug)
        
        result = service.submit_feedback(
            user=request.user,
            simulation=simulation,
            feedback_type=feedback_type,
            description=description
        )
        
        return Response(result, status=status.HTTP_201_CREATED)
    
    @action(detail=False, methods=['get'])
    def unresolved(self, request):
        """Get unresolved feedback (admin only)."""
        if not request.user.is_staff:
            return Response(
                {'error': 'Admin access required'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        service = get_risk_mitigation_service()
        feedback = service.get_outdated_content_report()
        
        return Response({
            'feedback': feedback,
            'count': len(feedback)
        })
    
    @action(detail=True, methods=['post'])
    def resolve(self, request, pk=None):
        """Resolve feedback (admin only)."""
        if not request.user.is_staff:
            return Response(
                {'error': 'Admin access required'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        service = get_risk_mitigation_service()
        
        resolution_notes = request.data.get('resolution_notes', '')
        
        result = service.resolve_feedback(
            feedback_id=pk,
            resolution_notes=resolution_notes,
            resolved_by=request.user
        )
        
        return Response(result)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def unlock_simulation(request):
    """
    Check if a simulation can be unlocked for the current user.
    
    Input:
    {
        "simulation_slug": "simulation-slug"
    }
    
    Output:
    {
        "can_unlock": true/false,
        "message": "Unlock message",
        "unlock_type": "none|prerequisite|score|completed"
    }
    """
    service = get_risk_mitigation_service()
    
    simulation_slug = request.data.get('simulation_slug')
    
    if not simulation_slug:
        return Response(
            {'error': 'simulation_slug is required'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    simulation = get_object_or_404(SimulationTemplate, slug=simulation_slug)
    
    result = service.unlock_simulation(user=request.user, simulation=simulation)
    
    return Response(result)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_recommendation_reasons(request):
    """Get list of available recommendation reasons."""
    service = get_risk_mitigation_service()
    reasons = service.get_recommendation_reasons()
    
    return Response({
        'reasons': reasons,
        'count': len(reasons)
    })


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def create_recommendation(request):
    """
    Create a manual recommendation for a user.
    
    Input:
    {
        "simulation_slug": "simulation-slug",
        "reason": "Why this simulation was recommended",
        "priority": 5,
        "source": "manual"
    }
    
    Output:
    {
        "success": true,
        "recommendation_id": 123
    }
    """
    service = get_risk_mitigation_service()
    
    simulation_slug = request.data.get('simulation_slug')
    reason = request.data.get('reason', '')
    priority = request.data.get('priority', 5)
    source = request.data.get('source', 'manual')
    
    if not simulation_slug:
        return Response(
            {'error': 'simulation_slug is required'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    simulation = get_object_or_404(SimulationTemplate, slug=simulation_slug)
    
    recommendation = service.create_recommendation(
        user=request.user,
        simulation=simulation,
        reason=reason,
        priority=priority,
        source=source
    )
    
    return Response({
        'success': True,
        'recommendation_id': recommendation.id
    })