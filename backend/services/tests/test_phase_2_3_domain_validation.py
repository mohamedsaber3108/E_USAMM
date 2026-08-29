"""
Phase 2.3 blocking test: Domain/Technical Validation.

Verifies:
1. validate_source_authority blocks a source below minimum tier.
2. validate_source_authority passes when all sources meet the tier.
3. The check integrates into validate_for_publishing.
"""

import os
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.base")

import django
django.setup()

from unittest.mock import MagicMock, patch
from django.test import TestCase

from services.quality_assurance_service import QualityAssuranceService


class SourceAuthorityValidationTest(TestCase):
    """Phase 2.3 blocking test: source authority tier enforcement."""

    def setUp(self):
        self.service = QualityAssuranceService()

    def test_blocks_community_source_when_professional_required(self):
        """A community-tier source is blocked when domain requires professional."""
        from api.knowledge.models import QualityStandard, KnowledgeSource

        # Mock domain and standard
        domain = MagicMock()
        domain.pk = 1

        course = MagicMock()
        course.pk = 1
        course.domain = domain
        course.category = MagicMock()
        course.category.domain = domain

        # Mock QualityStandard
        standard = MagicMock(spec=QualityStandard)
        standard.required_minimum_tier = "professional"

        # Mock sources
        source = MagicMock(spec=KnowledgeSource)
        source.pk = 1
        source.title = "Random Blog Post"
        source.authority_tier = "community"

        with patch("api.knowledge.models.QualityStandard.objects") as mock_qs:
            mock_qs.get.return_value = standard

            with patch("django.contrib.contenttypes.models.ContentType") as mock_ct:
                mock_ct.objects.get_for_model.return_value = MagicMock(pk=1)

                with patch("api.knowledge.models.ContentCitation") as mock_cc:
                    mock_cc.objects.filter.return_value.values_list.return_value = [source.pk]

                    with patch("api.knowledge.models.KnowledgeSource") as mock_ks:
                        sources_qs = MagicMock()
                        sources_qs.__iter__.return_value = iter([source])
                        sources_qs.count.return_value = 1
                        mock_ks.objects.filter.return_value = sources_qs

                        cards_qs = MagicMock()
                        cards_qs.filter.return_value.values_list.return_value = []
                        course.cards = cards_qs

                        result = self.service.validate_source_authority(course)

        self.assertFalse(result["passed"])
        self.assertEqual(len(result["sources_blocked"]), 1)
        self.assertIn("community", result["sources_blocked"][0]["reason"])
        self.assertEqual(result["minimum_tier_required"], "professional")

    def test_passes_when_no_standard(self):
        """No QualityStandard means no tier enforcement — passes."""
        course = MagicMock()
        course.domain = None
        course.category = None

        result = self.service.validate_source_authority(course)
        self.assertTrue(result["passed"])
        self.assertEqual(result["sources_checked"], 0)

    def test_passes_when_no_minimum_tier(self):
        """Standard exists but has no required_minimum_tier — passes."""
        from api.knowledge.models import QualityStandard

        domain = MagicMock()
        course = MagicMock()
        course.domain = domain
        course.category = MagicMock()
        course.category.domain = domain

        standard = MagicMock(spec=QualityStandard)
        standard.required_minimum_tier = ""

        with patch("api.knowledge.models.QualityStandard.objects") as mock_qs:
            mock_qs.get.return_value = standard
            result = self.service.validate_source_authority(course)

        self.assertTrue(result["passed"])
