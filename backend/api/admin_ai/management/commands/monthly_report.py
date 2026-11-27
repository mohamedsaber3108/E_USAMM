"""Print the monthly Education report as JSON. Numbers only. Sends nothing."""

import json

from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from api.admin_ai.monthly_report import build_report


class Command(BaseCommand):
    help = "Print the monthly Education report (numbers only) as JSON."

    def add_arguments(self, parser):
        parser.add_argument("--year", type=int)
        parser.add_argument("--month", type=int)

    def handle(self, *args, **opts):
        now = timezone.localtime()  # site time zone, same as the report months
        year = opts["year"] or now.year
        month = opts["month"] or now.month
        if not 1 <= month <= 12 or not 2000 <= year <= 2100:
            raise CommandError("month must be 1-12 and year 2000-2100")
        self.stdout.write(json.dumps(build_report(year, month), ensure_ascii=False, indent=2))
