"""
Phase 2.1 blocking test: Curriculum Planning stage.

Verifies:
1. A complex topic produces a computed card count > 35 (scope demands it).
2. The fallback plan produces a valid plan with rationale.
3. The 35-card floor is enforced when scope would otherwise be too small.
"""

import os
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.base")

import django
django.setup()

from django.test import TestCase

from services.curriculum_planner import (
    plan_curriculum,
    plan_to_dict,
    _fallback_plan,
    _adjust_to_floor,
    CurriculumPlan,
    ModulePlan,
    MINIMUM_CARDS,
)


class FallbackPlanTest(TestCase):
    """Phase 2.1 blocking test: deterministic fallback produces valid output."""

    def test_advanced_topic_exceeds_35(self):
        """A real generation run for advanced difficulty legitimately exceeds 35."""
        plan = _fallback_plan(
            topic="Full-Stack Web Development with React and Django",
            description="Comprehensive course covering frontend, backend, APIs, deployment",
            audience="professional developers",
            difficulty="advanced",
            objectives=[
                "Build production React applications",
                "Design RESTful APIs with Django REST Framework",
                "Implement authentication and authorization",
                "Deploy to cloud infrastructure",
                "Write comprehensive test suites",
            ],
        )
        self.assertGreater(plan.computed_card_count, 35)
        self.assertEqual(plan.computed_card_count, 50)
        self.assertIn("advanced", plan.rationale)

    def test_intermediate_exceeds_35(self):
        plan = _fallback_plan(
            topic="Data Structures and Algorithms",
            description="",
            audience="CS students",
            difficulty="intermediate",
            objectives=None,
        )
        self.assertGreater(plan.computed_card_count, 35)
        self.assertEqual(plan.computed_card_count, 42)

    def test_beginner_meets_floor_exactly(self):
        plan = _fallback_plan(
            topic="Introduction to Python",
            description="",
            audience="beginners",
            difficulty="beginner",
            objectives=None,
        )
        self.assertGreaterEqual(plan.computed_card_count, 35)

    def test_plan_has_rationale(self):
        plan = _fallback_plan("Test", "", "all", "intermediate", None)
        self.assertIsInstance(plan.rationale, str)
        self.assertGreater(len(plan.rationale), 10)


class FloorEnforcementTest(TestCase):
    """Verify _adjust_to_floor scales up below-floor plans."""

    def test_below_floor_adjusted_up(self):
        modules = [
            ModulePlan(
                title_en="Module 1",
                title_ar="الوحدة ١",
                concepts=["a", "b"],
                card_types={"knowledge": 5, "quiz": 3, "action": 2},
            ),
            ModulePlan(
                title_en="Module 2",
                title_ar="الوحدة ٢",
                concepts=["c", "d"],
                card_types={"knowledge": 5, "quiz": 3, "action": 2},
            ),
        ]
        plan = CurriculumPlan(
            topic="Small Topic",
            audience="general",
            difficulty="beginner",
            modules=modules,
        )
        plan.computed_card_count = sum(m.card_count for m in modules)
        self.assertLess(plan.computed_card_count, MINIMUM_CARDS)

        adjusted = _adjust_to_floor(plan)
        self.assertGreaterEqual(adjusted.computed_card_count, MINIMUM_CARDS)
        self.assertIn("floor", adjusted.rationale)


class PlanSerializationTest(TestCase):
    """Verify plan_to_dict produces valid structure for prompt injection."""

    def test_serialization_round_trip(self):
        plan = _fallback_plan("Machine Learning", "", "data scientists", "advanced", None)
        d = plan_to_dict(plan)
        self.assertIn("topic", d)
        self.assertIn("modules", d)
        self.assertIn("computed_card_count", d)
        self.assertIn("rationale", d)
        self.assertIsInstance(d["modules"], list)
        self.assertGreater(len(d["modules"]), 0)
        for m in d["modules"]:
            self.assertIn("title_en", m)
            self.assertIn("title_ar", m)
            self.assertIn("concepts", m)
            self.assertIn("card_types", m)
            self.assertIn("card_count", m)
