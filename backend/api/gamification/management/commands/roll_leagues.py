"""Close a league week and write results. Safe to run again: a week with
results is skipped.

Default week: the last finished week (Monday to Sunday, UTC).
Run once a week, for example Monday morning. Scheduling is not part of this command.
"""

from datetime import date, timedelta

from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from api.gamification.leagues import roll_week, week_start_of
from api.gamification.leagues_flags import leagues_enabled


class Command(BaseCommand):
    help = "Roll the finished league week (idempotent). Needs LEAGUES_ENABLED."

    def add_arguments(self, parser):
        parser.add_argument("--week-start", help="Monday of the week, YYYY-MM-DD")

    def handle(self, *args, **opts):
        if not leagues_enabled():
            self.stdout.write("LEAGUES_ENABLED is off: nothing done.")
            return
        raw = opts.get("week_start")
        if raw:
            try:
                week = date.fromisoformat(raw)
            except ValueError:
                raise CommandError("--week-start must be YYYY-MM-DD")
            if week.weekday() != 0:
                raise CommandError("--week-start must be a Monday")
        else:
            week = week_start_of(timezone.now()) - timedelta(days=7)
        if week >= week_start_of(timezone.now()):
            raise CommandError("that week is not finished yet")
        created = roll_week(week)
        self.stdout.write(f"week {week}: {created} results written")
