"""
Translation Engine - AI-powered translation using Amazon Bedrock.
Handles batch translation with context awareness and glossary support.

PRESERVATION NOTE (Phase 2.5): This engine is INTENTIONALLY kept as a
translation pipeline. It serves a DIFFERENT job from the new native-generation
path in services/enhanced_course_generator.py:

  - enhanced_course_generator.py: Composes Arabic NATIVELY alongside English
    (independent MSA composition, NOT translation). Used for all new content.

  - THIS file (translation/engine.py): Translates EXISTING English-only content
    into Arabic as a backfill mechanism. Used for legacy courses that were
    generated before native bilingual composition was introduced.

Do NOT refactor this into a native-composition pattern — its job is accurate
translation of pre-existing English text, which is fundamentally different from
independent bilingual authoring.
"""

import json
import logging
import time
from typing import Dict, List, Optional

from services.ai_service import get_ai_service, TaskType
from services.ai_usage_log import feature_tag
from .models import TranslationJob, TranslationGlossary
from .validators import contains_scaffolding

logger = logging.getLogger(__name__)


def get_glossary_context() -> str:
    """Load glossary terms for consistent translation."""
    terms = TranslationGlossary.objects.all()[:100]
    if not terms:
        # Default built-in glossary
        return """Key terminology:
- course = دورة
- card = بطاقة
- learning path = مسار تعليمي
- quiz = اختبار
- assignment = مهمة
- sandbox = بيئة تجريبية
- module = وحدة
- lesson = درس
- badge = شارة
- leaderboard = لوحة المتصدرين
- enrollment = تسجيل
- certificate = شهادة
- streak = سلسلة متتالية"""

    lines = [f"- {t.term_en} = {t.term_ar}" for t in terms]
    return "Key terminology:\n" + "\n".join(lines)


def translate_fields(
    fields: Dict[str, str],
    context: str = "",
    source_lang: str = "en",
    target_lang: str = "ar",
    max_retries: int = 3,
) -> Dict[str, str]:
    """
    Translate a dictionary of fields using AI.

    Args:
        fields: {"field_name": "content to translate"}
        context: Additional context (course category, difficulty, etc.)
        source_lang: Source language code
        target_lang: Target language code

    Returns:
        {"field_name": "translated content"}
    """
    if not fields:
        return {}

    # Filter out empty fields
    fields = {k: v for k, v in fields.items() if v and str(v).strip()}
    if not fields:
        return {}

    glossary = get_glossary_context()
    ai_service = get_ai_service()

    lang_names = {"en": "English", "ar": "Arabic (Modern Standard Arabic / فصحى)"}
    source_name = lang_names.get(source_lang, source_lang)
    target_name = lang_names.get(target_lang, target_lang)

    system_prompt = f"""You are a professional educational content translator.
Translate from {source_name} to {target_name}.

Rules:
1. Produce natural, professional translations — NOT literal word-for-word.
2. Maintain scientific/technical accuracy.
3. Keep technical terms transliterated when commonly used (API, SQL, Python, JavaScript, HTML, CSS, etc.).
4. Preserve formatting: paragraphs, lists, bullet points, code blocks.
5. Adapt cultural references when appropriate.
6. Keep JSON structure keys in English — only translate values.
7. For Arabic: use Modern Standard Arabic (فصحى), proper grammar.
8. Output ONLY valid JSON matching the input structure.

{glossary}

{f'Context: {context}' if context else ''}"""

    prompt = f"""Translate the following fields. Output ONLY valid JSON with the same keys and translated values.

Input ({source_name}):
{json.dumps(fields, ensure_ascii=False, indent=1)}

Output ({target_name}):"""

    for attempt in range(max_retries):
        try:
            with feature_tag("translation"):  # AI cost control: tell translation apart from grading
                response = ai_service._call_api(
                    prompt=prompt,
                    task_type=TaskType.EVALUATION,  # Low temperature
                    max_tokens=4000,
                    temperature=0.2,
                    system_prompt=system_prompt,
                )

            # Parse response
            if "```json" in response:
                response = response.split("```json")[1].split("```")[0]
            elif "```" in response:
                response = response.split("```")[1].split("```")[0]

            start = response.find("{")
            end = response.rfind("}") + 1
            if start >= 0 and end > start:
                result = json.loads(response[start:end])
                # Validate all fields are present
                for key in fields:
                    if key not in result:
                        result[key] = ""
                # Reject any field containing LLM scaffolding markers
                for key, val in list(result.items()):
                    if isinstance(val, str) and contains_scaffolding(val):
                        logger.warning(
                            f"Scaffolding detected in translated field '{key}', dropping"
                        )
                        result[key] = ""
                return result

            raise ValueError("No JSON found in response")

        except Exception as e:
            logger.warning(f"Translation attempt {attempt + 1} failed: {e}")
            if attempt < max_retries - 1:
                time.sleep(2 ** attempt)
            else:
                logger.error(f"Translation failed after {max_retries} attempts: {e}")
                return {}

    return {}


def translate_json_details(
    details: dict,
    context: str = "",
    source_lang: str = "en",
    target_lang: str = "ar",
) -> dict:
    """Translate a card's details JSON (nested structure)."""
    if not details:
        return {}

    ai_service = get_ai_service()
    glossary = get_glossary_context()

    prompt = f"""Translate this educational card details JSON from English to Arabic.
Keep ALL keys in English. Only translate string values.
Keep integer values (like "correctAnswer") unchanged.
Output ONLY valid JSON.

{f'Context: {context}' if context else ''}
{glossary}

Input:
{json.dumps(details, ensure_ascii=False, indent=1)}

Output (Arabic values, English keys):"""

    try:
        with feature_tag("translation"):  # AI cost control: tell translation apart from grading
            response = ai_service._call_api(
                prompt=prompt,
                task_type=TaskType.EVALUATION,
                max_tokens=3000,
                temperature=0.2,
                system_prompt="You are a professional translator. Output only valid JSON.",
            )

        if "```json" in response:
            response = response.split("```json")[1].split("```")[0]
        elif "```" in response:
            response = response.split("```")[1].split("```")[0]

        start = response.find("{")
        end = response.rfind("}") + 1
        if start >= 0 and end > start:
            parsed = json.loads(response[start:end])
            # Reject scaffolding in any nested string value
            for key, val in list(parsed.items()):
                if isinstance(val, str) and contains_scaffolding(val):
                    logger.warning(
                        f"Scaffolding detected in details field '{key}', dropping"
                    )
                    parsed[key] = ""
            return parsed

    except Exception as e:
        logger.error(f"Details translation failed: {e}")

    return {}


def translate_course(course_id: int, triggered_by: str = "auto") -> TranslationJob:
    """Translate all fields of a course and its cards."""
    from api.courses.models import Course, Card

    job = TranslationJob.objects.create(
        content_type="course",
        object_id=course_id,
        triggered_by=triggered_by,
        status="processing",
    )

    try:
        course = Course.objects.get(id=course_id)
        context = f"Course: {course.title}, Category: {course.category.name if course.category else ''}, Difficulty: {course.difficulty}"

        # ── Course-level text fields ─────────────────────────────────────
        fields_to_translate = {}
        if course.title and not course.title_ar:
            fields_to_translate["title"] = course.title
        if course.subtitle and not course.subtitle_ar:
            fields_to_translate["subtitle"] = course.subtitle
        if course.description and not course.description_ar:
            fields_to_translate["description"] = course.description
        if course.meta_description and not course.meta_description_ar:
            fields_to_translate["meta_description"] = course.meta_description
        if course.prerequisites and not getattr(course, 'prerequisites_ar', None):
            fields_to_translate["prerequisites"] = course.prerequisites
        if course.instructor_bio and not getattr(course, 'instructor_bio_ar', None):
            fields_to_translate["instructor_bio"] = course.instructor_bio

        translated_fields = []

        if fields_to_translate:
            result = translate_fields(fields_to_translate, context=context)
            if result:
                field_map = [
                    ("title",           "title_ar",          200),
                    ("subtitle",        "subtitle_ar",        300),
                    ("description",     "description_ar",     None),
                    ("meta_description","meta_description_ar",160),
                    ("prerequisites",   "prerequisites_ar",   None),
                    ("instructor_bio",  "instructor_bio_ar",  None),
                ]
                save_fields = []
                for src, dst, max_len in field_map:
                    val = result.get(src)
                    if val and isinstance(val, str) and not contains_scaffolding(val):
                        if max_len:
                            val = val[:max_len]
                        if hasattr(course, dst):
                            setattr(course, dst, val)
                            translated_fields.append(dst)
                            save_fields.append(dst)
                if save_fields:
                    course._skip_translation_signal = True
                    course.save(update_fields=save_fields)

        # ── Learning outcomes → what_you_learn_ar ────────────────────────
        if course.learning_outcomes and not course.what_you_learn_ar:
            outcomes = course.learning_outcomes
            if isinstance(outcomes, list) and outcomes:
                outcome_fields = {
                    f"outcome_{i}": item
                    for i, item in enumerate(outcomes)
                    if isinstance(item, str) and item.strip()
                }
                if outcome_fields:
                    result = translate_fields(outcome_fields, context=context)
                    if result:
                        translated_outcomes = [
                            result.get(f"outcome_{i}", outcomes[i])
                            for i in range(len(outcomes))
                        ]
                        translated_outcomes = [
                            o for o in translated_outcomes
                            if isinstance(o, str) and o.strip() and not contains_scaffolding(o)
                        ]
                        if translated_outcomes:
                            course.what_you_learn_ar = translated_outcomes
                            course._skip_translation_signal = True
                            course.save(update_fields=["what_you_learn_ar"])
                            translated_fields.append("what_you_learn_ar")

        # ── Cards ────────────────────────────────────────────────────────
        cards = Card.objects.filter(course=course, is_active=True)
        for card in cards:
            card_fields = {}
            if card.title and not card.title_ar:
                card_fields["title"] = card.title
            if card.content and not card.content_ar:
                card_fields["content"] = card.content

            if card_fields:
                card_result = translate_fields(card_fields, context=f"{context}, Card: {card.card_type}")
                if card_result:
                    if "title" in card_result and card_result["title"]:
                        if not contains_scaffolding(card_result["title"]):
                            card.title_ar = card_result["title"][:200]
                            translated_fields.append("card_title_ar")
                    if "content" in card_result and card_result["content"]:
                        if not contains_scaffolding(card_result["content"]):
                            card.content_ar = card_result["content"]
                            translated_fields.append("card_content_ar")

            if card.details and not card.details_ar:
                details_ar = translate_json_details(card.details, context=context)
                if details_ar:
                    card.details_ar = details_ar
                    translated_fields.append("card_details_ar")

            card.save()
            time.sleep(0.5)  # Rate limit

        job.status = "completed"
        job.fields_translated = translated_fields
        job.save()
        logger.info(f"Translation completed for course {course_id}: {len(translated_fields)} fields")

    except Exception as e:
        job.status = "failed"
        job.error_message = str(e)
        job.retry_count += 1
        job.save()
        logger.error(f"Translation failed for course {course_id}: {e}")

    return job


def translate_all_content(obj, triggered_by: str = "engine") -> Optional[TranslationJob]:
    """
    Universal dispatch: translate any supported content object to Arabic.

    Supported types:
        Course, Badge, Challenge, GlobalChallenge,
        CareerGoal, Roadmap, RoadmapStage,
        CourseBundle, Bundle, SimulationTemplate, CareerJourney

    For Course objects the full pipeline (cards, modules, lessons) runs.
    All other types use a single batched AI call for their text fields.

    Returns a TranslationJob or None if the type is unsupported / already translated.
    """
    from api.core.engines.arabic_engine import arabic_engine
    return arabic_engine.translate(obj, triggered_by=triggered_by)


def translate_course_async(course_id: int, triggered_by: str = "auto"):
    """Queue a course translation job."""
    import django_rq
    queue = django_rq.get_queue("default")
    queue.enqueue(translate_course, course_id, triggered_by)
