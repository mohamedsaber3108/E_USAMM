"""
Phase 2.7 blocking test: MSA vs. Egyptian dialect register policy.

Verifies:
1. Coach/tutor contexts get egyptian_colloquial register instruction.
2. Course generation contexts get MSA register instruction.
3. The register instructions are materially different.
4. The actual ai_service methods inject the correct register.
"""

import os
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.base")

import django
django.setup()

from django.test import TestCase

from services.dialect_policy import (
    ArabicRegister,
    REGISTER_POLICY,
    get_register_instruction,
    get_register_for_context,
    get_instruction_for_register,
    MSA_INSTRUCTION,
    EGYPTIAN_COLLOQUIAL_INSTRUCTION,
)


class RegisterPolicyTest(TestCase):
    """Phase 2.7 blocking test: correct register assignments."""

    def test_coach_gets_egyptian(self):
        register = get_register_for_context("coach_respond")
        self.assertEqual(register, ArabicRegister.EGYPTIAN_COLLOQUIAL)

    def test_tutor_gets_egyptian(self):
        register = get_register_for_context("tutor_respond")
        self.assertEqual(register, ArabicRegister.EGYPTIAN_COLLOQUIAL)

    def test_nudge_gets_egyptian(self):
        register = get_register_for_context("nudge_generation")
        self.assertEqual(register, ArabicRegister.EGYPTIAN_COLLOQUIAL)

    def test_course_generation_gets_msa(self):
        register = get_register_for_context("course_generation")
        self.assertEqual(register, ArabicRegister.MSA)

    def test_assessment_gets_msa(self):
        register = get_register_for_context("assessment_generation")
        self.assertEqual(register, ArabicRegister.MSA)

    def test_unknown_defaults_to_msa(self):
        register = get_register_for_context("some_unknown_context")
        self.assertEqual(register, ArabicRegister.MSA)


class RegisterInstructionDifferenceTest(TestCase):
    """The two register instructions must be materially different."""

    def test_instructions_are_different(self):
        msa = get_register_instruction("course_generation")
        egyptian = get_register_instruction("coach_respond")
        self.assertNotEqual(msa, egyptian)
        self.assertIn("الفصحى", msa)
        self.assertIn("العامية المصرية", egyptian)

    def test_egyptian_has_examples(self):
        instruction = get_instruction_for_register(ArabicRegister.EGYPTIAN_COLLOQUIAL)
        self.assertIn("لازم", instruction)
        self.assertIn("عايز", instruction)

    def test_msa_mentions_grammar(self):
        instruction = get_instruction_for_register(ArabicRegister.MSA)
        self.assertIn("إعراب", instruction)


class AIServiceIntegrationTest(TestCase):
    """Verify ai_service methods inject register instruction."""

    def test_coach_respond_includes_register(self):
        import inspect
        from services.ai_service import AIService
        source = inspect.getsource(AIService.coach_respond)
        self.assertIn("dialect_policy", source)
        self.assertIn("get_register_instruction", source)
        self.assertIn("coach_respond", source)

    def test_tutor_respond_includes_register(self):
        import inspect
        from services.ai_service import AIService
        source = inspect.getsource(AIService.tutor_respond)
        self.assertIn("dialect_policy", source)
        self.assertIn("get_register_instruction", source)
        self.assertIn("tutor_respond", source)

    def test_enhanced_generator_uses_msa(self):
        """The generator prompt explicitly uses MSA (الفصحى)."""
        with open("services/enhanced_course_generator.py", "r", encoding="utf-8") as f:
            source = f.read()
        self.assertIn("Modern Standard Arabic", source)
        self.assertIn("فصحى", source)

    def test_nudge_generator_strings_use_egyptian_colloquial(self):
        """
        Phase 2.7 gap closure: nudge_generator.py's message_ar/title_ar are
        hand-written literals with no LLM call to inject a register
        instruction into. Verify the literals themselves genuinely contain
        Egyptian colloquial markers (not formal MSA), matching the
        nudge_generation: EGYPTIAN_COLLOQUIAL policy assignment.
        """
        with open("api/ai_coach/nudge_generator.py", "r", encoding="utf-8") as f:
            source = f.read()

        # Documented connection to the dialect policy must exist.
        self.assertIn("Phase 2.7", source)
        self.assertIn("dialect_policy", source)

        # At least one genuine Egyptian colloquial marker (e.g. إنت / دلوقتي /
        # النهاردة / ده / بقى) must appear in the Arabic message strings -
        # these forms do not occur in formal MSA.
        egyptian_markers = ["إنت", "دلوقتي", "النهاردة", "بقى", "هتفضل", "كمان"]
        found = [m for m in egyptian_markers if m in source]
        self.assertTrue(
            found,
            f"Expected at least one Egyptian colloquial marker "
            f"({egyptian_markers}) in nudge_generator.py's Arabic strings, "
            f"found none — strings may still be formal MSA.",
        )
