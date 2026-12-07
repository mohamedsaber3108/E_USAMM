"""P05 T14: pick (or show) the Daily Challenge for a date. Safe to run again: one row per date."""
import datetime

from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from api.simulations.experience import daily


class Command(BaseCommand):
    help = 'Create the Daily Challenge for a date (default: today, UTC).'

    def add_arguments(self, parser):
        parser.add_argument('--date', help='YYYY-MM-DD')

    def handle(self, *args, **opts):
        try:
            day = datetime.date.fromisoformat(opts['date']) if opts.get('date') else timezone.now().date()
        except ValueError as exc:
            raise CommandError('--date must be YYYY-MM-DD') from exc
        c = daily.pick(day)
        self.stdout.write(f'{c.date} {c.scenario} seed={c.seed} difficulty={c.difficulty}')
