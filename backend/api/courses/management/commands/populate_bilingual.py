"""
Management command to populate bilingual (Arabic) content for courses and cards.
Reads from a JSON file with the structure:
{
  "courses": {
    "<slug>": {
      "title_ar": "...",
      "subtitle_ar": "...",
      "description_ar": "...",
      "description": "..." (optional - rewritten English)
    }
  },
  "cards": {
    "<course_slug>": {
      "<card_id>": {
        "title_ar": "...",
        "content_ar": "...",
        "details_ar": {...},
        "title": "..." (optional - rewritten English),
        "content": "..." (optional - rewritten English),
        "details": {...} (optional - rewritten English)
      }
    }
  },
  "categories": {
    "<slug>": {
      "name_ar": "...",
      "description_ar": "..."
    }
  }
}
"""

import json
from django.core.management.base import BaseCommand
from api.courses.models import Course, Card, CourseCategory
from api.translation.validators import validate_arabic_content, contains_scaffolding


class Command(BaseCommand):
    help = "Populate bilingual content from a JSON file"

    def add_arguments(self, parser):
        parser.add_argument("json_file", type=str, help="Path to bilingual content JSON")
        parser.add_argument(
            "--dry-run", action="store_true", help="Show what would be updated"
        )

    def handle(self, *args, **options):
        with open(options["json_file"], "r", encoding="utf-8") as f:
            data = json.load(f)

        dry_run = options["dry_run"]
        stats = {"courses": 0, "cards": 0, "categories": 0}

        # Categories
        for slug, cat_data in data.get("categories", {}).items():
            try:
                cat = CourseCategory.objects.get(slug=slug)
                for field, value in cat_data.items():
                    setattr(cat, field, value)
                if not dry_run:
                    cat.save()
                stats["categories"] += 1
            except CourseCategory.DoesNotExist:
                self.stderr.write(f"Category not found: {slug}")

        # Courses
        for slug, course_data in data.get("courses", {}).items():
            try:
                course = Course.objects.get(slug=slug)
                for field, value in course_data.items():
                    if isinstance(value, str):
                        # Reject scaffolding in Arabic fields
                        if field.endswith("_ar"):
                            marker = contains_scaffolding(value)
                            if marker:
                                self.stderr.write(
                                    f"REJECTED {slug}.{field}: scaffolding marker '{marker}' detected"
                                )
                                continue
                        model_field = Course._meta.get_field(field) if hasattr(Course, field) else None
                        if model_field and hasattr(model_field, 'max_length') and model_field.max_length:
                            value = value[:model_field.max_length]
                    setattr(course, field, value)
                if not dry_run:
                    course.save()
                stats["courses"] += 1
            except Course.DoesNotExist:
                self.stderr.write(f"Course not found: {slug}")
            except Exception as e:
                self.stderr.write(f"Error saving course {slug}: {e}")

        # Cards
        for course_slug, cards_data in data.get("cards", {}).items():
            try:
                course = Course.objects.get(slug=course_slug)
            except Course.DoesNotExist:
                self.stderr.write(f"Course not found for cards: {course_slug}")
                continue

            for card_id, card_data in cards_data.items():
                try:
                    card = Card.objects.get(course=course, card_id=card_id)
                    skip_card = False
                    for field, value in card_data.items():
                        if isinstance(value, str):
                            # Reject scaffolding in Arabic fields
                            if field.endswith("_ar"):
                                marker = contains_scaffolding(value)
                                if marker:
                                    self.stderr.write(
                                        f"REJECTED {course_slug}/{card_id}.{field}: "
                                        f"scaffolding marker '{marker}' detected"
                                    )
                                    skip_card = True
                                    break
                            # Truncate to field max_length if applicable
                            model_field = Card._meta.get_field(field) if hasattr(Card, field) else None
                            if model_field and hasattr(model_field, 'max_length') and model_field.max_length:
                                value = value[:model_field.max_length]
                        elif isinstance(value, dict) and field.endswith("_ar"):
                            # Check nested dict values for scaffolding
                            for sub_key, sub_val in value.items():
                                if isinstance(sub_val, str):
                                    marker = contains_scaffolding(sub_val)
                                    if marker:
                                        self.stderr.write(
                                            f"REJECTED {course_slug}/{card_id}.{field}.{sub_key}: "
                                            f"scaffolding marker '{marker}' detected"
                                        )
                                        skip_card = True
                                        break
                            if skip_card:
                                break
                        setattr(card, field, value)
                    if skip_card:
                        continue
                    if not dry_run:
                        card.save()
                    stats["cards"] += 1
                except Card.DoesNotExist:
                    self.stderr.write(f"Card not found: {course_slug}/{card_id}")
                except Exception as e:
                    self.stderr.write(f"Error saving card {course_slug}/{card_id}: {e}")

        prefix = "[DRY RUN] " if dry_run else ""
        self.stdout.write(
            self.style.SUCCESS(
                f"{prefix}Updated: {stats['categories']} categories, "
                f"{stats['courses']} courses, {stats['cards']} cards"
            )
        )
