from django.test import TestCase
from unittest.mock import MagicMock
from api.simulations.views import SimulationSessionViewSet


class EndingSelectionTests(TestCase):
    """Tests for _select_ending and _ending_conditions_met logic."""

    def setUp(self):
        self.viewset = SimulationSessionViewSet()
        self.score_based_endings = [
            {
                "id": "excellent",
                "title": "Excellent",
                "conditions": {"min_score": 90},
                "grade": "A",
                "xp_multiplier": 1.5,
            },
            {
                "id": "good",
                "title": "Good",
                "conditions": {"min_score": 70},
                "grade": "B",
                "xp_multiplier": 1.2,
            },
            {
                "id": "needs_improvement",
                "title": "Needs Improvement",
                "conditions": {"min_score": 50},
                "grade": "C",
                "xp_multiplier": 1.0,
            },
            {
                "id": "failed",
                "title": "Failed",
                "conditions": {"min_score": 0},
                "grade": "D",
                "xp_multiplier": 0.5,
            },
        ]

    def _make_session(self, score, max_score=100, resources=None, hints=0, decisions=None):
        session = MagicMock()
        session.current_score = score
        session.template.max_score = max_score
        session.resources_state = resources or {}
        session.hints_used = hints
        session.decision_history = decisions or []
        return session

    def test_high_score_gets_excellent_ending(self):
        session = self._make_session(score=95)
        session.template.endings = self.score_based_endings

        result = self.viewset._select_ending(session)

        self.assertEqual(result['id'], 'excellent')
        self.assertEqual(result['grade'], 'A')

    def test_medium_score_gets_good_ending(self):
        session = self._make_session(score=75)
        session.template.endings = self.score_based_endings

        result = self.viewset._select_ending(session)

        self.assertEqual(result['id'], 'good')
        self.assertEqual(result['grade'], 'B')

    def test_low_score_gets_needs_improvement(self):
        session = self._make_session(score=55)
        session.template.endings = self.score_based_endings

        result = self.viewset._select_ending(session)

        self.assertEqual(result['id'], 'needs_improvement')
        self.assertEqual(result['grade'], 'C')

    def test_zero_score_gets_failed_ending(self):
        session = self._make_session(score=0)
        session.template.endings = self.score_based_endings

        result = self.viewset._select_ending(session)

        self.assertEqual(result['id'], 'failed')
        self.assertEqual(result['grade'], 'D')

    def test_boundary_score_matches_exact_threshold(self):
        session = self._make_session(score=70)
        session.template.endings = self.score_based_endings

        result = self.viewset._select_ending(session)

        self.assertEqual(result['id'], 'good')

    def test_decision_pattern_ending(self):
        endings = [
            {
                "id": "pivot_success",
                "title": "Successful Pivot",
                "conditions": {"decision_pattern": ["pivot", "research"]},
                "grade": "A",
                "xp_multiplier": 1.5,
            },
            {
                "id": "double_down",
                "title": "Double Down",
                "conditions": {"decision_pattern": ["stay"]},
                "grade": "B",
                "xp_multiplier": 1.0,
            },
            {
                "id": "shutdown",
                "title": "Shutdown",
                "conditions": {"default": True},
                "grade": "F",
                "xp_multiplier": 0.5,
            },
        ]

        # Player chose pivot + research → should get pivot_success
        decisions = [
            {"decision": {"action_id": "pivot"}, "phase_id": "p1", "score": 10},
            {"decision": {"action_id": "research"}, "phase_id": "p2", "score": 15},
        ]
        session = self._make_session(score=25, decisions=decisions)
        session.template.endings = endings

        result = self.viewset._select_ending(session)
        self.assertEqual(result['id'], 'pivot_success')

    def test_decision_pattern_no_match_falls_to_default(self):
        endings = [
            {
                "id": "pivot_success",
                "title": "Successful Pivot",
                "conditions": {"decision_pattern": ["pivot", "research"]},
                "grade": "A",
                "xp_multiplier": 1.5,
            },
            {
                "id": "shutdown",
                "title": "Shutdown",
                "conditions": {"default": True},
                "grade": "F",
                "xp_multiplier": 0.5,
            },
        ]

        # Player chose random actions that don't match any pattern
        decisions = [
            {"decision": {"action_id": "ignore"}, "phase_id": "p1", "score": 5},
        ]
        session = self._make_session(score=5, decisions=decisions)
        session.template.endings = endings

        result = self.viewset._select_ending(session)
        self.assertEqual(result['id'], 'shutdown')

    def test_resource_threshold_ending(self):
        endings = [
            {
                "id": "rich_ending",
                "title": "Budget Master",
                "conditions": {"min_score": 50, "min_resources": {"budget": 80}},
                "grade": "A",
                "xp_multiplier": 1.5,
            },
            {
                "id": "basic_ending",
                "title": "Average",
                "conditions": {"min_score": 50},
                "grade": "B",
                "xp_multiplier": 1.0,
            },
            {
                "id": "failed",
                "title": "Failed",
                "conditions": {"min_score": 0},
                "grade": "D",
                "xp_multiplier": 0.5,
            },
        ]

        # High score but low resources → misses rich_ending, gets basic
        session = self._make_session(score=60, resources={"budget": 30})
        session.template.endings = endings

        result = self.viewset._select_ending(session)
        self.assertEqual(result['id'], 'basic_ending')

        # High score AND high resources → gets rich_ending
        session2 = self._make_session(score=60, resources={"budget": 90})
        session2.template.endings = endings

        result2 = self.viewset._select_ending(session2)
        self.assertEqual(result2['id'], 'rich_ending')

    def test_max_hints_condition(self):
        endings = [
            {
                "id": "perfect",
                "title": "Perfect",
                "conditions": {"min_score": 80, "max_hints": 0},
                "grade": "A+",
                "xp_multiplier": 2.0,
            },
            {
                "id": "good",
                "title": "Good",
                "conditions": {"min_score": 80},
                "grade": "A",
                "xp_multiplier": 1.5,
            },
            {
                "id": "ok",
                "title": "OK",
                "conditions": {"min_score": 0},
                "grade": "C",
                "xp_multiplier": 1.0,
            },
        ]

        # Used hints → misses perfect, gets good
        session = self._make_session(score=85, hints=2)
        session.template.endings = endings

        result = self.viewset._select_ending(session)
        self.assertEqual(result['id'], 'good')

        # No hints → gets perfect
        session2 = self._make_session(score=85, hints=0)
        session2.template.endings = endings

        result2 = self.viewset._select_ending(session2)
        self.assertEqual(result2['id'], 'perfect')

    def test_empty_endings_returns_none(self):
        session = self._make_session(score=50)
        session.template.endings = []

        result = self.viewset._select_ending(session)
        self.assertIsNone(result)

    def test_no_conditions_always_matches(self):
        endings = [
            {"id": "only_ending", "title": "Only", "conditions": {}, "grade": "B", "xp_multiplier": 1.0},
        ]
        session = self._make_session(score=0)
        session.template.endings = endings

        result = self.viewset._select_ending(session)
        self.assertEqual(result['id'], 'only_ending')
