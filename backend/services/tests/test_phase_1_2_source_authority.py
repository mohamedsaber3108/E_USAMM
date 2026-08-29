"""
Phase 1.2 blocking tests: Source Authority REFACTOR.

Verifies:
1. Existing credibility scores (1-5 integer) are unaffected by new fields.
2. QualityStandard configs still work without new optional fields.
3. SourceScoreModifier produces an auditable, explainable score.
"""

import os
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.base")

import django
django.setup()

from datetime import date, timedelta
from unittest.mock import MagicMock

from django.test import TestCase

from services.source_authority_service import (
    compute_authority_score,
    compute_evidence_weighted_score,
    BASE_SCORES,
    DECAY_RATES,
)


class ExistingCredibilityUnaffectedTest(TestCase):
    """Phase 1.2 blocking test #1: existing credibility field untouched."""

    def test_credibility_field_still_works(self):
        from api.knowledge.models import KnowledgeSource
        field = KnowledgeSource._meta.get_field("credibility")
        self.assertIn("Integer", field.get_internal_type())

    def test_new_fields_are_optional(self):
        from api.knowledge.models import KnowledgeSource
        tier_field = KnowledgeSource._meta.get_field("authority_tier")
        decay_field = KnowledgeSource._meta.get_field("recency_decay_domain")
        self.assertTrue(tier_field.blank)
        self.assertEqual(tier_field.default, "")
        self.assertTrue(decay_field.blank)
        self.assertEqual(decay_field.default, "")

    def test_quality_standard_new_fields_optional(self):
        from api.knowledge.models import QualityStandard
        tier_field = QualityStandard._meta.get_field("required_minimum_tier")
        rate_field = QualityStandard._meta.get_field("recency_penalty_rate")
        profile_field = QualityStandard._meta.get_field("domain_evidence_profile")
        self.assertTrue(tier_field.blank)
        self.assertTrue(rate_field.null)
        self.assertIsNotNone(profile_field.default)


class AuditableScoreTest(TestCase):
    """Phase 1.2 blocking test #2: auditable, explainable score output."""

    def _mock_source(self, tier="professional", decay="moderate", pub_date=None):
        source = MagicMock()
        source.authority_tier = tier
        source.recency_decay_domain = decay
        source.publication_date = pub_date
        return source

    def test_base_score_from_tier(self):
        for tier, expected in BASE_SCORES.items():
            source = self._mock_source(tier=tier)
            result = compute_authority_score(source)
            self.assertEqual(result["base_score"], expected)

    def test_corroboration_bonus(self):
        source = self._mock_source()
        result = compute_authority_score(source, corroborating_source_count=3)
        modifier_types = [m["type"] for m in result["modifiers"]]
        self.assertIn("corroboration_bonus", modifier_types)
        bonus = next(m for m in result["modifiers"] if m["type"] == "corroboration_bonus")
        self.assertEqual(bonus["value"], 15)

    def test_conflict_of_interest_penalty(self):
        source = self._mock_source()
        result = compute_authority_score(source, is_conflict_of_interest=True)
        modifier_types = [m["type"] for m in result["modifiers"]]
        self.assertIn("conflict_of_interest_penalty", modifier_types)
        penalty = next(m for m in result["modifiers"] if m["type"] == "conflict_of_interest_penalty")
        self.assertEqual(penalty["value"], -20)

    def test_practitioner_validation_bonus(self):
        source = self._mock_source()
        result = compute_authority_score(source, is_practitioner_validated=True)
        modifier_types = [m["type"] for m in result["modifiers"]]
        self.assertIn("practitioner_validation_bonus", modifier_types)

    def test_recency_penalty(self):
        old_date = date.today() - timedelta(days=5 * 365)
        source = self._mock_source(decay="fast", pub_date=old_date)
        result = compute_authority_score(source)
        modifier_types = [m["type"] for m in result["modifiers"]]
        self.assertIn("recency_penalty", modifier_types)
        penalty = next(m for m in result["modifiers"] if m["type"] == "recency_penalty")
        self.assertLess(penalty["value"], 0)

    def test_explanation_is_human_readable(self):
        source = self._mock_source(tier="official")
        result = compute_authority_score(
            source,
            corroborating_source_count=2,
            is_practitioner_validated=True,
        )
        self.assertIn("Base: 90", result["explanation"])
        self.assertIn("Final:", result["explanation"])
        self.assertIsInstance(result["explanation"], str)
        self.assertGreater(len(result["explanation"]), 20)

    def test_score_clamped_0_100(self):
        source = self._mock_source(tier="community")
        result = compute_authority_score(source, is_conflict_of_interest=True)
        self.assertGreaterEqual(result["final_score"], 0)
        self.assertLessEqual(result["final_score"], 100)

    def test_minimum_tier_enforcement(self):
        source = self._mock_source(tier="community")
        standard = MagicMock()
        standard.required_minimum_tier = "professional"
        standard.recency_penalty_rate = None
        result = compute_authority_score(source, domain_standard=standard)
        self.assertFalse(result["meets_minimum_tier"])

    def test_minimum_tier_passes_when_met(self):
        source = self._mock_source(tier="official")
        standard = MagicMock()
        standard.required_minimum_tier = "professional"
        standard.recency_penalty_rate = None
        result = compute_authority_score(source, domain_standard=standard)
        self.assertTrue(result["meets_minimum_tier"])


class EvidenceWeightedScoreTest(TestCase):
    """Phase 1.2 blocking test #3: CEBMa four-evidence-sources aggregation."""

    def test_weighted_aggregation(self):
        scores = [
            {"final_score": 80, "evidence_type": "literature"},
            {"final_score": 60, "evidence_type": "organizational_data"},
            {"final_score": 70, "evidence_type": "practitioner_judgment"},
            {"final_score": 50, "evidence_type": "stakeholder_values"},
        ]
        result = compute_evidence_weighted_score(scores)
        self.assertIn("aggregate_score", result)
        self.assertIn("breakdown", result)
        self.assertGreater(result["aggregate_score"], 0)
        for et in ["literature", "organizational_data", "practitioner_judgment", "stakeholder_values"]:
            self.assertIn(et, result["breakdown"])

    def test_custom_domain_profile(self):
        scores = [
            {"final_score": 90, "evidence_type": "literature"},
            {"final_score": 40, "evidence_type": "stakeholder_values"},
        ]
        standard = MagicMock()
        standard.domain_evidence_profile = {
            "literature": 0.70,
            "organizational_data": 0.10,
            "practitioner_judgment": 0.10,
            "stakeholder_values": 0.10,
        }
        result = compute_evidence_weighted_score(scores, domain_standard=standard)
        self.assertGreater(result["aggregate_score"], 70)
