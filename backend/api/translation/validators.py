"""
Arabic content validation — rejects LLM scaffolding markers before save.

Enforced at:
- Course.save() — validates title_ar, subtitle_ar, description_ar,
  meta_description_ar, what_you_learn_ar (list items)
- Card.save() — validates title_ar, content_ar, details_ar (recursive into
  nested dicts/lists)
- translate_fields() / translate_json_details() — rejects scaffolded output
  before returning to callers
- populate_bilingual management command — pre-checks seed data
- backfill_learning_outcomes_ar management command — post-checks each result

Coverage note: Django admin, DRF API, management commands, and shell all go
through model save(), so all write paths are covered. bulk_create/bulk_update
bypass save() — callers using those must validate explicitly.
"""

import logging
import re
from typing import Optional

logger = logging.getLogger(__name__)

SCAFFOLDING_MARKERS = [
    "السياق:",
    "النص المراد ترجمته",
    "المتطلبات:",
    "الإنجليزية:",
    "English:",
    "Context:",
    "النص الأصلي:",
    "النص المترجم:",
    "عنوان الدورة التدريبية النص",
    "العنوان باللغة الإنجليزية:",
    "التفاصيل التقنية:",
    "إنجليزي:",
    "Note: The translation",
    "Note: I ",
    "Here is the translation",
    "Below is the translation",
    "I have translated",
    "Here's the translated",
    "Translation notes:",
]

SCAFFOLDING_PATTERN = re.compile(
    "|".join(re.escape(m) for m in SCAFFOLDING_MARKERS),
    re.IGNORECASE,
)


def contains_scaffolding(text: str) -> Optional[str]:
    """
    Check if text contains LLM scaffolding markers.

    Returns the matched marker string if found, None if clean.
    """
    if not text or not isinstance(text, str):
        return None
    match = SCAFFOLDING_PATTERN.search(text)
    if match:
        return match.group(0)
    return None


def validate_arabic_content(field_name: str, value, source: str = "") -> str:
    """
    Validate an Arabic content field before save.

    Args:
        field_name: e.g. "title_ar", "content_ar"
        value: the text value to validate
        source: identifier for logging (course slug, card id, etc.)

    Returns:
        The value if clean.

    Raises:
        ValueError if scaffolding is detected.
    """
    if not value or not isinstance(value, str):
        return value

    marker = contains_scaffolding(value)
    if marker:
        msg = (
            f"Scaffolding marker '{marker}' detected in {field_name} "
            f"for {source}. Content rejected."
        )
        logger.error(msg)
        raise ValueError(msg)

    return value


def validate_arabic_dict(data: dict, source: str = "") -> dict:
    """
    Validate all _ar fields in a dictionary.
    Raises ValueError on first scaffolding detection.
    """
    for key, value in data.items():
        if not key.endswith("_ar"):
            continue
        if isinstance(value, str):
            validate_arabic_content(key, value, source)
        elif isinstance(value, dict):
            validate_arabic_dict(value, source=f"{source}/{key}")
        elif isinstance(value, list):
            for i, item in enumerate(value):
                if isinstance(item, str):
                    validate_arabic_content(f"{key}[{i}]", item, source)
    return data
