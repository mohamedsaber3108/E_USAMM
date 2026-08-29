"""
Phase 4.3: Karnak-40B Shadow Pilot

Configures Karnak-40B-v1.0 as an Arabic-fluency REVIEWER in shadow mode.

Rules:
- NEVER a default generator anywhere
- Shadow/ensemble mode ONLY — runs alongside production, logs both, serves production
- Promotion to any production role requires blind native-Arabic-speaker evaluation
  showing measurable improvement — no promotion without documented evidence
"""

import logging

from services.ai_service import (
    ModelRouter,
    TaskType,
    SHADOW_CANDIDATES,
)

logger = logging.getLogger(__name__)

KARNAK_MODEL = SHADOW_CANDIDATES["karnak_40b"]

# Task types where Karnak shadows as Arabic-fluency reviewer
KARNAK_SHADOW_TASKS = [
    TaskType.COURSE_GENERATION,
    TaskType.COURSE_ENHANCEMENT,
    TaskType.LEARNING_COACH,
    TaskType.TUTOR_RESPONSE,
]


def activate_karnak_shadow():
    """
    Activate Karnak-40B as shadow model for Arabic-fluency review tasks.
    The shadow output is logged for comparison but NEVER served to users.
    """
    for task_type in KARNAK_SHADOW_TASKS:
        ModelRouter.configure_shadow(task_type, KARNAK_MODEL)
    logger.info(
        f"Karnak-40B shadow activated for {len(KARNAK_SHADOW_TASKS)} task types. "
        f"Output is logged only — never served."
    )


def deactivate_karnak_shadow():
    """Remove Karnak shadow from all task types."""
    for task_type in KARNAK_SHADOW_TASKS:
        ModelRouter.remove_shadow(task_type)
    logger.info("Karnak-40B shadow deactivated.")


def get_karnak_status() -> dict:
    """Check current Karnak shadow configuration."""
    active_shadows = []
    for task_type in KARNAK_SHADOW_TASKS:
        shadow = ModelRouter.get_shadow_model(task_type)
        if shadow and shadow.model_id == KARNAK_MODEL.model_id:
            active_shadows.append(task_type.value)

    return {
        "model_id": KARNAK_MODEL.model_id,
        "role": "shadow_reviewer",
        "status": "active" if active_shadows else "inactive",
        "active_task_types": active_shadows,
        "promotion_status": "NOT_PROMOTED",
        "promotion_requires": "blind_native_speaker_evaluation",
        "is_default_generator": False,
    }


# Promotion gate — documents what's needed before any promotion
PROMOTION_REQUIREMENTS = {
    "evaluation_type": "blind_native_speaker",
    "minimum_evaluators": 3,
    "minimum_samples": 50,
    "metrics": [
        "grammar_accuracy",
        "dialect_appropriateness",
        "terminology_consistency",
        "natural_flow",
    ],
    "threshold": "measurable_improvement_over_production",
    "documentation_required": True,
    "auto_promote": False,
}
