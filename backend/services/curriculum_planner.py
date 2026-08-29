"""
Curriculum Planning Stage (Phase 2.1) — BUILD NEW.

Inserted BEFORE content generation. Takes topic/audience/objectives and produces
a structured outline with a COMPUTED card count that satisfies Phase 0's 35-floor
rule — the card count comes from scope analysis, not a fixed constant.

This is a structuring/classification task suitable for a smaller/cheaper LLM call,
feeding into the existing generator as a structured brief.
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field, asdict
from typing import Optional

logger = logging.getLogger(__name__)

MINIMUM_CARDS = 35


@dataclass
class ModulePlan:
    title_en: str
    title_ar: str
    concepts: list[str]
    card_types: dict  # {"knowledge": N, "quiz": N, "action": N, ...}
    card_count: int = 0

    def __post_init__(self):
        self.card_count = sum(self.card_types.values())


@dataclass
class CurriculumPlan:
    topic: str
    audience: str
    difficulty: str
    modules: list[ModulePlan] = field(default_factory=list)
    learning_objectives: list[str] = field(default_factory=list)
    computed_card_count: int = 0
    rationale: str = ""

    def __post_init__(self):
        if self.modules:
            self.computed_card_count = sum(m.card_count for m in self.modules)


def plan_curriculum(
    topic: str,
    description: str = "",
    audience: str = "professionals",
    difficulty: str = "intermediate",
    learning_objectives: list[str] | None = None,
    domain=None,
    source_context: str = "",
) -> CurriculumPlan:
    """
    Generate a structured curriculum plan via LLM.

    The plan determines how many cards the course needs based on its scope,
    not a fixed constant. The 35-card floor is enforced, but the LLM may
    determine a higher count based on complexity.

    Returns a CurriculumPlan with modules, concepts, card distribution,
    and a computed card count with a human-reviewable rationale.
    """
    from services.ai_service import get_ai_service, TaskType

    ai_service = get_ai_service()

    objectives_text = ""
    if learning_objectives:
        objectives_text = "\n".join(f"- {obj}" for obj in learning_objectives)

    system_prompt = """You are an expert curriculum architect for an online learning platform.
Your job is to analyze a course topic and produce a structured curriculum plan.

You MUST determine the appropriate number of cards based on the topic's scope,
complexity, and learning objectives — NOT default to a fixed number.

Rules:
1. The MINIMUM is 35 cards. Simple topics may need exactly 35; complex topics may need 45-80.
2. Every module must have a mix of card types: knowledge, quiz, action, discussion, power.
3. Card distribution should approximately follow: knowledge 45%, quiz 30%, action 15%, discussion 8%, power 2%.
4. Each module should cover 2-5 distinct concepts.
5. Provide a clear rationale for why the computed card count is appropriate.
6. Output ONLY valid JSON (no markdown code blocks)."""

    prompt = f"""Plan a curriculum for this course:

Topic: {topic}
Description: {description}
Target Audience: {audience}
Difficulty: {difficulty}
{f"Learning Objectives:\\n{objectives_text}" if objectives_text else ""}
{f"Available Sources:\\n{source_context}" if source_context else ""}

Output this JSON structure:
{{
  "modules": [
    {{
      "title_en": "Module title in English",
      "title_ar": "عنوان الوحدة بالعربية",
      "concepts": ["concept1", "concept2", "concept3"],
      "card_types": {{"knowledge": 7, "quiz": 5, "action": 2, "discussion": 1, "power": 0}}
    }}
  ],
  "learning_objectives": [
    "Objective 1 (measurable, specific)",
    "Objective 2",
    "..."
  ],
  "computed_card_count": <total across all modules>,
  "rationale": "Explain WHY this many cards — what about the topic's scope, depth, or complexity requires this count. Reference specific modules/concepts that drive the number up or keep it at floor."
}}"""

    try:
        response = ai_service._call_api(
            prompt=prompt,
            task_type=TaskType.COURSE_ENHANCEMENT,
            max_tokens=3000,
            temperature=0.4,
            system_prompt=system_prompt,
        )

        if not response:
            logger.warning("Curriculum planner: empty LLM response, using fallback")
            return _fallback_plan(topic, description, audience, difficulty, learning_objectives)

        plan_data = _parse_plan_response(response)
        if plan_data is None:
            logger.warning("Curriculum planner: failed to parse LLM response, using fallback")
            return _fallback_plan(topic, description, audience, difficulty, learning_objectives)

        plan = _build_plan(plan_data, topic, audience, difficulty)

        if plan.computed_card_count < MINIMUM_CARDS:
            logger.warning(
                f"LLM planned {plan.computed_card_count} cards (below floor {MINIMUM_CARDS}). "
                f"Adjusting to minimum."
            )
            plan = _adjust_to_floor(plan)

        return plan

    except Exception as exc:
        logger.error(f"Curriculum planning failed: {exc}", exc_info=True)
        return _fallback_plan(topic, description, audience, difficulty, learning_objectives)


def _parse_plan_response(response: str) -> dict | None:
    text = response.strip()
    if "```json" in text:
        text = text.split("```json")[1].split("```")[0]
    elif "```" in text:
        text = text.split("```")[1].split("```")[0]

    start = text.find("{")
    end = text.rfind("}") + 1
    if start < 0 or end <= start:
        return None

    try:
        return json.loads(text[start:end])
    except json.JSONDecodeError:
        return None


def _build_plan(data: dict, topic: str, audience: str, difficulty: str) -> CurriculumPlan:
    modules = []
    for m in data.get("modules", []):
        modules.append(ModulePlan(
            title_en=m.get("title_en", ""),
            title_ar=m.get("title_ar", ""),
            concepts=m.get("concepts", []),
            card_types=m.get("card_types", {"knowledge": 5, "quiz": 3, "action": 1, "discussion": 1, "power": 0}),
        ))

    plan = CurriculumPlan(
        topic=topic,
        audience=audience,
        difficulty=difficulty,
        modules=modules,
        learning_objectives=data.get("learning_objectives", []),
        rationale=data.get("rationale", ""),
    )
    plan.computed_card_count = data.get("computed_card_count", sum(m.card_count for m in modules))
    return plan


def _adjust_to_floor(plan: CurriculumPlan) -> CurriculumPlan:
    """Scale up the largest module's card counts to meet the floor."""
    deficit = MINIMUM_CARDS - plan.computed_card_count
    if deficit <= 0 or not plan.modules:
        return plan

    largest = max(plan.modules, key=lambda m: m.card_count)
    largest.card_types["knowledge"] = largest.card_types.get("knowledge", 0) + deficit
    largest.card_count = sum(largest.card_types.values())
    plan.computed_card_count = sum(m.card_count for m in plan.modules)
    plan.rationale += f" (Adjusted: added {deficit} knowledge cards to meet {MINIMUM_CARDS}-card floor.)"
    return plan


def _fallback_plan(
    topic: str,
    description: str,
    audience: str,
    difficulty: str,
    objectives: list[str] | None,
) -> CurriculumPlan:
    """Deterministic fallback when the LLM is unavailable."""
    base_count = 35
    if difficulty == "advanced":
        base_count = 50
    elif difficulty == "intermediate":
        base_count = 42

    knowledge = int(base_count * 0.45)
    quiz = int(base_count * 0.30)
    action = int(base_count * 0.15)
    discussion = int(base_count * 0.08)
    power = base_count - knowledge - quiz - action - discussion

    module_count = 4 if difficulty in ("intermediate", "advanced") else 3
    cards_per_module = base_count // module_count
    remainder = base_count - (cards_per_module * module_count)

    modules = []
    for i in range(module_count):
        extra = 1 if i < remainder else 0
        m_total = cards_per_module + extra
        modules.append(ModulePlan(
            title_en=f"Module {i + 1}: {topic}",
            title_ar=f"الوحدة {i + 1}: {topic}",
            concepts=[f"concept_{i}_{j}" for j in range(3)],
            card_types={
                "knowledge": int(m_total * 0.45),
                "quiz": int(m_total * 0.30),
                "action": int(m_total * 0.15),
                "discussion": max(1, int(m_total * 0.08)),
                "power": max(0, m_total - int(m_total * 0.45) - int(m_total * 0.30) - int(m_total * 0.15) - max(1, int(m_total * 0.08))),
            },
        ))

    return CurriculumPlan(
        topic=topic,
        audience=audience,
        difficulty=difficulty,
        modules=modules,
        learning_objectives=objectives or [
            f"Understand core principles of {topic}",
            f"Apply {topic} concepts in practice",
            f"Evaluate approaches to {topic}",
            f"Build practical {topic} skills",
            f"Demonstrate proficiency in {topic}",
        ],
        computed_card_count=sum(m.card_count for m in modules),
        rationale=(
            f"Fallback plan: {base_count} cards for {difficulty}-level {topic}. "
            f"Card count derived from difficulty tier, not a fixed constant."
        ),
    )


def plan_to_dict(plan: CurriculumPlan) -> dict:
    """Serialize a plan for JSON storage / prompt injection."""
    return {
        "topic": plan.topic,
        "audience": plan.audience,
        "difficulty": plan.difficulty,
        "modules": [
            {
                "title_en": m.title_en,
                "title_ar": m.title_ar,
                "concepts": m.concepts,
                "card_types": m.card_types,
                "card_count": m.card_count,
            }
            for m in plan.modules
        ],
        "learning_objectives": plan.learning_objectives,
        "computed_card_count": plan.computed_card_count,
        "rationale": plan.rationale,
    }
