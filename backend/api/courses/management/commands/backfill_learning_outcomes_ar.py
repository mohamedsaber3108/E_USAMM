"""
Backfill what_you_learn_ar for all published courses that have learning_outcomes
but no Arabic translation yet. Uses the translation engine's translate_fields().
"""

import time
from django.core.management.base import BaseCommand
from api.courses.models import Course
from api.translation.engine import translate_fields
from api.translation.validators import contains_scaffolding


class Command(BaseCommand):
    help = "Backfill what_you_learn_ar from learning_outcomes for all published courses"

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Show what would be translated without saving",
        )
        parser.add_argument(
            "--force",
            action="store_true",
            help="Re-translate even if what_you_learn_ar already has content",
        )

    def handle(self, *args, **options):
        dry_run = options["dry_run"]
        force = options["force"]

        courses = Course.objects.filter(
            status="published",
            learning_outcomes__isnull=False,
        ).exclude(learning_outcomes=[])

        if not force:
            courses = courses.filter(what_you_learn_ar=[])

        total = courses.count()
        self.stdout.write(f"Found {total} courses to backfill")

        success = 0
        skipped = 0
        failed = 0

        for course in courses.iterator():
            outcomes = course.learning_outcomes
            if not isinstance(outcomes, list) or not outcomes:
                skipped += 1
                continue

            outcome_fields = {
                f"outcome_{i}": item
                for i, item in enumerate(outcomes)
                if isinstance(item, str) and item.strip()
            }

            if not outcome_fields:
                skipped += 1
                continue

            if dry_run:
                self.stdout.write(
                    f"  [DRY RUN] Would translate {len(outcome_fields)} outcomes "
                    f"for: {course.title} (id={course.id})"
                )
                success += 1
                continue

            context = (
                f"Course: {course.title}, "
                f"Category: {course.category.name if course.category else ''}, "
                f"Difficulty: {course.difficulty}"
            )

            try:
                result = translate_fields(outcome_fields, context=context)
                if result:
                    translated = [
                        result.get(f"outcome_{i}", outcomes[i])
                        for i in range(len(outcomes))
                    ]
                    translated = [
                        o for o in translated
                        if isinstance(o, str) and o.strip() and not contains_scaffolding(o)
                    ]
                    if translated:
                        course.what_you_learn_ar = translated
                        course.save(update_fields=["what_you_learn_ar"])
                        success += 1
                        self.stdout.write(
                            self.style.SUCCESS(
                                f"  ✓ {course.title} ({len(translated)} outcomes)"
                            )
                        )
                    else:
                        failed += 1
                        self.stdout.write(
                            self.style.WARNING(
                                f"  ✗ {course.title} — all translations rejected (scaffolding)"
                            )
                        )
                else:
                    failed += 1
                    self.stdout.write(
                        self.style.WARNING(f"  ✗ {course.title} — translation returned empty")
                    )
            except Exception as e:
                failed += 1
                self.stdout.write(
                    self.style.ERROR(f"  ✗ {course.title} — error: {e}")
                )

            time.sleep(1)

        self.stdout.write("")
        self.stdout.write(self.style.SUCCESS(f"Done! Success: {success}, Skipped: {skipped}, Failed: {failed}"))
