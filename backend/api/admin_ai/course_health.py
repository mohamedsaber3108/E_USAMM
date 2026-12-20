"""P08-S2-T13: course health job. One report row per published course per day.

Finds three things: stale content, weak completion, bad quiz questions.
It only reads courses and writes CourseHealthReport rows. It never edits a course.
Switch: settings.COURSE_HEALTH_JOB (env COURSE_HEALTH_JOB). Off (default): run() writes nothing.
Run: python manage.py run_course_health   (by hand or by cron).
"""
from datetime import timedelta

from django.conf import settings
from django.db.models import Count, Q
from django.utils import timezone

from api.courses.models import Card, Course
from services import doer_kpi

from .models import CourseHealthReport

STALE_DAYS = 180  # no edit for this long
MIN_ENROLLED = 10  # fewer enrolments: not enough data to judge completion
WEAK_RATE = 0.2  # completed / enrolled below this is weak
MAX_BAD_IDS = 20

STALE = "stale"
WEAK = "weak_completion"
BAD_QUESTIONS = "bad_questions"


def enabled():
    return bool(getattr(settings, "COURSE_HEALTH_JOB", False))


def bad_question(details):
    """True when a quiz card cannot be answered or graded: fewer than 2 options, or a bad answer index."""
    if not isinstance(details, dict):
        return True
    options = details.get("options")
    answer = details.get("correctAnswer")
    if not isinstance(options, list) or len(options) < 2:
        return True
    if any(not isinstance(o, str) or not o.strip() for o in options) or len({o.strip() for o in options}) != len(options):
        return True
    return not isinstance(answer, int) or isinstance(answer, bool) or not 0 <= answer < len(options)


def check_course(course, now=None, enrolled=0, completed=0):
    """Return the field values for one report row. Reads quiz cards, writes nothing."""
    now = now or timezone.now()
    stale_days = max((now - course.updated_at).days, 0)
    bad_ids = [
        c.id
        for c in Card.objects.filter(course=course, is_active=True, card_type="quiz").only("id", "details")
        if bad_question(c.details)
    ]
    issues = []
    if stale_days >= STALE_DAYS:
        issues.append(STALE)
    if enrolled >= MIN_ENROLLED and completed / enrolled < WEAK_RATE:
        issues.append(WEAK)
    if bad_ids:
        issues.append(BAD_QUESTIONS)
    values = {
        "issues": issues,
        "stale_days": stale_days,
        "enrolled": enrolled,
        "completed": completed,
        "bad_card_ids": bad_ids[:MAX_BAD_IDS],
    }
    if doer_kpi.enabled():  # flag off: the doer columns keep their defaults
        kpi = doer_kpi.course_kpi(course)
        values.update(doer_ratio=kpi["ratio"], doer_low=kpi["low"], doer_self_reported_n=kpi["self_reported"])
    return values


def run(now=None):
    """Write today's report row for every published course. Returns the number of rows, 0 when the switch is off."""
    if not enabled():
        return 0
    now = now or timezone.now()
    day = now.date()
    courses = Course.objects.filter(status="published").annotate(
        n_enrolled=Count("enrollments", distinct=True),
        n_completed=Count("enrollments", filter=Q(enrollments__status="completed"), distinct=True),
    )
    count = 0
    for course in courses.iterator():
        values = check_course(course, now, course.n_enrolled, course.n_completed)
        CourseHealthReport.objects.update_or_create(course=course, day=day, defaults=values)
        count += 1
    return count


def latest(only_issues=True, limit=200):
    """Rows from the newest day that has reports, worst first. [] when no report exists yet."""
    newest = CourseHealthReport.objects.order_by("-day").values_list("day", flat=True).first()
    if newest is None:
        return []
    rows = CourseHealthReport.objects.filter(day=newest).select_related("course")
    if only_issues:
        rows = rows.exclude(issues=[], doer_low=False)
    out = [
        {
            "course_id": r.course_id,
            "title": r.course.title,
            "title_ar": getattr(r.course, "title_ar", "") or "",
            "day": r.day.isoformat(),
            "issues": r.issues,
            "stale_days": r.stale_days,
            "enrolled": r.enrolled,
            "completed": r.completed,
            "bad_card_ids": r.bad_card_ids,
            "doer_ratio": r.doer_ratio,
            "doer_low": r.doer_low,
            "doer_self_reported_n": r.doer_self_reported_n,
        }
        for r in rows
    ]
    out.sort(key=lambda x: (-len(x["issues"]) - int(x["doer_low"]), x["course_id"]))
    return out[:limit]
