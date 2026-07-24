"""
Fix profession profiles: link all dynamic simulations to their domain's profession profile.
This prevents 'no profession profile configured' errors.
"""

from django.core.management.base import BaseCommand
from api.simulations.models import SimulationTemplate, ProfessionProfile
from api.courses.models import Domain


class Command(BaseCommand):
    help = 'Link dynamic simulations to their domain profession profiles'

    def handle(self, *args, **options):
        self.stdout.write('\n🔧 Fixing Profession Profile Links')
        self.stdout.write('=' * 60)

        # Get all dynamic simulations without a profession profile
        templates_without_profile = SimulationTemplate.objects.filter(
            is_active=True,
            simulation_mode='dynamic',
            profession_profile__isnull=True
        )

        count = templates_without_profile.count()
        self.stdout.write(f'\n Found {count} dynamic simulations without profession profile.')

        if count == 0:
            self.stdout.write(self.style.SUCCESS(' All dynamic simulations have profiles. No fix needed.\n'))
            return

        # Get all existing profession profiles
        profiles = ProfessionProfile.objects.all()
        self.stdout.write(f' Existing profession profiles: {profiles.count()}')

        for profile in profiles:
            self.stdout.write(f'   - {profile.domain.name} (domain: {profile.domain.slug})')

        # Create missing profiles for domains that don't have one
        domains_with_dynamic_sims = Domain.objects.filter(
            simulations__simulation_mode='dynamic',
            simulations__is_active=True
        ).distinct()

        created_profiles = 0
        for domain in domains_with_dynamic_sims:
            if not hasattr(domain, 'profession_profile') or not ProfessionProfile.objects.filter(domain=domain).exists():
                # Create a default profession profile for this domain
                profile = ProfessionProfile.objects.create(
                    domain=domain,
                    responsibilities=[
                        'strategy', 'planning', 'execution',
                        'analysis', 'communication', 'problem_solving',
                        'decision_making', 'team_coordination',
                        'client_management', 'quality_assurance',
                        'reporting', 'innovation'
                    ],
                    kpis=[
                        {'id': 'quality', 'name': 'Quality Score', 'unit': '%', 'good': 85},
                        {'id': 'efficiency', 'name': 'Efficiency', 'unit': '%', 'good': 80},
                        {'id': 'delivery', 'name': 'On-time Delivery', 'unit': '%', 'good': 90},
                        {'id': 'satisfaction', 'name': 'Satisfaction', 'unit': '%', 'good': 85},
                        {'id': 'growth', 'name': 'Growth Rate', 'unit': '%', 'good': 15},
                        {'id': 'innovation', 'name': 'Innovation Index', 'unit': 'score', 'good': 7}
                    ],
                    tools=['analytics_platform', 'project_management', 'communication_tools',
                           'documentation', 'reporting_dashboard', 'collaboration_suite'],
                    market_dynamics=[
                        'market_shifts', 'competitor_actions', 'technology_changes',
                        'regulatory_updates', 'client_demands', 'team_changes',
                        'budget_constraints'
                    ],
                    seniority_levels=[
                        {'level': 'junior', 'focus': ['execution', 'learning', 'reporting'], 'weeks': 4},
                        {'level': 'mid', 'focus': ['strategy', 'optimization', 'mentoring'], 'weeks': 8},
                        {'level': 'senior', 'focus': ['leadership', 'innovation', 'stakeholders'], 'weeks': 12}
                    ],
                    company_templates=[
                        {'name': 'TechStartup', 'size': '20 employees', 'industry': 'Technology'},
                        {'name': 'MidCorp', 'size': '200 employees', 'industry': 'Services'},
                        {'name': 'Enterprise', 'size': '1000 employees', 'industry': 'Corporate'},
                        {'name': 'Agency', 'size': '50 employees', 'industry': 'Consulting'}
                    ]
                )
                created_profiles += 1
                self.stdout.write(f'   ✅ Created profile for: {domain.name}')

        if created_profiles:
            self.stdout.write(f'\n Created {created_profiles} new profession profiles.')

        # Now link all dynamic simulations to their domain's profession profile
        linked = 0
        failed = 0

        for template in templates_without_profile:
            try:
                profile = ProfessionProfile.objects.get(domain=template.domain)
                template.profession_profile = profile
                template.save(update_fields=['profession_profile'])
                linked += 1
            except ProfessionProfile.DoesNotExist:
                failed += 1
                self.stdout.write(
                    self.style.WARNING(f'   ⚠️  No profile for domain: {template.domain.name} (sim: {template.slug})')
                )

        self.stdout.write(f'\n✅ Results:')
        self.stdout.write(f'   Linked: {linked} simulations')
        if failed:
            self.stdout.write(f'   Failed: {failed} simulations (no profile for domain)')
        self.stdout.write(f'   Created profiles: {created_profiles}')

        # Final verification
        still_missing = SimulationTemplate.objects.filter(
            is_active=True,
            simulation_mode='dynamic',
            profession_profile__isnull=True
        ).count()

        if still_missing == 0:
            self.stdout.write(self.style.SUCCESS(f'\n🎉 All dynamic simulations now have profession profiles!'))
        else:
            self.stdout.write(self.style.WARNING(f'\n⚠️  {still_missing} simulations still missing profiles.'))

        self.stdout.write('')
