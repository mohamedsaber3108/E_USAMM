"""
Phase 2.2 blocking test: Terminology Resolution stage.

Verifies:
1. Resolved terms from glossary appear in the prompt block.
2. The prompt block uses MANDATORY language for glossary terms.
3. Unresolved terms are listed separately with flexible instructions.
"""

import os
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.base")

import django
django.setup()

from django.test import TestCase

from services.terminology_resolver import (
    resolve_terms_for_plan,
    _extract_concepts,
    _build_prompt_block,
)


class ConceptExtractionTest(TestCase):
    """Test _extract_concepts pulls from modules and topic."""

    def test_extracts_from_modules(self):
        plan = {
            "topic": "Machine Learning",
            "modules": [
                {
                    "title_en": "Module 1: Neural Networks",
                    "concepts": ["backpropagation", "activation functions"],
                },
                {
                    "title_en": "Module 2: Decision Trees",
                    "concepts": ["entropy", "information gain"],
                },
            ],
        }
        concepts = _extract_concepts(plan)
        self.assertIn("backpropagation", concepts)
        self.assertIn("activation functions", concepts)
        self.assertIn("entropy", concepts)
        self.assertIn("Machine Learning", concepts)
        self.assertIn("Neural Networks", concepts)
        self.assertIn("Decision Trees", concepts)


class PromptBlockBuildTest(TestCase):
    """Test _build_prompt_block creates correct controlled vocabulary format."""

    def test_glossary_terms_marked_mandatory(self):
        terms = [
            {"term_en": "Communication", "rendered_ar": "تواصل", "render_mode": "arabic_native", "found_in_glossary": True},
            {"term_en": "Innovation", "rendered_ar": "ابتكار", "render_mode": "arabic_native", "found_in_glossary": True},
        ]
        block = _build_prompt_block(terms)
        self.assertIn("CONTROLLED BILINGUAL VOCABULARY", block)
        self.assertIn("MUST use these exact Arabic renderings", block)
        self.assertIn("Communication → تواصل", block)
        self.assertIn("Innovation → ابتكار", block)
        self.assertIn("Mandatory terms", block)

    def test_unresolved_terms_separate(self):
        terms = [
            {"term_en": "AI", "rendered_ar": "AI", "render_mode": "english_technical", "found_in_glossary": True},
            {"term_en": "Transformers", "rendered_ar": "المحوّلات", "render_mode": "arabic_native", "found_in_glossary": False},
        ]
        block = _build_prompt_block(terms)
        self.assertIn("Additional concepts", block)
        self.assertIn("Transformers", block)
        self.assertIn("no glossary entry", block)

    def test_empty_terms_returns_empty(self):
        block = _build_prompt_block([])
        self.assertEqual(block, "")


class TermResolutionIntegrationTest(TestCase):
    """Integration test with glossary lookup."""

    def test_resolve_terms_returns_correct_structure(self):
        plan = {
            "topic": "Communication",
            "modules": [
                {
                    "title_en": "Module 1: Basics",
                    "concepts": ["Information Technology"],
                },
            ],
        }
        result = resolve_terms_for_plan(plan)
        self.assertIn("resolved_terms", result)
        self.assertIn("prompt_block", result)
        self.assertIn("stats", result)
        self.assertIn("total", result["stats"])
        self.assertIn("resolved", result["stats"])
        self.assertIn("unresolved", result["stats"])
        self.assertEqual(
            result["stats"]["total"],
            result["stats"]["resolved"] + result["stats"]["unresolved"],
        )
        self.assertIsInstance(result["prompt_block"], str)

    def test_seeded_term_resolves_from_glossary(self):
        """
        If 'Communication' is in the TranslationGlossary (seeded by Phase 1.1),
        it should resolve with found_in_glossary=True and use the glossary rendering.
        """
        from api.translation.models import TranslationGlossary
        term_exists = TranslationGlossary.objects.filter(
            term_en__iexact="communication"
        ).exists()
        if not term_exists:
            self.skipTest("UNESCO term 'Communication' not seeded — run seed_unesco_terms first")

        plan = {"topic": "Communication", "modules": []}
        result = resolve_terms_for_plan(plan)
        comm_terms = [t for t in result["resolved_terms"] if t["term_en"].lower() == "communication"]
        self.assertEqual(len(comm_terms), 1)
        self.assertTrue(comm_terms[0]["found_in_glossary"])
        self.assertIn("Communication", result["prompt_block"])
