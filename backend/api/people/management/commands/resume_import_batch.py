"""Restart a people-import batch that failed or stalled. Rows that already have an outcome are skipped."""
from django.core.management.base import BaseCommand, CommandError

from api.people import service


class Command(BaseCommand):
    help = "Resume a failed or stalled people-import batch (safe to run twice)."

    def add_arguments(self, parser):
        parser.add_argument("batch_id", type=int)

    def handle(self, *args, **options):
        try:
            batch = service.resume_batch(options["batch_id"])
        except service.ImportRefused as exc:
            raise CommandError(str(exc)) from exc
        self.stdout.write(f"batch {batch.pk} queued again")
