"""Print one day of learner presence totals (P20-A1). Read-only, run daily.

Usage: manage.py summarize_presence [--date YYYY-MM-DD]  (default: yesterday)
Counts only, no names or emails.
"""

from datetime import date, timedelta

from django.core.management.base import BaseCommand, CommandError
from django.db.models import Count, Sum
from django.utils import timezone

from api.analytics.models import LearnerDailyPresence


class Command(BaseCommand):
    help = "Print learners, minutes and sessions for one day."

    def add_arguments(self, parser):
        parser.add_argument("--date", help="YYYY-MM-DD, default yesterday")

    def handle(self, *args, **opts):
        if opts["date"]:
            try:
                day = date.fromisoformat(opts["date"])
            except ValueError:
                raise CommandError("--date must look like 2026-12-08")
        else:
            day = timezone.localdate() - timedelta(days=1)
        agg = LearnerDailyPresence.objects.filter(date=day).aggregate(
            learners=Count("id"), minutes=Sum("minutes"), sessions=Sum("sessions")
        )
        self.stdout.write(
            f"{day}: learners={agg['learners']} minutes={agg['minutes'] or 0} sessions={agg['sessions'] or 0}"
        )
