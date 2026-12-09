"""P20-A6: AI item generator. Makes DRAFT practice items (ItemTemplate, mcq_param) for a course or lesson.

Rules:
* Off when the AI kill switch is off (services.ai_switches, task ``assessment_generation``).
* Every item must pass services.practice_validator before it is saved. Items that fail are
  counted and dropped, never saved.
* Saved items are status draft, ai_generated, and not visible to learners (default visibility
  ``internal``). Staff publish them through the existing review and publish flow.
* The model call goes through ``ask(prompt) -> str``. The default uses the existing AI router
  (AIService._call_api with TaskType.ASSESSMENT_GENERATION). Tests pass a fake ``ask``.
"""

import hashlib
import json
import logging
import re

from services.ai_switches import is_off

logger = logging.getLogger(__name__)

TASK = "assessment_generation"  # TaskType.ASSESSMENT_GENERATION.value
MAX_COUNT = 10
MAX_TEXT = 2000
GEN_VISIBILITIES = ("instructor_only", "internal")  # a generator never makes a learner-visible item


class AIOff(Exception):
    """The AI kill switch is off."""


def _default_ask(prompt):
    from services.ai_service import TaskType, get_ai_service

    return get_ai_service()._call_api(
        prompt=prompt, task_type=TaskType.ASSESSMENT_GENERATION, max_tokens=4000, temperature=0.5,
        system_prompt="You write practice questions for a learning platform. Return only valid JSON.",
    )


def _prompt(course, lesson, count):
    objectives = [o.text for o in course.objectives.all()[:10]] if hasattr(course, "objectives") else []
    scope = "course '%s'" % course.title
    if lesson is not None:
        scope += ", lesson '%s'" % getattr(lesson, "title", "")
    return (
        "Write %d multiple-choice practice items for the %s.\n"
        "Course description: %s\nObjectives: %s\n\n"
        "Each item is a template with number slots so every learner draws different numbers.\n"
        'Return JSON: {"items": [{"title": "", "title_ar": "", "stem": "", "stem_ar": "", '
        '"params": [{"name": "a", "kind": "int", "min": 1, "max": 9}], "correct": "", '
        '"distractors": ["", "", ""], "hints": [""], "worked_solution": "", "worked_solution_ar": ""}]}\n'
        "Rules: slots look like {a} in stem, correct and distractors. Use no other curly braces. "
        "Give 3 distractors. Arabic must be natural Modern Standard Arabic. "
        "Use only facts from the description and objectives."
    ) % (count, scope, (course.description or "")[:400], "; ".join(objectives) or "none")


def _parse(text):
    text = (text or "").strip()
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text)
    try:
        data = json.loads(text)
    except ValueError:
        return []
    items = data.get("items") if isinstance(data, dict) else data
    return [i for i in items if isinstance(i, dict)] if isinstance(items, list) else []


def _s(value, limit=MAX_TEXT):
    return value.strip()[:limit] if isinstance(value, str) else ""


def generate_items(course, *, lesson=None, count=5, visibility="internal", ask=None):
    """Return {"created": [ItemTemplate], "rejected": [{"title", "failures"}], "skipped": int}.

    Raises AIOff when the kill switch is off. A model error propagates (nothing is saved).
    """
    from api.practice.models import ItemTemplate
    from services.practice_validator import validate_template

    if is_off(TASK):
        raise AIOff()
    if visibility not in GEN_VISIBILITIES:
        visibility = "internal"
    count = max(1, min(int(count), MAX_COUNT))
    raw = (ask or _default_ask)(_prompt(course, lesson, count))
    created, rejected, skipped = [], [], 0
    for item in _parse(raw)[:count]:
        stem = _s(item.get("stem"))
        distractors = [_s(d, 300) for d in item.get("distractors") or [] if isinstance(d, str)]
        digest = hashlib.sha1(("%s|%s" % (course.pk, stem)).encode("utf-8")).hexdigest()[:10]
        code = "ai-c%s-%s" % (course.pk, digest)
        if ItemTemplate.objects.filter(code=code).exists():
            skipped += 1
            continue
        hints = [_s(h, 300) for h in item.get("hints") or [] if isinstance(h, str)][:5]
        tpl = ItemTemplate(
            code=code, family="mcq_param", title=_s(item.get("title"), 200), title_ar=_s(item.get("title_ar"), 200),
            stem=stem, stem_ar=_s(item.get("stem_ar")),
            param_schema=item.get("params") if isinstance(item.get("params"), list) else [],
            answer_spec={"correct": _s(item.get("correct"), 300), "distractors": distractors},
            hints=hints, worked_solution=_s(item.get("worked_solution")),
            worked_solution_ar=_s(item.get("worked_solution_ar")),
            course=course, lesson=lesson, status="draft", visibility=visibility, ai_generated=True,
        )
        report = validate_template(tpl)
        if not report["passed"]:
            rejected.append({"title": tpl.title, "failures": report["failures"][:5]})
            continue
        tpl.validation_report = report
        tpl.save()
        created.append(tpl)
    return {"created": created, "rejected": rejected, "skipped": skipped}
