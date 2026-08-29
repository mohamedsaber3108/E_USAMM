"""
Phase 2.6 blocking test: EN↔AR Parity Checker.

Verifies:
1. Correctly flags a manually-introduced drift (missing learning outcome from AR).
2. A fully-parity course passes without flags.
3. Card coverage drift detected.
"""

import os
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.base")

import django
django.setup()

from unittest.mock import MagicMock, patch
from django.test import TestCase

from services.parity_checker import (
    check_parity,
    _check_learning_outcomes,
    _check_card_coverage,
    _check_card_type_distribution,
    parity_report_to_dict,
    ParityDrift,
)


def _mock_course(
    outcomes_en=None,
    outcomes_ar=None,
    cards=None,
):
    course = MagicMock()
    course.pk = 1
    course.learning_outcomes = outcomes_en or []
    course.what_you_learn = outcomes_en or []
    course.what_you_learn_ar = outcomes_ar
    course.learning_outcomes_ar = outcomes_ar
    course.description = "A test course about Python"
    course.domain = None

    if cards is None:
        cards = []
    mock_qs = MagicMock()
    mock_qs.filter.return_value = mock_qs
    mock_qs.count.return_value = len(cards)
    mock_qs.__iter__ = lambda self: iter(cards)
    mock_qs.__len__ = lambda self: len(cards)
    course.cards = mock_qs

    return course


def _mock_card(pk, card_type="knowledge", has_ar=True):
    card = MagicMock()
    card.pk = pk
    card.card_type = card_type
    card.title_ar = "عنوان" if has_ar else None
    card.content_ar = "محتوى تعليمي كامل باللغة العربية" if has_ar else None
    card.content = "Full educational content in English"
    return card


class LearningOutcomeDriftTest(TestCase):
    """Phase 2.6 blocking test: detect missing learning outcome from AR."""

    def test_flags_missing_ar_outcome(self):
        """Removing one outcome from AR triggers a flag."""
        course = _mock_course(
            outcomes_en=[
                "Understand Python basics",
                "Write functions",
                "Handle exceptions",
                "Use data structures",
                "Build a project",
            ],
            outcomes_ar=[
                "فهم أساسيات بايثون",
                "كتابة الدوال",
                "التعامل مع الاستثناءات",
                # Missing: "Use data structures" equivalent
                # Missing: "Build a project" equivalent
            ],
        )

        drifts = _check_learning_outcomes(course)
        self.assertGreater(len(drifts), 0)
        drift = drifts[0]
        self.assertEqual(drift.dimension, "learning_outcomes_count")
        self.assertEqual(drift.severity, "flag")
        self.assertEqual(drift.en_value, "5")
        self.assertEqual(drift.ar_value, "3")

    def test_no_drift_when_equal(self):
        """Equal counts produce no drift."""
        course = _mock_course(
            outcomes_en=["Learn A", "Learn B", "Learn C"],
            outcomes_ar=["تعلم أ", "تعلم ب", "تعلم ج"],
        )
        drifts = _check_learning_outcomes(course)
        self.assertEqual(len(drifts), 0)

    def test_single_missing_is_warning_not_flag(self):
        """Difference of exactly 1 is a warning, not a flag."""
        course = _mock_course(
            outcomes_en=["Learn A", "Learn B", "Learn C"],
            outcomes_ar=["تعلم أ", "تعلم ب"],
        )
        drifts = _check_learning_outcomes(course)
        self.assertEqual(len(drifts), 1)
        self.assertEqual(drifts[0].severity, "warning")


class CardCoverageDriftTest(TestCase):
    """Test card-level Arabic coverage detection."""

    def test_flags_missing_ar_cards(self):
        cards = [
            _mock_card(1, has_ar=True),
            _mock_card(2, has_ar=True),
            _mock_card(3, has_ar=False),
            _mock_card(4, has_ar=False),
            _mock_card(5, has_ar=False),
        ]
        course = _mock_course(cards=cards)
        drifts = _check_card_coverage(course)
        self.assertGreater(len(drifts), 0)
        self.assertIn("60%", drifts[0].explanation)

    def test_no_drift_full_coverage(self):
        cards = [_mock_card(i, has_ar=True) for i in range(10)]
        course = _mock_course(cards=cards)
        drifts = _check_card_coverage(course)
        self.assertEqual(len(drifts), 0)


class FullParityReportTest(TestCase):
    """Test the full check_parity function."""

    def test_drift_report_serializes(self):
        course = _mock_course(
            outcomes_en=["A", "B", "C", "D", "E"],
            outcomes_ar=["أ", "ب"],
            cards=[_mock_card(i, has_ar=True) for i in range(5)],
        )
        report = check_parity(course)
        self.assertFalse(report.passed)
        self.assertGreater(len(report.drifts), 0)

        d = parity_report_to_dict(report)
        self.assertIn("drifts", d)
        self.assertIn("passed", d)
        self.assertFalse(d["passed"])

    def test_clean_course_passes(self):
        cards = [_mock_card(i, has_ar=True) for i in range(10)]
        course = _mock_course(
            outcomes_en=["A", "B", "C"],
            outcomes_ar=["أ", "ب", "ج"],
            cards=cards,
        )
        report = check_parity(course)
        self.assertTrue(report.passed)
