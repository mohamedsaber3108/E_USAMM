"""
Phase 3 blocking tests: Educational Methodology Rules.

Each of the 4 mandatory rules independently demonstrated blocking a
deliberately-violating test case.
"""

import os
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.base")

import django
django.setup()

from django.test import TestCase

from services.methodology_rules import (
    check_retrieval_practice,
    check_spaced_practice,
    check_feedback_guardrail,
    check_backward_design,
    check_retrieval_practice_cards,
    validate_methodology_rules,
    methodology_result_to_dict,
)


class RetrievalPracticeTest(TestCase):
    """Rule 1: Every module after the first must have at least one quiz card."""

    def test_blocks_module_without_quiz(self):
        """A module with zero quiz cards after the first module is blocked."""
        plan = {
            "modules": [
                {
                    "title_en": "Module 1: Introduction",
                    "concepts": ["basics", "overview"],
                    "card_types": {"knowledge": 7, "quiz": 3, "action": 2},
                },
                {
                    "title_en": "Module 2: Advanced Topics",
                    "concepts": ["advanced_concept"],
                    "card_types": {"knowledge": 10, "quiz": 0, "action": 2},
                },
            ],
            "learning_objectives": ["Learn basics", "Apply advanced concepts"],
        }
        violations = check_retrieval_practice(plan)
        self.assertEqual(len(violations), 1)
        self.assertEqual(violations[0].rule, "retrieval_practice")
        self.assertEqual(violations[0].severity, "block")
        self.assertIn("Module 2", violations[0].detail)

    def test_passes_when_all_modules_have_quiz(self):
        plan = {
            "modules": [
                {"title_en": "M1", "concepts": ["a"], "card_types": {"knowledge": 5, "quiz": 2}},
                {"title_en": "M2", "concepts": ["b"], "card_types": {"knowledge": 5, "quiz": 1}},
                {"title_en": "M3", "concepts": ["c"], "card_types": {"knowledge": 5, "quiz": 2}},
            ],
            "learning_objectives": ["Learn a", "Learn b", "Learn c"],
        }
        violations = check_retrieval_practice(plan)
        self.assertEqual(len(violations), 0)

    def test_first_module_exempt(self):
        """The first module doesn't need to reinforce 'prior' concepts."""
        plan = {
            "modules": [
                {"title_en": "M1", "concepts": ["intro"], "card_types": {"knowledge": 10, "quiz": 0}},
                {"title_en": "M2", "concepts": ["next"], "card_types": {"knowledge": 5, "quiz": 2}},
            ],
            "learning_objectives": ["Learn intro", "Learn next"],
        }
        violations = check_retrieval_practice(plan)
        self.assertEqual(len(violations), 0)


class SpacedPracticeTest(TestCase):
    """Rule 2: At least one concept must be revisited in a later module."""

    def test_blocks_no_revisitation(self):
        """No concept overlap between modules is blocked."""
        plan = {
            "modules": [
                {"title_en": "M1", "concepts": ["variables", "types"]},
                {"title_en": "M2", "concepts": ["functions", "scope"]},
                {"title_en": "M3", "concepts": ["classes", "inheritance"]},
            ],
            "learning_objectives": [],
        }
        violations = check_spaced_practice(plan)
        self.assertEqual(len(violations), 1)
        self.assertEqual(violations[0].rule, "spaced_practice")
        self.assertIn("revisit", violations[0].detail.lower())

    def test_passes_with_revisitation(self):
        """A concept from module 1 appearing in module 3 passes."""
        plan = {
            "modules": [
                {"title_en": "M1", "concepts": ["variables", "types"]},
                {"title_en": "M2", "concepts": ["functions", "scope"]},
                {"title_en": "M3", "concepts": ["classes", "variables"]},
            ],
            "learning_objectives": [],
        }
        violations = check_spaced_practice(plan)
        self.assertEqual(len(violations), 0)

    def test_single_module_exempt(self):
        """A plan with only one module is exempt."""
        plan = {
            "modules": [
                {"title_en": "M1", "concepts": ["everything"]},
            ],
            "learning_objectives": [],
        }
        violations = check_spaced_practice(plan)
        self.assertEqual(len(violations), 0)


class FeedbackGuardrailTest(TestCase):
    """Rule 3: Reject purely person-directed praise/criticism."""

    def test_blocks_pure_praise(self):
        """'You're so smart!' with no task reference is blocked."""
        violations = check_feedback_guardrail("You're so smart! Great job!")
        self.assertEqual(len(violations), 1)
        self.assertEqual(violations[0].rule, "feedback_guardrail")
        self.assertIn("person-directed", violations[0].detail)

    def test_blocks_pure_criticism(self):
        """'You're wrong' with no guidance is blocked."""
        violations = check_feedback_guardrail("You're wrong. You are terrible at this.")
        self.assertEqual(len(violations), 1)

    def test_blocks_arabic_praise_without_task(self):
        violations = check_feedback_guardrail("أحسنت! أنت ذكي جداً!")
        self.assertEqual(len(violations), 1)

    def test_passes_task_focused_praise(self):
        """Praise with specific task reference passes."""
        text = "Great job! Your solution handles the edge case correctly because you checked for null."
        violations = check_feedback_guardrail(text)
        self.assertEqual(len(violations), 0)

    def test_passes_constructive_feedback(self):
        """Feedback with next-step guidance passes."""
        text = "You're wrong here. Try checking the loop boundary — consider what happens when i equals 0."
        violations = check_feedback_guardrail(text)
        self.assertEqual(len(violations), 0)

    def test_passes_neutral_content(self):
        """Normal educational content with no praise/criticism passes."""
        text = "Functions in Python are defined using the def keyword. They accept parameters and return values."
        violations = check_feedback_guardrail(text)
        self.assertEqual(len(violations), 0)


class BackwardDesignTest(TestCase):
    """Rule 4: Assessment items must map to stated learning objectives."""

    def test_blocks_quiz_without_objectives(self):
        """Quiz cards exist but no learning objectives defined."""
        plan = {
            "modules": [
                {"title_en": "M1", "concepts": ["python"], "card_types": {"knowledge": 5, "quiz": 3}},
            ],
            "learning_objectives": [],
        }
        violations = check_backward_design(plan)
        self.assertEqual(len(violations), 1)
        self.assertEqual(violations[0].rule, "backward_design")
        self.assertIn("no learning objectives", violations[0].detail)

    def test_blocks_unlinked_assessment(self):
        """Module's quiz concepts don't trace to any objective."""
        plan = {
            "modules": [
                {
                    "title_en": "Module 1: Basics",
                    "concepts": ["python basics", "variables"],
                    "card_types": {"knowledge": 5, "quiz": 2},
                },
                {
                    "title_en": "Module 2: Cooking",
                    "concepts": ["recipes", "ingredients"],
                    "card_types": {"knowledge": 5, "quiz": 3},
                },
            ],
            "learning_objectives": [
                "Understand Python programming fundamentals",
                "Write basic Python scripts using variables",
            ],
        }
        violations = check_backward_design(plan)
        self.assertEqual(len(violations), 1)
        self.assertIn("Module 2", violations[0].detail)
        self.assertIn("don't trace", violations[0].detail)

    def test_passes_linked_assessment(self):
        """All quiz modules trace to objectives."""
        plan = {
            "modules": [
                {
                    "title_en": "Module 1: Variables",
                    "concepts": ["variables", "data types"],
                    "card_types": {"knowledge": 5, "quiz": 2},
                },
                {
                    "title_en": "Module 2: Functions",
                    "concepts": ["functions", "parameters"],
                    "card_types": {"knowledge": 5, "quiz": 2},
                },
            ],
            "learning_objectives": [
                "Understand variables and data types in Python",
                "Write functions with parameters and return values",
            ],
        }
        violations = check_backward_design(plan)
        self.assertEqual(len(violations), 0)

    def test_modules_without_quiz_exempt(self):
        """A module with no quiz cards isn't checked for objective mapping."""
        plan = {
            "modules": [
                {
                    "title_en": "Module 1: Introduction",
                    "concepts": ["overview", "history"],
                    "card_types": {"knowledge": 8, "quiz": 0},
                },
            ],
            "learning_objectives": [
                "Build advanced applications",
            ],
        }
        violations = check_backward_design(plan)
        self.assertEqual(len(violations), 0)


class CompositeValidationTest(TestCase):
    """Test the composite validate_methodology_rules function."""

    def test_multiple_violations_reported(self):
        plan = {
            "modules": [
                {"title_en": "M1", "concepts": ["intro"], "card_types": {"knowledge": 10, "quiz": 3}},
                {"title_en": "M2", "concepts": ["unrelated"], "card_types": {"knowledge": 10, "quiz": 0}},
            ],
            "learning_objectives": [],
        }
        result = validate_methodology_rules(
            plan,
            feedback_texts=["You're so smart! Great job!"],
        )
        self.assertFalse(result.passed)
        rules_violated = set(v.rule for v in result.violations)
        self.assertIn("retrieval_practice", rules_violated)
        self.assertIn("spaced_practice", rules_violated)
        self.assertIn("backward_design", rules_violated)
        self.assertIn("feedback_guardrail", rules_violated)

    def test_clean_plan_passes(self):
        plan = {
            "modules": [
                {"title_en": "M1", "concepts": ["variables", "types"], "card_types": {"knowledge": 5, "quiz": 2}},
                {"title_en": "M2", "concepts": ["functions", "variables"], "card_types": {"knowledge": 5, "quiz": 2}},
            ],
            "learning_objectives": [
                "Understand variables and types",
                "Write functions effectively",
            ],
        }
        result = validate_methodology_rules(plan)
        self.assertTrue(result.passed)
        self.assertEqual(len(result.violations), 0)

    def test_serialization(self):
        plan = {
            "modules": [
                {"title_en": "M1", "concepts": ["a"], "card_types": {"knowledge": 5, "quiz": 0}},
                {"title_en": "M2", "concepts": ["b"], "card_types": {"knowledge": 5, "quiz": 0}},
            ],
            "learning_objectives": [],
        }
        result = validate_methodology_rules(plan)
        d = methodology_result_to_dict(result)
        self.assertIn("passed", d)
        self.assertIn("violations", d)
        self.assertIsInstance(d["violations"], list)
