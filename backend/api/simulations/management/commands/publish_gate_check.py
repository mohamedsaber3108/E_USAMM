"""P25-A5-T3: playtest a stored ScenarioSpec and, with --publish, publish it only if the playtest is clean.

  publish_gate_check --scenario NAME [--spec-version N] [--locale L] [--runs 1000] [--publish]

Without --publish it only prints the report; it exits with an error if the playtest has issues.
With --publish a clean spec becomes published; a failing one stays draft and the command fails.
The check always runs here, whatever SIM_PUBLISH_GATE_ENABLED says (that flag only gates save()).
"""
from django.core.management.base import BaseCommand, CommandError

from api.simulations.engine.core.world import WorldConfigError
from api.simulations.engine.kinds.registry import KindError
from api.simulations.models_specs import ScenarioSpec
from api.simulations.publish_gate import DEFAULT_RUNS, check_spec


class Command(BaseCommand):
    help = 'Playtest a ScenarioSpec and refuse to publish it when the report has issues.'

    def add_arguments(self, parser):
        parser.add_argument('--scenario', required=True)
        parser.add_argument('--spec-version', type=int, help='default: newest version')
        parser.add_argument('--locale', default='all')
        parser.add_argument('--runs', type=int, default=DEFAULT_RUNS)
        parser.add_argument('--publish', action='store_true')

    def handle(self, *args, **opts):
        rows = ScenarioSpec.objects.filter(scenario=opts['scenario'], locale=opts['locale'])
        if opts['spec_version'] is not None:
            rows = rows.filter(version=opts['spec_version'])
        row = rows.order_by('-version').first()
        if row is None:
            raise CommandError('no such scenario spec')
        try:
            report = check_spec(row.spec, runs=opts['runs'])
        except (WorldConfigError, KindError) as exc:
            raise CommandError(f'playtest could not run: {exc}') from exc
        if report is None:
            self.stdout.write(f'{row}: no kind, nothing to playtest')
        else:
            self.stdout.write(f"{row}: runs={report['runs']} spread={report['spread']} top={report['top']} "
                              f"{'OK' if report['ok'] else 'ISSUES'}")
            for issue in report['issues']:
                self.stdout.write(f'  ! {issue}')
            if not report['ok']:
                raise CommandError('publish refused: playtest found issues')
        if opts['publish']:
            row.status = ScenarioSpec.PUBLISHED
            row.save()  # the save gate runs again (same seeds) when the flag is on
            self.stdout.write(f'{row}: published')
