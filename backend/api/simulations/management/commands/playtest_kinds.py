"""P25-A5: play bot policies (random, greedy, cautious, expert) on kind scenarios and print a report.

Offline tool. No database, no LLM, no network. The SIM_V3_KINDS_ENABLED flag is not needed.

  playtest_kinds                         the built-in sample scenario of every kind
  playtest_kinds --kind queue_ops        one built-in sample
  playtest_kinds --spec scenario.json    your own scenario file (the kind is inside the file)
  --runs N  seeded runs per bot (default 200)   --max-steps M  most rounds per run (default 500)
  --strict  exit with an error if any scenario has issues
"""
import json
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from api.simulations.engine.core.world import WorldConfigError
from api.simulations.engine.kinds.playtest import playtest
from api.simulations.engine.kinds.playtest_samples import SAMPLE_SPECS
from api.simulations.engine.kinds.policies import POLICY_NAMES
from api.simulations.engine.kinds.registry import KindError

_MAX_SPEC_BYTES = 1_000_000


class Command(BaseCommand):
    help = 'Run bot playtests on P25 kind scenarios and report score spread, dominant strategy, NaN and dead ends.'

    def add_arguments(self, parser):
        parser.add_argument('--kind', choices=sorted(SAMPLE_SPECS), help='one built-in sample scenario')
        parser.add_argument('--spec', help='path to a scenario JSON file')
        parser.add_argument('--runs', type=int, default=200)
        parser.add_argument('--max-steps', type=int, default=500)
        parser.add_argument('--seed', type=int, default=0)
        parser.add_argument('--policies', nargs='+', choices=POLICY_NAMES, default=list(POLICY_NAMES))
        parser.add_argument('--json', action='store_true', help='print the reports as JSON')
        parser.add_argument('--strict', action='store_true', help='fail if any scenario has issues')

    def _specs(self, opts):
        if opts['spec']:
            path = Path(opts['spec'])
            try:
                if path.stat().st_size > _MAX_SPEC_BYTES:
                    raise CommandError('spec file is too big')
                return [json.loads(path.read_text(encoding='utf-8'))]
            except (OSError, ValueError) as exc:
                raise CommandError(f'cannot read spec: {type(exc).__name__}') from exc
        names = [opts['kind']] if opts['kind'] else sorted(SAMPLE_SPECS)
        return [SAMPLE_SPECS[n] for n in names]

    def handle(self, *args, **opts):
        reports = []
        for spec in self._specs(opts):
            try:
                reports.append(playtest(spec, runs=opts['runs'], max_steps=opts['max_steps'], seed=opts['seed'],
                                        policies=opts['policies']))
            except (WorldConfigError, KindError) as exc:
                raise CommandError(str(exc)) from exc
        if opts['json']:
            self.stdout.write(json.dumps(reports, indent=2, sort_keys=True))
        else:
            for r in reports:
                self.stdout.write(f"{r['kind']}: runs={r['runs']} spread={r['spread']} top={r['top']} "
                                  f"dominant={r['dominant']} {'OK' if r['ok'] else 'ISSUES'}")
                for name, s in r['policies'].items():
                    self.stdout.write(f"  {name:9} mean={s['mean']:7.2f} std={s['std']:6.2f} "
                                      f"min={s['min']:7.2f} max={s['max']:7.2f}")
                for issue in r['issues']:
                    self.stdout.write(f'  ! {issue}')
        if opts['strict'] and any(not r['ok'] for r in reports):
            raise CommandError('playtest found issues')
