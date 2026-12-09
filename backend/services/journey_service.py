"""P01 Learning Journey service (tasks 8-9). See docs/decisions/ADR-P01-001/003.

Everything here applies only to courses with structure_version == 2. A v1 course
keeps the guided lock in courses/guided.py and is never changed by this module.

Model of the journey
- Lessons are ordered by (module.position, lesson.position). Cards belong to a lesson.
- A card counts as "passed" when it is completed and its latest answer is not wrong.
- Lesson mastery = passed cards / active cards. Completed = every card completed.
  Mastered = completed and mastery >= threshold (module value, else course value).
- Unlock policy decides when a lesson opens (the first lesson is always open):
  free = always, sequential = previous lesson completed, mastery = previous lesson mastered.
- Lessons with no active cards are skipped by the gate (they never block).
shortcut: cards with no lesson are not part of the journey and are never locked here;
upgrade when journeyize_courses (task 10) guarantees every v2 card has a lesson.
shortcut: statuses are computed from card rows on every read; LessonProgress and
ModuleProgress are written by recompute() for reporting, not read back (ADR-P01-003).
"""

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from api.courses.models import (
    CourseEnrollment, CourseModule, CardProgress, LessonProgress, ModuleProgress,
)

PASSING = {
    "free": {"completed", "mastered"},
    "sequential": {"completed", "mastered"},
    "mastery": {"mastered"},
}
LOCK_REASONS = {
    "sequential": "previous_lesson_incomplete",
    "mastery": "previous_lesson_not_mastered",
}


def is_v2(course):
    return course.structure_version == 2


def _enrollment(user, course):
    if user is None or not getattr(user, "is_authenticated", False):
        return None
    return CourseEnrollment.objects.filter(user=user, course=course).first()


def _threshold(module, course):
    value = module.mastery_threshold
    return course.mastery_threshold if value is None else value


def _build(course, enrollment):
    """Ordered module/lesson/card state for one learner. Three reads, no writes."""
    modules = list(
        CourseModule.objects.filter(course=course, active=True)
        .prefetch_related("lessons", "lessons__objectives").order_by("position", "id")
    )
    lessons = [
        lesson for m in modules
        for lesson in sorted((x for x in m.lessons.all() if x.active), key=lambda x: (x.position, x.id))
    ]
    cards_by_lesson = {}
    all_cards = (
        course.cards.filter(is_active=True, lesson__isnull=False)
        .order_by("order", "id")
    )
    for card in all_cards:
        cards_by_lesson.setdefault(card.lesson_id, []).append(card)
    progress = {}
    if enrollment is not None:
        progress = {
            p.card_id: p for p in CardProgress.objects.filter(enrollment=enrollment, card__course=course)
        }

    policy = course.unlock_policy
    passing = PASSING.get(policy, PASSING["free"])
    module_threshold = {m.id: _threshold(m, course) for m in modules}
    prev_ok = True
    lesson_state = {}
    for lesson in lessons:
        cards = cards_by_lesson.get(lesson.id, [])
        threshold = module_threshold[lesson.module_id]
        card_rows, passed, done, touched = [], 0, 0, False
        for card in cards:
            p = progress.get(card.id)
            completed = bool(p and p.is_completed)
            ok = completed and p.is_correct is not False
            if p and (p.is_revealed or p.is_completed or p.attempts):
                touched = True
            done += completed
            passed += ok
            card_rows.append({
                "card": card, "completed": completed, "revealed": bool(p and p.is_revealed),
                # P17 T8: looked at or tried, not finished
                "explored": bool(p and not completed and (p.is_revealed or p.attempts)),
            })
        if not cards:
            status, mastery, unlocked = "completed", 1.0, True
        else:
            mastery = passed / len(cards)
            unlocked = policy == "free" or prev_ok
            if not unlocked:
                status = "locked"
            elif done == len(cards):
                status = "mastered" if mastery >= threshold else "completed"
            elif touched:
                status = "in_progress"
            else:
                status = "available"
            prev_ok = status in passing
        lesson_state[lesson.id] = {
            "lesson": lesson, "status": status, "mastery": round(mastery, 4), "unlocked": unlocked,
            "locked_reason": None if unlocked else LOCK_REASONS.get(policy),
            "cards": card_rows, "touched": touched,
        }

    module_state = []
    for m in modules:
        states = [lesson_state[x.id] for x in lessons if x.module_id == m.id]
        if not states:
            continue
        mastery = sum(s["mastery"] for s in states) / len(states)
        if all(s["status"] == "locked" for s in states):
            status = "locked"
        elif all(s["status"] in ("completed", "mastered") for s in states):
            status = "mastered" if mastery >= module_threshold[m.id] else "completed"
        elif any(s["touched"] or s["status"] in ("completed", "mastered") for s in states):
            status = "in_progress"
        else:
            status = "available"
        module_state.append({"module": m, "status": status, "mastery": round(mastery, 4), "lessons": states})
    return module_state, lesson_state


def _first_open_card(lesson_state, user):
    """First incomplete card in the first unlocked lesson that still has work."""
    for s in lesson_state.values():
        if not (s["unlocked"] or user.is_staff):
            continue
        for row in s["cards"]:
            if not row["completed"]:
                return row["card"]
    return None


def outline(course, user):
    enrollment = _enrollment(user, course)
    module_state, lesson_state = _build(course, enrollment)
    nxt = _first_open_card(lesson_state, user)
    return {
        "course": {"id": course.id, "slug": course.slug, "title": course.title},
        "unlock_policy": course.unlock_policy,
        "mastery_threshold": course.mastery_threshold,
        "mastery_check_enabled": bool(getattr(settings, "MASTERY_CHECK_ENABLED", False)),
        "next_card_id": nxt.id if nxt else None,
        "modules": [
            {
                "id": m["module"].id, "title": m["module"].title, "position": m["module"].position,
                "status": m["status"], "mastery": m["mastery"],
                "lessons": [
                    {
                        "id": s["lesson"].id, "title": s["lesson"].title, "position": s["lesson"].position,
                        "status": s["status"], "mastery": s["mastery"],
                        "locked_reason": s["locked_reason"],
                        # P01-S2-T01: start and end screen data. Read-only, no new query per lesson.
                        "estimated_min": s["lesson"].estimated_min,
                        "summary": s["lesson"].summary, "summary_ar": s["lesson"].summary_ar,
                        "objectives": [
                            {"text": o.text, "text_ar": o.text_ar, "bloom_level": o.bloom_level}
                            for o in sorted(s["lesson"].objectives.all(), key=lambda o: (o.order, o.id))
                        ],
                        "cards": [
                            {
                                "id": r["card"].id, "card_id": r["card"].card_id, "title": r["card"].title,
                                "card_type": r["card"].card_type, "phase": r["card"].phase,
                                "completed": r["completed"],
                            }
                            for r in s["cards"]
                        ],
                    }
                    for s in m["lessons"]
                ],
            }
            for m in module_state
        ],
    }


def card_map(course, user):
    """P17 T8: every active card with flags and the lock reason. No card bodies, no answers.

    Same three reads as outline(); no query per card.
    """
    module_state, lesson_state = _build(course, _enrollment(user, course))
    cards = []
    for m in module_state:
        for s in m["lessons"]:
            for r in s["cards"]:
                c = r["card"]
                cards.append({
                    "id": c.id, "title": c.title, "card_type": c.card_type, "phase": c.phase,
                    "lesson_id": s["lesson"].id, "lesson_status": s["status"],
                    "explored": r["explored"], "completed": r["completed"],
                    "locked_reason": s["locked_reason"],
                })
    return {"navigation": course.unlock_policy, "cards": cards}


def next_card(course, user):
    """Resume point: first incomplete card in the first unlocked lesson, or None."""
    _, lesson_state = _build(course, _enrollment(user, course))
    return _first_open_card(lesson_state, user)


def can_access(user, card):
    """(allowed, reason). Only v2 courses are gated here; entitlement is checked by the caller."""
    course = card.course
    if card.lesson_id is None:
        return True, None  # a lesson-less card is never locked
    if not is_v2(course):
        return True, None
    if user.is_staff:
        return True, None
    enrollment = _enrollment(user, course)
    if enrollment is None:
        return False, "not_enrolled"
    _, lesson_state = _build(course, enrollment)
    state = lesson_state.get(card.lesson_id)
    if state is None:
        # The lesson or its module is inactive: _build leaves it out, so deny.
        return False, "inactive"
    if state["unlocked"]:
        return True, None
    return False, state["locked_reason"]


@transaction.atomic
def recompute(user, lesson, newly_completed=None):
    """Write LessonProgress and ModuleProgress for the whole course. Safe to repeat.

    If newly_completed is a list, ("lesson"|"module", id) is appended for each row
    whose completed_at was set by this call.

    Rows are saved only when a value changes, so a second call with no new
    answers writes nothing (timestamps stay put).
    """
    course = lesson.module.course
    enrollment = _enrollment(user, course)
    if enrollment is None:
        return None
    module_state, lesson_state = _build(course, enrollment)
    now = timezone.now()

    def sync(model, key, obj, state):
        row, _ = model.objects.get_or_create(enrollment=enrollment, **{key: obj})
        done = state["status"] in ("completed", "mastered")
        started = state["status"] in ("in_progress", "completed", "mastered") or state.get("touched")
        changes = {}
        if row.status != state["status"]:
            changes["status"] = state["status"]
        if row.mastery != state["mastery"]:
            changes["mastery"] = state["mastery"]
        if started and row.started_at is None:
            changes["started_at"] = now
        if done and row.completed_at is None:
            changes["completed_at"] = now
            if newly_completed is not None:
                newly_completed.append((key, obj.pk))
        if not done and row.completed_at is not None:
            changes["completed_at"] = None
        if changes:
            for k, v in changes.items():
                setattr(row, k, v)
            row.save(update_fields=[*changes, "updated_at"])

    for s in lesson_state.values():
        sync(LessonProgress, "lesson", s["lesson"], s)
    for m in module_state:
        started = any(x["touched"] for x in m["lessons"])
        sync(ModuleProgress, "module", m["module"], {**m, "touched": started})
    return lesson_state.get(lesson.id)
