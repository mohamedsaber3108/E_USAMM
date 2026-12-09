"""Program progress (ADR-P10-003).

recompute() only READS course and simulation rows. It never marks a course
complete and never writes to the courses or simulations apps.
"""
from django.db import transaction
from django.utils import timezone

from api.courses.models import CourseEnrollment
from api.simulations.models import SimulationSession

from .models import ProgramEnrollment, ProgramItem, ProgramItemProgress
from .rules import extra_checks_ok, required_target

DONE = ProgramItemProgress.STATUS_COMPLETED
STARTED = ProgramItemProgress.STATUS_IN_PROGRESS
IDLE = ProgramItemProgress.STATUS_NOT_STARTED


def _source_states(user, items):
    """Map item id to (status, completed_at) read from the source rows."""
    course_ids = [i.course_id for i in items if i.course_id]
    sim_ids = [i.simulation_template_id for i in items if i.simulation_template_id]
    courses = {
        e.course_id: e
        for e in CourseEnrollment.objects.filter(user=user, course_id__in=course_ids)
    }
    sims = {}
    for s in SimulationSession.objects.filter(user=user, template_id__in=sim_ids).order_by("started_at"):
        old = sims.get(s.template_id)
        # A completed run wins over any other run of the same template.
        if old is None or old.status != "completed":
            sims[s.template_id] = s
    out = {}
    for i in items:
        if i.course_id:
            e = courses.get(i.course_id)
            if e is None or e.status == "dropped":
                out[i.id] = (IDLE, None)
            elif e.status == "completed":
                out[i.id] = (DONE, getattr(e, "completed_at", None))
            else:
                out[i.id] = (STARTED, None)
        else:
            s = sims.get(i.simulation_template_id)
            if s is None:
                out[i.id] = (IDLE, None)
            elif s.status == "completed":
                out[i.id] = (DONE, s.completed_at)
            elif s.status == "in_progress":
                out[i.id] = (STARTED, None)
            else:
                out[i.id] = (IDLE, None)
    return out


def recompute(enrollment):
    """Rebuild item rows and the program status. Same inputs, same rows."""
    if enrollment.status == ProgramEnrollment.STATUS_DROPPED:
        return enrollment
    program = enrollment.program
    items = list(ProgramItem.objects.filter(program=program).order_by("order", "id"))
    states = _source_states(enrollment.user, items)
    now = timezone.now()
    rules = program.completion_rules or {}
    ordered = bool(rules.get("ordered"))

    with transaction.atomic():
        existing = {p.item_id: p for p in ProgramItemProgress.objects.filter(enrollment=enrollment)}
        for it in items:
            status, done_at = states[it.id]
            row = existing.get(it.id)
            if row is None:
                ProgramItemProgress.objects.create(
                    enrollment=enrollment,
                    item=it,
                    status=status,
                    completed_at=(done_at or now) if status == DONE else None,
                )
                continue
            new_done_at = (row.completed_at or done_at or now) if status == DONE else None
            if row.status != status or row.completed_at != new_done_at:
                row.status = status
                row.completed_at = new_done_at
                row.save(update_fields=["status", "completed_at", "updated_at"])

        required = [it for it in items if it.required]
        # P10-S2-T01: a capstone must be done, whatever min_required_items says.
        capstone_open = any(it.is_capstone and states[it.id][0] != DONE for it in items)
        if ordered:
            # Only an unbroken run from the first required item counts.
            done = 0
            for it in required:
                if states[it.id][0] != DONE:
                    break
                done += 1
        else:
            done = sum(1 for it in required if states[it.id][0] == DONE)
        target = required_target(rules, len(required))
        complete = bool(required) and done >= target and not capstone_open and extra_checks_ok(rules, enrollment)
        pct = 100 if complete else min(int(done * 100 / target) if target else 0, 99)

        enrollment.progress_percentage = min(pct, 100)
        if complete:
            enrollment.status = ProgramEnrollment.STATUS_COMPLETED
            enrollment.completed_at = enrollment.completed_at or now
        else:
            enrollment.status = ProgramEnrollment.STATUS_ACTIVE
            enrollment.completed_at = None
        enrollment.save(update_fields=["status", "progress_percentage", "completed_at"])

    if enrollment.status == ProgramEnrollment.STATUS_COMPLETED:
        # Lazy import: certificates imports this module. Idempotent (ADR-P10-002).
        from .certificates import issue_if_earned

        issue_if_earned(enrollment)
    return enrollment


def item_states(enrollment, items):
    """List of dicts (item, status, locked) for the detail view. Uses stored rows."""
    rows = {p.item_id: p.status for p in ProgramItemProgress.objects.filter(enrollment=enrollment)} if enrollment else {}
    ordered = bool((items[0].program.completion_rules or {}).get("ordered")) if items else False
    out, blocked = [], False
    for it in items:
        status = rows.get(it.id, IDLE)
        out.append({"item": it, "status": status, "locked": ordered and blocked and status != DONE})
        if it.required and status != DONE:
            blocked = True
    return out
