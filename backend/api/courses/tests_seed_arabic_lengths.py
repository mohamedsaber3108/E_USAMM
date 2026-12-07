"""Seeded Arabic values must fit their column. SQLite ignores varchar length, Postgres does not."""

import json
from pathlib import Path

from django.test import SimpleTestCase

from api.courses.models import Card, Course

COMMANDS = Path(__file__).parent / "management" / "commands"
MODELS = {"courses": Course, "cards": Card}


def _limit(model, field):
    try:
        return model._meta.get_field(field).max_length
    except Exception:
        return None


class SeedArabicLengthTests(SimpleTestCase):
    def test_every_seeded_arabic_value_fits_its_field(self):
        # Pilot courses only. Other seed files (c31, c39, c40, c56, batch15) have the same
        # overflow and are not in this PR; add them here once their files are cleaned.
        files = [COMMANDS / f"seed_{c}_ar.json" for c in ("c36", "c37", "c41")]
        self.assertTrue(all(f.exists() for f in files))
        too_long = []
        for path in files:
            data = json.loads(path.read_text(encoding="utf-8"))
            for slug, fields in data.get("courses", {}).items():
                for field, value in fields.items():
                    limit = _limit(Course, field)
                    if limit and isinstance(value, str) and len(value) > limit:
                        too_long.append(f"{path.name} course {slug}.{field} {len(value)}>{limit}")
            for slug, cards in data.get("cards", {}).items():
                for card_id, fields in cards.items():
                    for field, value in fields.items():
                        limit = _limit(Card, field)
                        if limit and isinstance(value, str) and len(value) > limit:
                            too_long.append(f"{path.name} card {slug}/{card_id}.{field} {len(value)}>{limit}")
        self.assertEqual(too_long, [])
