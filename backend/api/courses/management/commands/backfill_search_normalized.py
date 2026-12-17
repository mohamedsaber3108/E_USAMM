"""WT-27a: fill Course.search_normalized. Idempotent, batched, safe to rerun.

Run after migrate. Safe while WT_SEARCH_V2_ENABLED is off (nothing reads the column).
"""
from django.core.management.base import BaseCommand

from api.core.search_normalize import course_search_text
from api.courses.models import Course


class Command(BaseCommand):
    help = "Fill or refresh Course.search_normalized in batches."

    def add_arguments(self, parser):
        parser.add_argument("--batch-size", type=int, default=200)

    def handle(self, *args, **opts):
        size = max(1, opts["batch_size"])
        changed = 0
        last_pk = 0
        while True:
            rows = list(
                Course.objects.filter(pk__gt=last_pk)
                .order_by("pk")
                .only("pk", "title", "title_ar", "subtitle", "subtitle_ar", "search_normalized")[:size]
            )
            if not rows:
                break
            last_pk = rows[-1].pk
            for course in rows:
                value = course_search_text(course)
                if course.search_normalized != value:
                    # queryset update: no save() side effects, no signals, no updated_at change
                    Course.objects.filter(pk=course.pk).update(search_normalized=value)
                    changed += 1
        self.stdout.write(f"backfill_search_normalized: {changed} updated")
