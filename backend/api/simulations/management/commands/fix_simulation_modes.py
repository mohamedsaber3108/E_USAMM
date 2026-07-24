"""
Fix simulation modes: set simulations without phases to 'dynamic' mode.
This prevents 500 errors when users try to play guided simulations that have no phases.
"""

from django.core.management.base import BaseCommand
from api.simulations.models import SimulationTemplate


class Command(BaseCommand):
    help = 'Set simulations without phases to dynamic mode'

    def handle(self, *args, **options):
        templates_without_phases = SimulationTemplate.objects.filter(
            is_active=True,
            simulation_mode='guided'
        ).exclude(
            phases__isnull=False
        )

        count = templates_without_phases.count()

        if count == 0:
            self.stdout.write(self.style.SUCCESS('All guided simulations have phases. No fix needed.'))
            return

        self.stdout.write(f'\n Found {count} guided simulations without phases.')
        self.stdout.write(' Updating to dynamic mode...\n')

        updated = templates_without_phases.update(simulation_mode='dynamic')

        self.stdout.write(self.style.SUCCESS(f'\n ✅ Updated {updated} simulations to dynamic mode.'))
        self.stdout.write(' These simulations will now use AI-generated content instead of crashing.\n')

        remaining_guided = SimulationTemplate.objects.filter(
            is_active=True, simulation_mode='guided'
        ).count()
        total_dynamic = SimulationTemplate.objects.filter(
            is_active=True, simulation_mode='dynamic'
        ).count()

        self.stdout.write(f' Summary:')
        self.stdout.write(f'   Guided (with phases): {remaining_guided}')
        self.stdout.write(f'   Dynamic (AI-generated): {total_dynamic}')
        self.stdout.write(f'   Total active: {remaining_guided + total_dynamic}\n')
