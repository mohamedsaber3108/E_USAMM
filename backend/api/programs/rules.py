"""Completion rules of a program (ADR-P10-003).

Slice 1 keys, plus the P10-S2-T14 keys now that cohort sessions exist:
- min_attendance_pct: whole number 1 to 100. Present sessions over counted sessions of the learner's
  cohort (cancelled and unpublished sessions are not counted, excused ones are taken out).
- require_assignments, require_final_assessment: true or false. No data source is wired yet, so
  while one of them is true and no check is registered in EXTERNAL_CHECKS the learner does NOT
  complete. Failing closed is on purpose: a silent no-op could let a learner finish early.
Keys that are absent behave as before, so every existing program is unchanged.
No cap on the number of items.
"""
from django.core.exceptions import ValidationError

ALLOWED_KEYS = (
    "min_required_items", "ordered", "requires_sim_verified",
    "min_attendance_pct", "require_assignments", "require_final_assessment",
)
BOOL_KEYS = ("ordered", "requires_sim_verified", "require_assignments", "require_final_assessment")

# key -> callable(enrollment) -> bool. The assignment and final-assessment slices register here.
EXTERNAL_CHECKS = {}


def validate_completion_rules(rules):
    """Raise ValidationError when rules is not a valid dict."""
    if rules is None:
        return {}
    if not isinstance(rules, dict):
        raise ValidationError("completion_rules must be an object.")
    unknown = sorted(set(rules) - set(ALLOWED_KEYS))
    if unknown:
        raise ValidationError(f"Unknown completion_rules keys: {', '.join(map(str, unknown))}.")
    n = rules.get("min_required_items")
    if "min_required_items" in rules and n is not None:
        if isinstance(n, bool) or not isinstance(n, int) or n < 1:
            raise ValidationError("min_required_items must be a whole number of 1 or more.")
    pct = rules.get("min_attendance_pct")
    if "min_attendance_pct" in rules and pct is not None:
        if isinstance(pct, bool) or not isinstance(pct, int) or not 1 <= pct <= 100:
            raise ValidationError("min_attendance_pct must be a whole number from 1 to 100.")
    for key in BOOL_KEYS:
        if key in rules and not isinstance(rules[key], bool):
            raise ValidationError(f"{key} must be true or false.")
    return rules


def required_target(rules, required_total):
    """How many required items must be done. Default: all of them."""
    n = (rules or {}).get("min_required_items")
    if n is None:
        return required_total
    return min(n, required_total)


def attendance_ok(rules, enrollment):
    """True when min_attendance_pct is unset, or the learner reached it."""
    pct = (rules or {}).get("min_attendance_pct")
    if not pct:
        return True
    from .models import ProgramSession, SessionAttendance

    sessions = ProgramSession.objects.filter(
        program_id=enrollment.program_id, cohort_id=enrollment.cohort_id, is_published=True, is_cancelled=False
    )
    marks = dict(
        SessionAttendance.objects.filter(session__in=sessions, user_id=enrollment.user_id)
        .values_list("session_id", "status")
    )
    ids = list(sessions.values_list("id", flat=True))
    excused = sum(1 for i in ids if marks.get(i) == SessionAttendance.STATUS_EXCUSED)
    counted = len(ids) - excused
    if counted <= 0:
        return False  # nothing to attend yet: not met, so nobody finishes before a session is held
    present = sum(1 for i in ids if marks.get(i) == SessionAttendance.STATUS_PRESENT)
    return present * 100 >= pct * counted


def extra_checks_ok(rules, enrollment):
    """True when every switched-on external key has a registered check that passes."""
    for key in ("require_assignments", "require_final_assessment"):
        if (rules or {}).get(key):
            check = EXTERNAL_CHECKS.get(key)
            if check is None or not check(enrollment):
                return False
    return attendance_ok(rules, enrollment)
