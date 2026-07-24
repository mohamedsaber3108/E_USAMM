"""
Risk Mitigation Service - Part 6 Implementation

This service handles:
1. Progressive Unlocking - Difficulty-based simulation unlocking
2. Smart Recommendations - AI-powered simulation suggestions
3. Version Tracking - Template version management
4. User Feedback - Outdated content reporting
5. Domain Update Cycles - Content maintenance scheduling
"""

import logging
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
from django.utils import timezone
from django.db.models import Q, Avg, Count

from api.simulations.models import (
    SimulationTemplate,
    SimulationSession,
    SimulationResult,
    UserRecommendation,
    RecommendationReason,
    SimulationVersion,
    DomainUpdateCycle,
    SimulationFeedback,
    CareerJourney,
    UserCareerJourney,
    DomainSpecialization,
)
from api.courses.models import Domain

logger = logging.getLogger(__name__)


class RiskMitigationService:
    """
    Service for implementing Part 6 risk mitigation strategies.
    """

    # ============================================================================
    # RISK 1 & 2: Content Creation & Quality - Already Mitigated
    # ============================================================================
    # - AI-assisted generation reduces manual work by 70%
    # - Quality checker automates QA
    # - Templates can be cloned and modified
    # - Mandatory manual review before activation (is_active=False default)
    # - Iterative prompt improvement based on patterns

    # ============================================================================
    # RISK 3: User Overwhelm - Smart Recommendations & Progressive Unlocking
    # ============================================================================

    def get_smart_recommendations(
        self,
        user,
        limit: int = 5,
        include_completed: bool = False
    ) -> List[Dict[str, Any]]:
        """
        Generate smart recommendations based on user's progress and preferences.
        
        Recommendation factors:
        1. Career journey progress (suggest next simulation)
        2. Completed simulations (similar difficulty/domain)
        3. User's specialization interests
        4. High-quality simulations not yet tried
        5. Featured simulations matching user profile
        
        Args:
            user: Django user object
            limit: Maximum number of recommendations
            include_completed: Whether to include already completed simulations
            
        Returns:
            List of recommendation dictionaries with simulation details
        """
        recommendations = []
        
        # 1. Career Journey Progression
        user_journeys = UserCareerJourney.objects.filter(
            user=user,
            status='in_progress'
        ).select_related('journey')
        
        for journey in user_journeys:
            # Find next simulation in journey
            next_sim = self._get_next_journey_simulation(journey)
            if next_sim:
                recommendations.append({
                    'simulation': next_sim.simulation,
                    'reason': 'Next in your career journey',
                    'priority': 9,
                    'source': 'career_journey',
                    'session_data': {
                        'journey_slug': journey.journey.slug,
                        'week_number': next_sim.week_number
                    }
                })
        
        # 2. Completed simulations - suggest similar ones
        completed_results = SimulationResult.objects.filter(
            user=user
        ).select_related('template').order_by('-completed_at')[:10]
        
        for result in completed_results:
            # Find similar simulations (same domain, different difficulty)
            similar = SimulationTemplate.objects.filter(
                domain=result.template.domain,
                is_active=True,
                is_locked=False
            ).exclude(id=result.template.id)[:3]
            
            for sim in similar:
                if not include_completed and self._is_completed(user, sim):
                    continue
                    
                recommendations.append({
                    'simulation': sim,
                    'reason': f'Similar to {result.template.title}',
                    'priority': 7,
                    'source': 'completed_similar',
                    'session_data': {
                        'completed_template_id': result.template.id
                    }
                })
        
        # 3. Specialization-based recommendations
        user_specializations = DomainSpecialization.objects.filter(
            simulations__sessions__user=user
        ).distinct()[:3]
        
        for spec in user_specializations:
            # Find simulations in this specialization
            spec_sims = SimulationTemplate.objects.filter(
                specialization=spec,
                is_active=True,
                is_locked=False
            ).exclude(
                id__in=[r.template.id for r in completed_results]
            )[:2]
            
            for sim in spec_sims:
                recommendations.append({
                    'simulation': sim,
                    'reason': f'New in {spec.name}',
                    'priority': 6,
                    'source': 'specialization',
                    'session_data': {
                        'specialization_slug': spec.slug
                    }
                })
        
        # 4. High-quality simulations
        high_quality = SimulationTemplate.objects.filter(
            is_active=True,
            is_locked=False,
            average_score__gte=70
        ).exclude(
            id__in=[r.template.id for r in completed_results]
        ).order_by('-average_score')[:3]
        
        for sim in high_quality:
            recommendations.append({
                'simulation': sim,
                'reason': 'Highly rated by other learners',
                'priority': 5,
                'source': 'high_quality',
                'session_data': {
                    'average_score': sim.average_score
                }
            })
        
        # 5. Featured simulations
        featured = SimulationTemplate.objects.filter(
            is_active=True,
            is_locked=False,
            is_featured=True
        ).exclude(
            id__in=[r.template.id for r in completed_results]
        )[:2]
        
        for sim in featured:
            recommendations.append({
                'simulation': sim,
                'reason': 'Featured simulation',
                'priority': 8,
                'source': 'featured',
                'session_data': {}
            })
        
        # Deduplicate and sort by priority
        seen = set()
        unique_recs = []
        for rec in recommendations:
            sim_id = rec['simulation'].id
            if sim_id not in seen:
                seen.add(sim_id)
                unique_recs.append(rec)
        
        unique_recs.sort(key=lambda x: x['priority'], reverse=True)
        
        return unique_recs[:limit]

    def _get_next_journey_simulation(self, journey: UserCareerJourney) -> Optional[Any]:
        """Get the next simulation in a career journey."""
        current_week = journey.current_week
        return journey.journey.journey_simulations.filter(
            week_number=current_week + 1
        ).first()

    def _is_completed(self, user, simulation: SimulationTemplate) -> bool:
        """Check if a user has completed a simulation."""
        return SimulationResult.objects.filter(
            user=user,
            template=simulation
        ).exists()

    def unlock_simulation(self, user, simulation: SimulationTemplate) -> Dict[str, Any]:
        """
        Check if a simulation can be unlocked for a user.
        
        Unlock conditions:
        1. Simulation is not locked
        2. User has completed the required prerequisite simulation
        3. User has achieved the minimum required score
        
        Args:
            user: Django user object
            simulation: SimulationTemplate to check
            
        Returns:
            Dict with unlock status and message
        """
        if not simulation.is_locked:
            return {
                'can_unlock': True,
                'message': 'Simulation is available',
                'unlock_type': 'none'
            }
        
        # Check prerequisite completion
        if simulation.requires_completion:
            completed = SimulationResult.objects.filter(
                user=user,
                template=simulation.requires_completion
            ).exists()
            
            if not completed:
                return {
                    'can_unlock': False,
                    'message': simulation.unlock_message or 
                              f'Complete "{simulation.requires_completion.title}" first',
                    'unlock_type': 'prerequisite'
                }
        
        # Check minimum score requirement
        if simulation.min_score_to_unlock > 0:
            result = SimulationResult.objects.filter(
                user=user,
                template=simulation
            ).first()
            
            if result and result.final_score < simulation.min_score_to_unlock:
                return {
                    'can_unlock': False,
                    'message': f'Need score of {simulation.min_score_to_unlock} to unlock',
                    'unlock_type': 'score'
                }
        
        # Unlock the simulation
        simulation.is_locked = False
        simulation.save()
        
        return {
            'can_unlock': True,
            'message': 'Simulation unlocked!',
            'unlock_type': 'completed'
        }

    # ============================================================================
    # RISK 4: Maintenance Burden - Version Tracking & Feedback
    # ============================================================================

    def create_version(self, simulation: SimulationTemplate, 
                       version_number: str,
                       changelog: str = '',
                       reviewed_by=None) -> SimulationVersion:
        """
        Create a new version of a simulation template.
        
        Args:
            simulation: The simulation template to version
            version_number: Version identifier (e.g., "v1.1", "2024-Q1")
            changelog: Description of changes
            reviewed_by: User who reviewed the changes
            
        Returns:
            Created SimulationVersion object
        """
        version = SimulationVersion.objects.create(
            simulation=simulation,
            version_number=version_number,
            changelog=changelog,
            reviewed_by=reviewed_by,
            is_active=True
        )
        
        # Deactivate previous versions
        SimulationVersion.objects.filter(
            simulation=simulation
        ).exclude(id=version.id).update(is_active=False)
        
        return version

    def get_simulation_history(self, simulation: SimulationTemplate) -> List[Dict[str, Any]]:
        """Get version history for a simulation."""
        versions = SimulationVersion.objects.filter(
            simulation=simulation
        ).order_by('-version_number')
        
        return [{
            'version': v.version_number,
            'created_at': v.created_at,
            'updated_at': v.updated_at,
            'is_active': v.is_active,
            'changelog': v.changelog,
            'reviewed_by': v.reviewed_by.get_full_name() if v.reviewed_by else None
        } for v in versions]

    def submit_feedback(self, user, simulation: SimulationTemplate,
                       feedback_type: str, description: str) -> Dict[str, Any]:
        """
        Submit feedback about a simulation.
        
        Args:
            user: Django user object
            simulation: The simulation being feedback on
            feedback_type: Type of feedback (outdated, inaccurate, etc.)
            description: Detailed feedback
            
        Returns:
            Dict with feedback status
        """
        feedback = SimulationFeedback.objects.create(
            user=user,
            simulation=simulation,
            feedback_type=feedback_type,
            description=description
        )
        
        return {
            'success': True,
            'feedback_id': feedback.id,
            'message': 'Thank you for your feedback. We will review it shortly.'
        }

    def resolve_feedback(self, feedback_id: int, 
                        resolution_notes: str = '',
                        resolved_by=None) -> Dict[str, Any]:
        """
        Resolve user feedback.
        
        Args:
            feedback_id: ID of the feedback to resolve
            resolution_notes: Admin notes on resolution
            resolved_by: Admin user resolving the feedback
            
        Returns:
            Dict with resolution status
        """
        try:
            feedback = SimulationFeedback.objects.get(id=feedback_id)
        except SimulationFeedback.DoesNotExist:
            return {
                'success': False,
                'error': 'Feedback not found'
            }
        
        feedback.is_resolved = True
        feedback.resolution_notes = resolution_notes
        feedback.resolved_by = resolved_by
        feedback.resolved_at = timezone.now()
        feedback.save()
        
        return {
            'success': True,
            'feedback_id': feedback.id,
            'message': 'Feedback resolved'
        }

    def get_outdated_content_report(self) -> List[Dict[str, Any]]:
        """Get report of potentially outdated content based on feedback."""
        outdated_feedback = SimulationFeedback.objects.filter(
            feedback_type='outdated',
            is_resolved=False
        ).select_related('user', 'simulation').order_by('-created_at')
        
        return [{
            'feedback_id': f.id,
            'user': f.user.get_full_name() or f.user.email,
            'simulation': f.simulation.title,
            'simulation_slug': f.simulation.slug,
            'description': f.description,
            'created_at': f.created_at,
            'domain': f.simulation.domain.name if f.simulation.domain else None
        } for f in outdated_feedback]

    # ============================================================================
    # Domain Update Cycles
    # ============================================================================

    def get_domains_needing_review(self) -> List[Dict[str, Any]]:
        """Get domains that are due for review."""
        today = timezone.now().date()
        
        domains = DomainUpdateCycle.objects.filter(
            next_review_due__lte=today,
            is_reviewed=False
        ).select_related('domain', 'reviewed_by')
        
        return [{
            'domain': d.domain.name,
            'domain_slug': d.domain.slug,
            'review_cycle': d.review_cycle,
            'last_reviewed_at': d.last_reviewed_at,
            'next_review_due': d.next_review_due,
            'review_notes': d.review_notes
        } for d in domains]

    def schedule_domain_review(self, domain: Domain,
                               review_cycle: str = 'quarterly',
                               reviewed_by=None) -> Dict[str, Any]:
        """
        Schedule a domain for review.
        
        Args:
            domain: Domain to schedule review for
            review_cycle: How often to review (monthly, quarterly, etc.)
            reviewed_by: User scheduling the review
            
        Returns:
            Dict with review schedule
        """
        cycle, created = DomainUpdateCycle.objects.get_or_create(
            domain=domain,
            defaults={
                'review_cycle': review_cycle,
                'reviewed_by': reviewed_by
            }
        )
        
        if not created:
            cycle.review_cycle = review_cycle
            cycle.reviewed_by = reviewed_by
            cycle.is_reviewed = False
            cycle.last_reviewed_at = timezone.now()
            cycle.update_next_review()
            cycle.save()
        
        return {
            'success': True,
            'domain': domain.name,
            'review_cycle': cycle.review_cycle,
            'next_review_due': cycle.next_review_due
        }

    def mark_domain_reviewed(self, domain: Domain,
                            review_notes: str = '',
                            reviewed_by=None) -> Dict[str, Any]:
        """
        Mark a domain as reviewed.
        
        Args:
            domain: Domain that was reviewed
            review_notes: Notes from the review
            reviewed_by: User who performed the review
            
        Returns:
            Dict with review status
        """
        try:
            cycle = DomainUpdateCycle.objects.get(domain=domain)
        except DomainUpdateCycle.DoesNotExist:
            return {
                'success': False,
                'error': 'No review cycle found for this domain'
            }
        
        cycle.is_reviewed = True
        cycle.review_notes = review_notes
        cycle.reviewed_by = reviewed_by
        cycle.last_reviewed_at = timezone.now()
        cycle.update_next_review()
        cycle.save()
        
        return {
            'success': True,
            'domain': domain.name,
            'next_review_due': cycle.next_review_due
        }

    # ============================================================================
    # Helper Methods
    # ============================================================================

    def get_recommendation_reasons(self) -> List[Dict[str, Any]]:
        """Get list of available recommendation reasons."""
        reasons = RecommendationReason.objects.filter(is_active=True)
        return [{
            'name': r.name,
            'description': r.description
        } for r in reasons]

    def create_recommendation(self, user, simulation: SimulationTemplate,
                             reason: str, priority: int = 5,
                             source: str = 'manual',
                             session_data: Dict = None) -> UserRecommendation:
        """
        Create a recommendation for a user.
        
        Args:
            user: User to recommend to
            simulation: Simulation to recommend
            reason: Why this simulation was recommended
            priority: Priority level (1-10)
            source: Source of recommendation
            session_data: Additional context
            
        Returns:
            Created UserRecommendation object
        """
        return UserRecommendation.objects.create(
            user=user,
            simulation=simulation,
            reason=reason,
            priority=priority,
            session_data=session_data or {}
        )

    def track_recommendation_click(self, recommendation: UserRecommendation) -> Dict[str, Any]:
        """Track when a user clicks on a recommendation."""
        recommendation.is_viewed = True
        recommendation.is_clicked = True
        recommendation.save()
        
        return {
            'success': True,
            'recommendation_id': recommendation.id
        }

    def track_recommendation_completion(self, recommendation: UserRecommendation,
                                       score: int = 0) -> Dict[str, Any]:
        """Track when a user completes a recommended simulation."""
        recommendation.is_completed = True
        recommendation.save()
        
        return {
            'success': True,
            'recommendation_id': recommendation.id,
            'score': score
        }


# Singleton instance
_risk_mitigation_service = None


def get_risk_mitigation_service() -> RiskMitigationService:
    """Get or create the RiskMitigationService singleton."""
    global _risk_mitigation_service
    if _risk_mitigation_service is None:
        _risk_mitigation_service = RiskMitigationService()
    return _risk_mitigation_service