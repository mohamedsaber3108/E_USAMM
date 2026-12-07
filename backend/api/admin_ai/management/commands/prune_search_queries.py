"""Remove search-query log rows past the retention period (P08-S2-T11). Run by hand or by cron."""
from django.core.management.base import BaseCommand

from api.admin_ai import search_log


class Command(BaseCommand):
    help = "Remove SearchQueryDay rows older than the retention days (default 90)."

    def add_arguments(self, parser):
        parser.add_argument("--days", type=int, default=search_log.RETENTION_DAYS)

    def handle(self, *args, **options):
        days = max(options["days"], 7)
        self.stdout.write(f"removed {search_log.prune(days)} rows older than {days} days")
