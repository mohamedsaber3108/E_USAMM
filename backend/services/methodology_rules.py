"""
Educational Methodology Rules (Phase 3) — Mandatory enforcement.

Per CONTENT_KNOWLEDGE_RESEARCH_ROUND2.md §7, ONLY these 4 rules are
mandatory pipeline checks. Everything else (Bloom's, cognitive load,
active learning, worked examples, mastery learning, UDL, deliberate
practice, transfer) stays as structural defaults or optional strategies —
the evidence does not support hard-blocking on them.

Rules:
1. Retrieval practice — quiz card reinforcing a PRIOR concept per module
2. Spaced practice — existence-check that earlier concepts revisit later
3. Feedback guardrail — reject person-directed praise/criticism without task focus
4. Backward design — objectives map to assessment items
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from typing import Optional

logger = logging.getLogger(__name__)


@dataclass
class RuleViolation:
    rule: str  # "retrieval_practice", "spaced_practice", "feedback_guardrail", "backward_design"
    severity: str  # "block"
    location: str
    detail: str


@dataclass
class MethodologyResult:
    passed: bool = True
    violations: list[RuleViolation] = field(default_factory=list)

    def __post_init__(self):
        self.passed = len(self.violations) == 0


# --- Rule 1: Retrieval Practice ---

def check_retrieval_practice(plan_dict: dict) -> list[RuleViolation]:
    """
    Every module's card sequence must include at least one quiz card
    reinforcing a PRIOR concept (not only testing the current module's
    new material).

    Checked structurally against the curriculum plan: each module after
    the first must have at least one quiz/knowledge-check card.
    """
    violations = []
    modules = plan_dict.get("modules", [])

    if len(modules) <= 1:
        return []

    for i, module in enumerate(modules[1:], start=2):
        card_types = module.get("card_types", {})
        quiz_count = card_types.get("quiz", 0)
        if quiz_count < 1:
            violations.append(RuleViolation(
                rule="retrieval_practice",
                severity="block",
                location=f"module_{i}",
                detail=(
                    f"Module {i} ('{module.get('title_en', '')}') has no quiz cards. "
                    f"Every module after the first must include at least one "
                    f"knowledge-check/quiz card reinforcing a prior concept."
                ),
            ))

    return violations


def check_retrieval_practice_cards(cards: list[dict]) -> list[RuleViolation]:
    """
    Card-level check: in a sequence of cards, verify that quiz cards
    exist after the first knowledge segment. Each lesson group (every
    ~10 cards) should have at least one quiz card.
    """
    violations = []

    if len(cards) < 5:
        return []

    segment_size = 10
    segments = [cards[i:i + segment_size] for i in range(0, len(cards), segment_size)]

    for seg_idx, segment in enumerate(segments[1:], start=2):
        has_quiz = any(
            c.get("card_type") in ("quiz", "knowledge_check")
            for c in segment
        )
        if not has_quiz:
            violations.append(RuleViolation(
                rule="retrieval_practice",
                severity="block",
                location=f"segment_{seg_idx}",
                detail=f"Card segment {seg_idx} (cards {(seg_idx-1)*segment_size+1}-{seg_idx*segment_size}) has no quiz card reinforcing prior material.",
            ))

    return violations


# --- Rule 2: Spaced Practice ---

def check_spaced_practice(plan_dict: dict) -> list[RuleViolation]:
    """
    Existence-check: at least one concept from an earlier module must
    appear again in a later module's concept list. No hardcoded interval —
    just verify that SOME revisitation exists.
    """
    violations = []
    modules = plan_dict.get("modules", [])

    if len(modules) <= 1:
        return []

    earlier_concepts = set()
    found_revisit = False

    for i, module in enumerate(modules):
        concepts = set(c.lower() for c in module.get("concepts", []))
        if i > 0 and concepts & earlier_concepts:
            found_revisit = True
            break
        earlier_concepts.update(concepts)

    if not found_revisit:
        violations.append(RuleViolation(
            rule="spaced_practice",
            severity="block",
            location="curriculum_plan",
            detail=(
                "No concept from an earlier module is revisited in a later module. "
                "The curriculum plan must include at least one instance of spaced "
                "repetition — a concept introduced earlier that reappears later."
            ),
        ))

    return violations


# --- Rule 3: Feedback Guardrail ---

# Patterns indicating person-directed praise/criticism without task focus
PERSON_DIRECTED_PATTERNS = [
    r"\byou'?re\s+(so\s+)?(smart|brilliant|clever|dumb|stupid|wrong|right)\b",
    r"\byou\s+(are|were)\s+(amazing|terrible|great|bad|wrong)\b",
    r"\b(great|good|excellent)\s+job\b",
    r"\bwell\s+done\b",
    r"\byou'?re\s+a\s+(genius|natural|star)\b",
    r"\bأنت\s+(ذكي|غبي|رائع|ممتاز)\b",
    r"\bبرافو\s+عليك\b",
    r"\bأحسنت\b",
]

# Task-focused indicators that make praise acceptable
TASK_FOCUSED_INDICATORS = [
    r"\bbecause\b",
    r"\bspecifically\b",
    r"\byour\s+(answer|solution|approach|code|work|analysis)\b",
    r"\bthe\s+(way|method|approach)\s+you\b",
    r"\bnext\s+(step|time|try)\b",
    r"\btry\b",
    r"\bconsider\b",
    r"\bلأن\b",
    r"\bإجابتك\b",
    r"\bحلك\b",
    r"\bجرب\b",
]


def check_feedback_guardrail(text: str) -> list[RuleViolation]:
    """
    Reject feedback/discussion text that is PURELY person-directed
    praise/criticism without task-focused content.

    A text is flagged only if it:
    - Contains person-directed praise/criticism patterns
    - AND does NOT contain any task-focused indicators

    This prevents "You're so smart!" without context, while allowing
    "Great approach — your solution handles edge cases well."
    """
    violations = []

    if not text or len(text) < 10:
        return []

    has_person_directed = any(
        re.search(pattern, text, re.IGNORECASE)
        for pattern in PERSON_DIRECTED_PATTERNS
    )

    if not has_person_directed:
        return []

    has_task_focus = any(
        re.search(pattern, text, re.IGNORECASE)
        for pattern in TASK_FOCUSED_INDICATORS
    )

    if not has_task_focus:
        violations.append(RuleViolation(
            rule="feedback_guardrail",
            severity="block",
            location="feedback_text",
            detail=(
                "Feedback is purely person-directed praise/criticism without "
                "task-focused content. Must include specific reference to the "
                "learner's work, approach, or next steps."
            ),
        ))

    return violations


# --- Rule 4: Backward Design ---

def check_backward_design(plan_dict: dict) -> list[RuleViolation]:
    """
    Objectives and assessment items must be generated in the same planning
    pass. Verify that every module with quiz/assessment cards has a
    traceable link to at least one stated learning objective.

    Block publish if:
    - A module has quiz cards but covers no concepts linked to any objective
    - OR learning_objectives is empty while quiz cards exist
    """
    violations = []
    modules = plan_dict.get("modules", [])
    objectives = plan_dict.get("learning_objectives", [])

    if not objectives:
        has_quiz = any(
            m.get("card_types", {}).get("quiz", 0) > 0
            for m in modules
        )
        if has_quiz:
            violations.append(RuleViolation(
                rule="backward_design",
                severity="block",
                location="curriculum_plan",
                detail=(
                    "Assessment cards (quiz) exist but no learning objectives are defined. "
                    "Backward design requires objectives and assessments to be generated "
                    "together — assessments must trace to stated objectives."
                ),
            ))
        return violations

    objective_keywords = set()
    for obj in objectives:
        words = re.findall(r"\b\w{4,}\b", obj.lower())
        objective_keywords.update(words)

    for i, module in enumerate(modules, start=1):
        card_types = module.get("card_types", {})
        if card_types.get("quiz", 0) == 0:
            continue

        concepts = [c.lower() for c in module.get("concepts", [])]
        concept_words = set()
        for c in concepts:
            concept_words.update(re.findall(r"\b\w{4,}\b", c))

        if not concept_words & objective_keywords:
            violations.append(RuleViolation(
                rule="backward_design",
                severity="block",
                location=f"module_{i}",
                detail=(
                    f"Module {i} ('{module.get('title_en', '')}') has quiz cards "
                    f"but its concepts don't trace to any stated learning objective. "
                    f"Assessment items must map to objectives."
                ),
            ))

    return violations


# --- Composite validator ---

def validate_methodology_rules(
    plan_dict: dict,
    feedback_texts: list[str] | None = None,
    cards: list[dict] | None = None,
) -> MethodologyResult:
    """
    Run all 4 mandatory methodology rules.

    Args:
        plan_dict: Curriculum plan from plan_to_dict()
        feedback_texts: Optional list of feedback/discussion card texts to check
        cards: Optional list of card dicts for card-level retrieval practice check

    Returns:
        MethodologyResult with pass/fail and detailed violations
    """
    violations = []

    violations.extend(check_retrieval_practice(plan_dict))
    violations.extend(check_spaced_practice(plan_dict))
    violations.extend(check_backward_design(plan_dict))

    if feedback_texts:
        for i, text in enumerate(feedback_texts):
            text_violations = check_feedback_guardrail(text)
            for v in text_violations:
                v.location = f"feedback_{i+1}"
            violations.extend(text_violations)

    if cards:
        violations.extend(check_retrieval_practice_cards(cards))

    return MethodologyResult(violations=violations)


def methodology_result_to_dict(result: MethodologyResult) -> dict:
    """Serialize for JSON storage."""
    return {
        "passed": result.passed,
        "violations": [
            {
                "rule": v.rule,
                "severity": v.severity,
                "location": v.location,
                "detail": v.detail,
            }
            for v in result.violations
        ],
    }
