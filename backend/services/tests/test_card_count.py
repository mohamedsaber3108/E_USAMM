"""
Phase 0.1 blocking test: card-count floor is enforced without padding or truncation.

- A 20-card course must be flagged for expansion, never padded.
- A 60-card course must keep all 60 cards, never truncated.
"""

import os
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.base")

import django
django.setup()

from django.test import TestCase
from services.enhanced_course_generator import EnhancedCourseGenerator


def _make_card(idx: int, card_type: str = "knowledge") -> dict:
    return {
        "card_type": card_type,
        "card_id": f"k{idx}",
        "title_en": f"Real Card {idx}",
        "title_ar": f"بطاقة حقيقية {idx}",
        "content_en": f"Genuine educational content for card {idx}.",
        "content_ar": f"محتوى تعليمي حقيقي للبطاقة {idx}.",
        "details": {"explanation": f"Explanation {idx}"},
        "details_ar": {"explanation": f"شرح {idx}"},
        "points": 15,
    }


class CardCountFloorTest(TestCase):
    """Phase 0.1: MINIMUM_CARDS is a floor, not a padding target or truncation cap."""

    def setUp(self):
        self.gen = EnhancedCourseGenerator()

    def test_minimum_cards_is_35(self):
        self.assertEqual(self.gen.MINIMUM_CARDS, 35)

    def test_shortfall_flagged_not_padded(self):
        """A course with only 20 real cards must be flagged, not padded."""
        cards = [_make_card(i) for i in range(20)]
        course_data = {
            "metadata": {
                "title": "Short Course",
                "learning_outcomes": [f"Outcome {i}" for i in range(5)],
                "learning_outcomes_ar": [f"نتيجة {i}" for i in range(5)],
            },
            "cards": cards,
        }

        result = self.gen._validate_and_enhance_course_data(
            course_data, "Short Course", "beginner", 4, 35
        )

        self.assertEqual(len(result["cards"]), 20, "Must NOT pad — still 20 real cards")
        self.assertTrue(
            result["metadata"].get("_needs_expansion"),
            "Must flag for expansion review",
        )
        self.assertEqual(result["metadata"]["_card_shortfall"], 15)
        for card in result["cards"]:
            self.assertNotIn("Additional", card.get("title", ""))
            self.assertNotIn("Additional", card.get("title_en", ""))

    def test_excess_cards_not_truncated(self):
        """A course with 60 real cards must keep all 60."""
        cards = [_make_card(i) for i in range(60)]
        course_data = {
            "metadata": {
                "title": "Big Course",
                "learning_outcomes": [f"Outcome {i}" for i in range(6)],
                "learning_outcomes_ar": [f"نتيجة {i}" for i in range(6)],
            },
            "cards": cards,
        }

        result = self.gen._validate_and_enhance_course_data(
            course_data, "Big Course", "intermediate", 8, 60
        )

        self.assertEqual(
            len(result["cards"]), 60,
            "Must NOT truncate — all 60 real cards preserved",
        )
        self.assertFalse(
            result["metadata"].get("_needs_expansion", False),
            "60 cards exceeds floor — no expansion needed",
        )

    def test_exact_minimum_not_flagged(self):
        """A course with exactly 35 cards should not be flagged."""
        cards = [_make_card(i) for i in range(35)]
        course_data = {
            "metadata": {
                "title": "Minimum Course",
                "learning_outcomes": [f"Outcome {i}" for i in range(5)],
                "learning_outcomes_ar": [f"نتيجة {i}" for i in range(5)],
            },
            "cards": cards,
        }

        result = self.gen._validate_and_enhance_course_data(
            course_data, "Minimum Course", "beginner", 5, 35
        )

        self.assertEqual(len(result["cards"]), 35)
        self.assertFalse(result["metadata"].get("_needs_expansion", False))
