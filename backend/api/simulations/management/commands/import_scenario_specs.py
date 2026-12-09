"""Import the fixture scenario specs into ScenarioSpec as drafts. Idempotent. Never publishes."""
import json

from django.core.management.base import BaseCommand

from api.simulations.models_specs import ScenarioSpec, spec_checksum
from api.simulations.views_v2 import FIXTURES, SCENARIOS


class Command(BaseCommand):
    help = 'Import fixture scenario specs into the database as drafts (idempotent).'

    def handle(self, *args, **options):
        created = unchanged = 0
        for name in sorted(SCENARIOS):
            spec = json.loads((FIXTURES / f'{name}.json').read_text())
            checksum = spec_checksum(spec)
            if ScenarioSpec.objects.filter(scenario=name, checksum=checksum).exists():
                unchanged += 1
                continue
            last = ScenarioSpec.objects.filter(scenario=name).order_by('-version').first()
            ScenarioSpec.objects.create(
                scenario=name, version=(last.version + 1) if last else 1, status=ScenarioSpec.DRAFT,
                kind=str(spec.get('kind', '')), locale='all', spec=spec)
            created += 1
        self.stdout.write(f'imported {created} draft(s), {unchanged} unchanged')
