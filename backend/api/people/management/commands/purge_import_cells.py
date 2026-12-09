"""Clear raw cells and parsed personal data of people-import batches nobody finished.

Run it from cron or the scheduler every hour. TTL: PEOPLE_IMPORT_PURGE_HOURS (default 24).
"""
from django.core.management.base import BaseCommand

from api.people import service


class Command(BaseCommand):
    help = "Purge raw cells of stale people-import batches (preview or failed rows past the TTL)."

    def handle(self, *args, **options):
        stats = service.purge_stale()
        self.stdout.write(f"expired={stats['expired']} rows_cleared={stats['rows_cleared']}")
