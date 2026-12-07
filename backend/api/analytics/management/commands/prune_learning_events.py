"""Delete LearningEvent rows older than --days (default 400, owner ruling 2026-12-06).

Chosen: delete, not anonymize. LearningEvent.actor is a non-null ForeignKey, so
anonymizing would need a schema change, and the rows are append-only and only
useful per learner. Prints counts only.
"""

from datetime import timedelta

from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from api.analytics.models import LearningEvent


class Command(BaseCommand):
    help = "Delete learning events older than --days (default 400)."

    def add_arguments(self, parser):
        parser.add_argument("--days", type=int, default=400)
        parser.add_argument("--dry-run", action="store_true")
        parser.add_argument("--batch-size", type=int, default=1000)

    def handle(self, *args, **opts):
        days, batch = opts["days"], opts["batch_size"]
        if days < 1 or batch < 1:
            raise CommandError("--days and --batch-size must be at least 1")
        cutoff = timezone.now() - timedelta(days=days)
        old = LearningEvent.objects.filter(timestamp__lt=cutoff)
        if opts["dry_run"]:
            self.stdout.write(f"dry-run: {old.count()} learning events older than {days} days")
            return
        total = 0
        while True:
            ids = list(old.values_list("pk", flat=True)[:batch])
            if not ids:
                break
            total += LearningEvent.objects.filter(pk__in=ids).delete()[0]
        self.stdout.write(f"deleted {total} learning events older than {days} days")
