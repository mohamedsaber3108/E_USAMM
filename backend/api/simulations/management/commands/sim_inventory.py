"""List every simulation template with usage, language, v1/v2 and a target v3 kind (P25-A4).

Read-only by default. Writes a report file only where --output says.
--write-drafts stores draft v3 specs in the ScenarioSpec store when it exists (never publishes,
never overwrites). Usage:
    manage.py sim_inventory --output /path/report.json [--format json|csv] [--with-drafts]
"""
import csv
import json

from django.core.management.base import BaseCommand, CommandError
from django.db.models import Count, Q

from api.simulations import inventory
from api.simulations.models import SimulationTemplate

CSV_FIELDS = ['id', 'slug', 'title', 'type', 'domain', 'difficulty', 'language', 'engine', 'active',
              'phases', 'plays', 'completions', 'avg_score', 'target_kind', 'confidence', 'reason']


class Command(BaseCommand):
    help = 'Read-only inventory of all simulation templates with a target v3 kind.'

    def add_arguments(self, parser):
        parser.add_argument('--output', required=True, help='Report file path (.json or .csv).')
        parser.add_argument('--format', choices=['json', 'csv'], help='Default: from the file extension.')
        parser.add_argument('--with-drafts', action='store_true', help='Include draft v3 specs (json only).')
        parser.add_argument('--write-drafts', action='store_true',
                            help='Store drafts in ScenarioSpec when available. Only writes with this flag.')

    def handle(self, *args, **opts):
        fmt = opts['format'] or ('csv' if opts['output'].lower().endswith('.csv') else 'json')
        if fmt == 'csv' and opts['with_drafts']:
            raise CommandError('--with-drafts needs json output.')
        qs = (SimulationTemplate.objects.select_related('domain', 'specialization')
              .prefetch_related('phases').order_by('id')
              .annotate(n_plays=Count('sessions', distinct=True),
                        n_done=Count('sessions', filter=Q(sessions__status='completed'), distinct=True)))
        dicts = [inventory.template_to_dict(t, t.n_plays, t.n_done) for t in qs]
        rows = [inventory.inventory_row(d) for d in dicts]
        drafts = [inventory.extract_v1_draft(d) for d in dicts] if (opts['with_drafts'] or opts['write_drafts']) else []

        with open(opts['output'], 'w', newline='', encoding='utf-8') as fh:
            if fmt == 'csv':
                w = csv.DictWriter(fh, fieldnames=CSV_FIELDS)
                w.writeheader()
                w.writerows(rows)
            else:
                summary = {
                    'total': len(rows),
                    'by_type': _count(rows, 'type'), 'by_kind': _count(rows, 'target_kind'),
                    'by_language': _count(rows, 'language'), 'by_engine': _count(rows, 'engine'),
                    'low_confidence': sum(1 for r in rows if r['confidence'] < 0.5),
                }
                body = {'summary': summary, 'templates': rows}
                if opts['with_drafts']:
                    body['drafts'] = drafts
                json.dump(body, fh, ensure_ascii=False, indent=2, default=str)

        written = self._write_drafts(drafts) if opts['write_drafts'] else None
        self.stdout.write(f"{len(rows)} templates -> {opts['output']}")
        if written is not None:
            self.stdout.write(f'drafts written: {written}')

    def _write_drafts(self, drafts):
        try:
            from api.simulations.models_specs import ScenarioSpec
        except ImportError:
            raise CommandError('ScenarioSpec store not available in this build; no drafts written.')
        n = 0
        for d in drafts:
            key = f"v1_{d['source']['slug']}"[:64]
            _, created = ScenarioSpec.objects.get_or_create(
                scenario=key, version=1, locale='all',
                defaults={'spec': d, 'kind': d['kind'], 'status': ScenarioSpec.DRAFT})
            n += created
        return n


def _count(rows, key):
    out = {}
    for r in rows:
        out[r[key]] = out.get(r[key], 0) + 1
    return dict(sorted(out.items()))
