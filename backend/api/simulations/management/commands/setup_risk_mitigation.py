"""
Setup Risk Mitigation - Part 6 Implementation

This management command:
1. Creates default recommendation reasons
2. Sets up domain update cycles for existing domains
3. Initializes any required risk mitigation data
"""

from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta

from api.courses.models import Domain
from api.simulations.models import RecommendationReason
from services.risk_mitigation_service import get_risk_mitigation_service


class Command(BaseCommand):
    """Management command to setup risk mitigation features."""
    
    help = 'Setup risk mitigation features for Part 6'
    
    def handle(self, *args, **options):
        """Execute the command."""
        self.stdout.write(self.style.SUCCESS('Setting up risk mitigation features...'))
        
        # 1. Create default recommendation reasons
        self._create_recommendation_reasons()
        
        # 2. Set up domain update cycles
        self._setup_domain_update_cycles()
        
        self.stdout.write(self.style.SUCCESS('Risk mitigation setup complete!'))
    
    def _create_recommendation_reasons(self):
        """Create default recommendation reasons."""
        reasons = [
            {
                'name': 'Career Progression',
                'description': 'Next simulation in your career journey path'
            },
            {
                'name': 'Similar Content',
                'description': 'Similar to simulations you have completed'
            },
            {
                'name': 'New in Specialization',
                'description': 'New simulation in your area of specialization'
            },
            {
                'name': 'High Quality',
                'description': 'Highly rated by other learners'
            },
            {
                'name': 'Featured',
                'description': 'Featured simulation by our team'
            },
            {
                'name': 'Difficulty Match',
                'description': 'Matches your current skill level'
            },
            {
                'name': 'Time Efficient',
                'description': 'Short simulation for quick learning'
            },
            {
                'name': 'Prerequisite Complete',
                'description': 'You have completed the prerequisite'
            },
        ]
        
        for reason_data in reasons:
            reason, created = RecommendationReason.objects.get_or_create(
                name=reason_data['name'],
                defaults={
                    'description': reason_data['description'],
                    'is_active': True
                }
            )
            
            if created:
                self.stdout.write(f'  Created: {reason.name}')
            else:
                self.stdout.write(f'  Already exists: {reason.name}')
    
    def _setup_domain_update_cycles(self):
        """Set up domain update cycles for existing domains."""
        service = get_risk_mitigation_service()
        
        domains = Domain.objects.filter(active=True)
        
        for domain in domains:
            result = service.schedule_domain_review(
                domain=domain,
                review_cycle='quarterly',
                reviewed_by=None
            )
            
            if result.get('success'):
                self.stdout.write(f'  Scheduled review for: {domain.name}')
            else:
                self.stdout.write(f'  Error scheduling review for: {domain.name}')