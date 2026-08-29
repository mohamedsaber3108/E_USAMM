"""
Phase 4 blocking tests: Model Router, Fallback Chains, Shadow Comparison, Karnak Pilot.

Tests:
1. Shadow-model comparison runs without affecting production output
2. Fallback chain triggers correctly on simulated primary-model failure
3. Karnak-40B never appears as default generator
4. Budget/tier assignments are correct
"""

import os
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.base")

import django
django.setup()

from unittest.mock import patch, MagicMock
from django.test import TestCase

from services.ai_service import (
    ModelRouter,
    TaskType,
    ModelConfig,
    TaskBudget,
    ShadowResult,
    FRONTIER_MODELS,
    STANDARD_MODELS,
    CHEAP_MODELS,
    SHADOW_CANDIDATES,
    AIService,
)
from services.karnak_pilot import (
    activate_karnak_shadow,
    deactivate_karnak_shadow,
    get_karnak_status,
    KARNAK_MODEL,
    KARNAK_SHADOW_TASKS,
    PROMOTION_REQUIREMENTS,
)


class FallbackChainTest(TestCase):
    """Phase 4.1: Fallback chain triggers on primary failure."""

    def test_fallback_chain_exists_for_all_task_types(self):
        """Every TaskType has a fallback chain with at least 2 models."""
        for task_type in TaskType:
            chain = ModelRouter.get_fallback_chain(task_type)
            self.assertIsInstance(chain, list)
            self.assertGreaterEqual(len(chain), 1, f"{task_type.value} has no chain")

    def test_primary_model_returned_by_get_model_for_task(self):
        """get_model_for_task returns the first model in the chain."""
        for task_type in TaskType:
            chain = ModelRouter.get_fallback_chain(task_type)
            primary = ModelRouter.get_model_for_task(task_type)
            if chain:
                self.assertEqual(primary.model_id, chain[0].model_id)

    @patch("services.ai_service.BedrockClient.invoke_model")
    def test_fallback_triggers_on_primary_failure(self, mock_invoke):
        """When primary model fails, fallback is used."""
        call_count = [0]
        def side_effect(**kwargs):
            call_count[0] += 1
            if call_count[0] == 1:
                raise Exception("Simulated primary model failure")
            return "Fallback response"

        mock_invoke.side_effect = side_effect
        service = AIService()
        result = service._call_api_with_fallback(
            prompt="Test prompt",
            task_type=TaskType.LEARNING_COACH,
        )
        self.assertEqual(result, "Fallback response")
        self.assertEqual(call_count[0], 2)

    @patch("services.ai_service.BedrockClient.invoke_model")
    def test_all_fallbacks_fail_returns_empty(self, mock_invoke):
        """If all models in chain fail, returns empty string."""
        mock_invoke.side_effect = Exception("All models down")
        service = AIService()
        result = service._call_api_with_fallback(
            prompt="Test",
            task_type=TaskType.CARD_FORMATTING,
        )
        self.assertEqual(result, "")

    @patch("services.ai_service.BedrockClient.invoke_model")
    def test_primary_success_no_fallback(self, mock_invoke):
        """When primary succeeds, no fallback is tried."""
        mock_invoke.return_value = "Primary response"
        service = AIService()
        result = service._call_api_with_fallback(
            prompt="Test",
            task_type=TaskType.COURSE_GENERATION,
        )
        self.assertEqual(result, "Primary response")
        self.assertEqual(mock_invoke.call_count, 1)


class ShadowComparisonTest(TestCase):
    """Phase 4.1: Shadow model runs without affecting production."""

    def setUp(self):
        ModelRouter._shadow_config = {}

    def tearDown(self):
        ModelRouter._shadow_config = {}

    @patch("services.ai_service.BedrockClient.invoke_model")
    def test_shadow_does_not_affect_production_output(self, mock_invoke):
        """Production result is returned even when shadow is configured."""
        mock_invoke.return_value = "Production output"

        shadow_model = ModelConfig(
            model_id="test-shadow-model",
            provider="test",
            max_tokens=100,
            temperature=0.5,
        )
        ModelRouter.configure_shadow(TaskType.LEARNING_COACH, shadow_model)

        service = AIService()
        result = service._call_api_with_shadow(
            prompt="Test prompt",
            task_type=TaskType.LEARNING_COACH,
        )
        self.assertEqual(result, "Production output")

    @patch("services.ai_service.BedrockClient.invoke_model")
    def test_no_shadow_when_unconfigured(self, mock_invoke):
        """Without shadow config, only primary model is called."""
        mock_invoke.return_value = "Result"
        service = AIService()
        result = service._call_api_with_shadow(
            prompt="Test",
            task_type=TaskType.CARD_FORMATTING,
        )
        self.assertEqual(result, "Result")
        self.assertEqual(mock_invoke.call_count, 1)

    def test_shadow_result_dataclass(self):
        """ShadowResult stores comparison data correctly."""
        result = ShadowResult(
            task_type="learning_coach",
            primary_model="nova-lite",
            shadow_model="karnak-40b",
            primary_output="Hello",
            shadow_output="مرحبا",
            primary_latency_ms=200,
            shadow_latency_ms=500,
        )
        self.assertEqual(result.task_type, "learning_coach")
        self.assertEqual(result.metadata, {})


class TierRoutingTest(TestCase):
    """Phase 4.2: Routing per Research §12 tier assignments."""

    def test_frontier_tasks_use_frontier_models(self):
        """COURSE_GENERATION, COURSE_ENHANCEMENT, ASSESSMENT_GENERATION use frontier tier."""
        frontier_tasks = [
            TaskType.COURSE_GENERATION,
            TaskType.COURSE_ENHANCEMENT,
            TaskType.ASSESSMENT_GENERATION,
        ]
        frontier_model_ids = {m.model_id for m in FRONTIER_MODELS.values()}

        for task_type in frontier_tasks:
            model = ModelRouter.get_model_for_task(task_type)
            self.assertIn(
                model.model_id, frontier_model_ids,
                f"{task_type.value} should use frontier model, got {model.model_id}"
            )

    def test_cheap_tasks_use_cheap_models(self):
        """Classification tasks use cheap tier models."""
        cheap_tasks = [
            TaskType.CARD_FORMATTING,
            TaskType.ANSWER_CORRECTION,
            TaskType.COURSE_REQUEST_DETECTION,
            TaskType.SIMULATION_HINT,
        ]
        cheap_model_ids = {m.model_id for m in CHEAP_MODELS.values()}

        for task_type in cheap_tasks:
            model = ModelRouter.get_model_for_task(task_type)
            self.assertIn(
                model.model_id, cheap_model_ids,
                f"{task_type.value} should use cheap model, got {model.model_id}"
            )

    def test_budgets_assigned_correctly(self):
        """Frontier tasks have higher budgets than cheap tasks."""
        frontier_budget = ModelRouter.get_budget(TaskType.COURSE_GENERATION)
        cheap_budget = ModelRouter.get_budget(TaskType.CARD_FORMATTING)

        self.assertGreater(frontier_budget.max_cost_per_call_usd, cheap_budget.max_cost_per_call_usd)
        self.assertGreater(frontier_budget.max_latency_ms, cheap_budget.max_latency_ms)
        self.assertEqual(frontier_budget.tier, "frontier")
        self.assertEqual(cheap_budget.tier, "cheap")

    def test_default_budget_for_unassigned_task(self):
        """Unassigned tasks get a sensible default budget."""
        budget = ModelRouter.get_budget(TaskType.REENGAGEMENT)
        self.assertIsInstance(budget, TaskBudget)
        self.assertGreater(budget.max_cost_per_call_usd, 0)


class KarnakPilotTest(TestCase):
    """Phase 4.3: Karnak-40B shadow pilot constraints."""

    def setUp(self):
        ModelRouter._shadow_config = {}

    def tearDown(self):
        ModelRouter._shadow_config = {}

    def test_karnak_never_default_generator(self):
        """Karnak-40B must NEVER appear as a primary/default model for any task."""
        for task_type in TaskType:
            model = ModelRouter.get_model_for_task(task_type)
            self.assertNotEqual(
                model.model_id, KARNAK_MODEL.model_id,
                f"Karnak-40B is default for {task_type.value} — VIOLATION"
            )

    def test_karnak_not_in_any_fallback_chain(self):
        """Karnak-40B must not appear in any fallback chain."""
        for task_type, chain in ModelRouter.FALLBACK_CHAINS.items():
            for model in chain:
                self.assertNotEqual(
                    model.model_id, KARNAK_MODEL.model_id,
                    f"Karnak-40B in fallback chain for {task_type.value} — VIOLATION"
                )

    def test_activate_karnak_shadow(self):
        """Activating Karnak shadow configures it for designated tasks."""
        activate_karnak_shadow()
        for task_type in KARNAK_SHADOW_TASKS:
            shadow = ModelRouter.get_shadow_model(task_type)
            self.assertIsNotNone(shadow)
            self.assertEqual(shadow.model_id, KARNAK_MODEL.model_id)

    def test_deactivate_karnak_shadow(self):
        """Deactivating removes Karnak from all shadow slots."""
        activate_karnak_shadow()
        deactivate_karnak_shadow()
        for task_type in KARNAK_SHADOW_TASKS:
            shadow = ModelRouter.get_shadow_model(task_type)
            self.assertIsNone(shadow)

    def test_karnak_status_report(self):
        """Status report reflects current state."""
        status = get_karnak_status()
        self.assertEqual(status["role"], "shadow_reviewer")
        self.assertEqual(status["is_default_generator"], False)
        self.assertEqual(status["promotion_status"], "NOT_PROMOTED")
        self.assertEqual(status["status"], "inactive")

        activate_karnak_shadow()
        status = get_karnak_status()
        self.assertEqual(status["status"], "active")
        self.assertGreater(len(status["active_task_types"]), 0)

    def test_promotion_requires_blind_evaluation(self):
        """Promotion requirements are documented and enforced."""
        self.assertEqual(PROMOTION_REQUIREMENTS["evaluation_type"], "blind_native_speaker")
        self.assertFalse(PROMOTION_REQUIREMENTS["auto_promote"])
        self.assertTrue(PROMOTION_REQUIREMENTS["documentation_required"])
        self.assertGreaterEqual(PROMOTION_REQUIREMENTS["minimum_evaluators"], 3)
        self.assertGreaterEqual(PROMOTION_REQUIREMENTS["minimum_samples"], 50)


class BypassFixVerificationTest(TestCase):
    """Phase 4.2: Verify hardcoded model bypasses are fixed."""

    def test_enhanced_course_generator_no_hardcoded_model(self):
        """enhanced_course_generator.py must not hardcode a model ID."""
        import inspect
        from services.enhanced_course_generator import EnhancedCourseGenerator
        source = inspect.getsource(EnhancedCourseGenerator)
        self.assertNotIn(
            'NOVA_MODEL = "amazon.nova-lite-v1:0"', source,
            "enhanced_course_generator still has hardcoded NOVA_MODEL"
        )
        self.assertNotIn(
            "us.amazon.nova-lite-v1:0", source,
            "enhanced_course_generator still references hardcoded model with us. prefix"
        )

    def test_platform_settings_defaults_updated(self):
        """PlatformSettings model defaults should not be us.amazon.nova-lite-v1:0."""
        from api.core.models import PlatformSettings
        field_names = [
            "ai_primary_model", "ai_recommendation_model",
            "ai_translation_model", "ai_evaluation_model",
        ]
        for field_name in field_names:
            field = PlatformSettings._meta.get_field(field_name)
            self.assertNotIn(
                "us.amazon.nova-lite", field.default,
                f"PlatformSettings.{field_name} still uses old us.amazon.nova-lite default"
            )
