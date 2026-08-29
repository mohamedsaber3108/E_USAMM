"""
MSA vs. Egyptian Dialect Register Policy (Phase 2.7) — BUILD NEW.

Adds a register parameter (msa / egyptian_colloquial) to AI-service calls
producing user-facing Arabic. Provides register-specific system prompt
instructions and few-shot tone examples.

Hardcoded policy:
  - MSA: course/lesson/assessment/certificate generation
  - Egyptian colloquial: coach/tutor responses, nudge text

Uses ArzEn corpus patterns (MIT-derivative license) as light few-shot
tone reference for Egyptian colloquial — not a full dialect-generation
model swap.

LEGAL NOTE: This module does NOT use CAMeL Tools or any GPL-2.0
components. Register enforcement is prompt-engineering only.
"""

from __future__ import annotations

from enum import Enum


class ArabicRegister(str, Enum):
    MSA = "msa"
    EGYPTIAN_COLLOQUIAL = "egyptian_colloquial"


# Context → register mapping (the policy)
REGISTER_POLICY = {
    "course_generation": ArabicRegister.MSA,
    "lesson_generation": ArabicRegister.MSA,
    "assessment_generation": ArabicRegister.MSA,
    "certificate_generation": ArabicRegister.MSA,
    "curriculum_planning": ArabicRegister.MSA,
    "coach_respond": ArabicRegister.EGYPTIAN_COLLOQUIAL,
    "tutor_respond": ArabicRegister.EGYPTIAN_COLLOQUIAL,
    "nudge_generation": ArabicRegister.EGYPTIAN_COLLOQUIAL,
}


# System prompt fragments per register
MSA_INSTRUCTION = (
    "When writing Arabic, use Modern Standard Arabic (الفصحى) exclusively. "
    "Maintain formal academic register appropriate for educational content. "
    "Use proper grammatical endings (إعراب), formal vocabulary, and structured "
    "sentences suitable for written educational material."
)

EGYPTIAN_COLLOQUIAL_INSTRUCTION = (
    "When writing Arabic, use friendly Egyptian Arabic (العامية المصرية) tone. "
    "Keep it conversational and approachable — like a knowledgeable friend helping "
    "a colleague, not a textbook. You may use common Egyptian expressions, "
    "informal conjugations, and colloquial phrasing. Technical terms stay in English "
    "or use their commonly-spoken Egyptian equivalents (not formal MSA synonyms "
    "nobody uses in conversation). Examples of the target tone:\n"
    "  - Instead of 'يجب عليك أن تنجز هذا' → 'لازم تخلص ده'\n"
    "  - Instead of 'هل تحتاج إلى مساعدة إضافية؟' → 'عايز مساعدة تاني؟'\n"
    "  - Instead of 'أنصحك بمراجعة' → 'شوف الدرس ده تاني'\n"
    "  - Keep encouragement warm: 'برافو عليك!' / 'كده تمام!' / 'يلا نكمل!'\n"
    "Do NOT use heavy slang or vulgar expressions. Keep it professional-casual, "
    "like a university TA speaking to students informally."
)


def get_register_instruction(context: str) -> str:
    """
    Get the appropriate Arabic register instruction for a given context.

    Args:
        context: One of the REGISTER_POLICY keys, or a custom context string.

    Returns:
        A system prompt fragment instructing the model on Arabic register.
    """
    register = REGISTER_POLICY.get(context, ArabicRegister.MSA)
    return get_instruction_for_register(register)


def get_instruction_for_register(register: ArabicRegister) -> str:
    """Get the system prompt fragment for a given register."""
    if register == ArabicRegister.EGYPTIAN_COLLOQUIAL:
        return EGYPTIAN_COLLOQUIAL_INSTRUCTION
    return MSA_INSTRUCTION


def get_register_for_context(context: str) -> ArabicRegister:
    """Look up the register for a given context. Defaults to MSA."""
    return REGISTER_POLICY.get(context, ArabicRegister.MSA)
