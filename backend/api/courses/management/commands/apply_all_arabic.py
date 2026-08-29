"""
Apply Arabic translations from all *_ar.json seed files to existing courses.

Scans this directory for *_ar.json files, matches course slugs in the DB,
and sets _ar fields on Course and Card objects.

Usage:
    python manage.py apply_all_arabic
    python manage.py apply_all_arabic --dry-run
"""

import json
from pathlib import Path

from django.core.management.base import BaseCommand

from api.courses.models import Card, Course


class Command(BaseCommand):
    help = "Apply Arabic content from all *_ar.json files to existing courses and cards"

    def add_arguments(self, parser):
        parser.add_argument("--dry-run", action="store_true")

    def handle(self, *args, **options):
        dry_run = options["dry_run"]
        commands_dir = Path(__file__).parent
        ar_files = sorted(commands_dir.glob("*_ar.json"))

        if not ar_files:
            self.stderr.write("No *_ar.json files found.")
            return

        total_courses = 0
        total_cards = 0
        total_fields = 0
        skipped_slugs = []

        for ar_file in ar_files:
            data = json.loads(ar_file.read_text(encoding="utf-8"))
            courses_data = data.get("courses", {})
            cards_data = data.get("cards", {})

            for slug, fields in courses_data.items():
                try:
                    course = Course.objects.get(slug=slug)
                except Course.DoesNotExist:
                    skipped_slugs.append(slug)
                    continue

                changed = False
                for field, value in fields.items():
                    current = getattr(course, field, None)
                    if current != value:
                        if not dry_run:
                            setattr(course, field, value)
                        changed = True
                        total_fields += 1

                if changed and not dry_run:
                    course.save()
                if changed:
                    total_courses += 1

            for slug, card_map in cards_data.items():
                try:
                    course = Course.objects.get(slug=slug)
                except Course.DoesNotExist:
                    continue

                for card_id, card_fields in card_map.items():
                    try:
                        card = Card.objects.get(course=course, card_id=card_id)
                    except Card.DoesNotExist:
                        continue

                    changed = False
                    for field, value in card_fields.items():
                        current = getattr(card, field, None)
                        if current != value:
                            if not dry_run:
                                setattr(card, field, value)
                            changed = True
                            total_fields += 1

                    if changed and not dry_run:
                        card.save()
                    if changed:
                        total_cards += 1

        prefix = "[DRY RUN] " if dry_run else ""
        self.stdout.write(
            self.style.SUCCESS(
                f"{prefix}Applied Arabic: {total_fields} fields across "
                f"{total_courses} courses, {total_cards} cards "
                f"({len(ar_files)} JSON files scanned)"
            )
        )
        if skipped_slugs:
            self.stdout.write(
                self.style.WARNING(
                    f"Skipped {len(skipped_slugs)} slugs (not in DB): "
                    f"{', '.join(skipped_slugs[:10])}"
                    + ("..." if len(skipped_slugs) > 10 else "")
                )
            )
