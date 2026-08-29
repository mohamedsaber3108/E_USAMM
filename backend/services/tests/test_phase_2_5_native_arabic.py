"""
Phase 2.5 blocking test: Native Arabic Generation REFACTOR.

Verifies:
1. The prompt template no longer frames Arabic as "translation".
2. The prompt explicitly instructs native MSA composition.
3. translation/engine.py is preserved with its different purpose documented.
"""

import os
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.base")

import django
django.setup()

import os
import re
from pathlib import Path
from django.test import TestCase


def _read_generator_source():
    path = Path(__file__).resolve().parents[1] / "enhanced_course_generator.py"
    return path.read_text(encoding="utf-8")


class PromptNoTranslationFramingTest(TestCase):
    """Phase 2.5 blocking test: prompt must not frame Arabic as translation."""

    def setUp(self):
        self.source = _read_generator_source()

    def test_system_prompt_native_composition(self):
        self.assertIn("NATIVE BILINGUAL COMPOSITION", self.source)
        self.assertNotIn("accurate translation", self.source)

    def test_json_template_title_ar_not_translation(self):
        self.assertNotIn('"عنوان الدورة بالعربية (accurate translation)"', self.source)
        self.assertIn("أصلي", self.source)

    def test_quality_requirements_native_framing(self):
        quality_match = re.search(
            r"Arabic MUST be originally composed.*NOT translated from English",
            self.source,
        )
        self.assertIsNotNone(quality_match)

    def test_arabic_composition_rules_present(self):
        self.assertIn("ARABIC COMPOSITION RULES", self.source)

    def test_bilingual_composition_rule_present(self):
        self.assertIn("BILINGUAL COMPOSITION RULE", self.source)


class TranslationEnginePreservedTest(TestCase):
    """Phase 2.5 blocking test: translation/engine.py preserved for legacy backfill."""

    def test_engine_file_exists(self):
        import api.translation.engine as engine_module
        self.assertIsNotNone(engine_module)

    def test_engine_has_preservation_note(self):
        import api.translation.engine as engine_module
        docstring = engine_module.__doc__
        self.assertIn("PRESERVATION NOTE", docstring)
        self.assertIn("legacy", docstring.lower())
        self.assertIn("backfill", docstring.lower())

    def test_engine_documents_split(self):
        """Engine doc explicitly distinguishes itself from native-generation path."""
        import api.translation.engine as engine_module
        docstring = engine_module.__doc__
        self.assertIn("enhanced_course_generator", docstring)
        self.assertIn("NOT translation", docstring)
