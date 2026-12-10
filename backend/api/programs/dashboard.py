"""P19-A6-T4: cohort dashboard and instructor view. Read only: every number comes from existing rows.

Sources: ProgramEnrollment (cohort), LearnerCohortState, SessionAttendance, AtRiskTask,
ProgramItemProgress, ProgramMaterial, ProgramCertificate. Nothing is stored here.
The stored learner states are read as they are; staff refresh them with the existing POST on
learner-states. Learners appear as user ids only, never with an email or a name.
"""
import csv
import io
import logging

from django.db.models import Count, Q

from . import learner_state as ls
from .cohort_scope import STAFF_ROLES
from .models import (
    AtRiskTask,
    Cohort,
    CohortMember,
    LearnerCohortState,
    ProgramCertificate,
    ProgramEnrollment,
    ProgramItemProgress,
    ProgramMaterial,
    ProgramSession,
    SessionAttendance,
)

logger = logging.getLogger(__name__)
EXPORT_MAX_ROWS = 5000
BUCKETS = ((0, 0), (1, 24), (25, 49), (50, 74), (75, 99), (100, 100))
FUNNEL_LABELS = {
    "enrolled": ("Enrolled", "مسجّل"),
    "started": ("Started learning", "بدأ التعلّم"),
    "attended": ("Attended a session", "حضر جلسة"),
    "completed": ("Completed", "أنهى البرنامج"),
    "certified": ("Certified", "حاصل على الشهادة"),
}


def _enrolments(cohort):
    return ProgramEnrollment.objects.filter(cohort=cohort).exclude(status=ProgramEnrollment.STATUS_DROPPED)


def funnel(cohort):
    enr = _enrolments(cohort)
    users = set(enr.values_list("user_id", flat=True))
    started = set(
        ProgramItemProgress.objects.filter(enrollment__in=enr)
        .exclude(status=ProgramItemProgress.STATUS_NOT_STARTED)
        .values_list("enrollment__user_id", flat=True)
    )
    attended = set(
        SessionAttendance.objects.filter(
            session__cohort=cohort, status=SessionAttendance.STATUS_PRESENT, user_id__in=users
        ).values_list("user_id", flat=True)
    )
    completed = set(enr.filter(status=ProgramEnrollment.STATUS_COMPLETED).values_list("user_id", flat=True))
    certified = set(
        ProgramCertificate.objects.filter(cohort=cohort, is_revoked=False, user_id__in=users)
        .values_list("user_id", flat=True)
    )
    counts = {
        "enrolled": len(users), "started": len(started), "attended": len(attended),
        "completed": len(completed), "certified": len(certified),
    }
    return [
        {"key": k, "count": counts[k], "label_en": FUNNEL_LABELS[k][0], "label_ar": FUNNEL_LABELS[k][1]}
        for k in FUNNEL_LABELS
    ]


def progress_distribution(cohort):
    pcts = list(_enrolments(cohort).values_list("progress_percentage", flat=True))
    return [{"from": lo, "to": hi, "count": sum(1 for p in pcts if lo <= p <= hi)} for lo, hi in BUCKETS]


def attendance_heatmap(cohort):
    """One row per counted session. Rates use the learners who are in the cohort now."""
    learners = set(_enrolments(cohort).values_list("user_id", flat=True))
    sessions = list(
        ProgramSession.objects.filter(cohort=cohort, is_published=True, is_cancelled=False).order_by("order", "id")
    )
    marks = {}
    for sid, uid, st in SessionAttendance.objects.filter(session__in=sessions).values_list("session_id", "user_id", "status"):
        if uid in learners:
            marks.setdefault(sid, {})[uid] = st
    rows = []
    for s in sessions:
        m = marks.get(s.pk, {})
        present = sum(1 for v in m.values() if v == SessionAttendance.STATUS_PRESENT)
        absent = sum(1 for v in m.values() if v == SessionAttendance.STATUS_ABSENT)
        excused = sum(1 for v in m.values() if v == SessionAttendance.STATUS_EXCUSED)
        rows.append({
            "session": s.pk, "order": s.order, "title_en": s.title_en, "title_ar": s.title_ar,
            "starts_at": s.starts_at, "present": present, "absent": absent, "excused": excused,
            "unmarked": len(learners) - present - absent - excused,
            "rate": round(present * 100 / len(learners)) if learners else 0,
        })
    return rows


def at_risk(cohort):
    tasks = AtRiskTask.objects.filter(cohort=cohort, status=AtRiskTask.STATUS_OPEN).order_by("created_at", "id")
    by_reason = dict(tasks.order_by().values_list("reason").annotate(n=Count("id")))
    rows = []
    for t in tasks[:200]:
        rows.append({
            "task": t.pk, "user": t.user_id, "reason": t.reason,
            "reason_en": ls.reason_label(t.reason, "en"), "reason_ar": ls.reason_label(t.reason, "ar"),
            "created_at": t.created_at,
        })
    return {"open": tasks.count(), "by_reason": by_reason, "results": rows}


def materials(cohort):
    qs = ProgramMaterial.objects.filter(program_id=cohort.program_id).filter(Q(cohort=cohort) | Q(cohort__isnull=True))
    out = {k: 0 for k, _ in ProgramMaterial.VISIBILITY_CHOICES}
    for vis, n in qs.order_by().values_list("visibility").annotate(n=Count("id")):
        out[vis] = n
    return out


def state_counts(cohort):
    counts = {k: 0 for k, _ in LearnerCohortState.STATE_CHOICES}
    for st, n in LearnerCohortState.objects.filter(cohort=cohort).order_by().values_list("state").annotate(n=Count("id")):
        counts[st] = n
    return counts


def cohort_dashboard(cohort):
    return {
        "cohort": {"id": cohort.pk, "name": cohort.name, "status": cohort.status, "program": cohort.program_id,
                   "program_title_en": cohort.program.title_en, "program_title_ar": cohort.program.title_ar},
        "funnel": funnel(cohort),
        "states": [
            {"key": k, "count": n, "label_en": ls.label(k, "en"), "label_ar": ls.label(k, "ar")}
            for k, n in state_counts(cohort).items()
        ],
        "progress": progress_distribution(cohort),
        "attendance": attendance_heatmap(cohort),
        "at_risk": at_risk(cohort),
        "materials": materials(cohort),
        "assignments": None,  # shortcut: no assignment data on main yet, the board arrives with the assignment slice
    }


def csv_safe(value):
    """OWASP CSV injection guard: a text cell starting with = + - @ tab or CR gets a leading single quote."""
    if isinstance(value, str) and value[:1] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + value
    return value


def export_csv(cohort):
    """One row per learner, user ids only. Returns (text, truncated).

    Every text cell goes through csv_safe. At most EXPORT_MAX_ROWS learner rows are written;
    when more exist a final note row is added and the cut is logged.
    shortcut: the file is built in memory under the cap, move to StreamingHttpResponse if the cap grows a lot.
    """
    enr = list(_enrolments(cohort).order_by("user_id")[: EXPORT_MAX_ROWS + 1])
    truncated = len(enr) > EXPORT_MAX_ROWS
    enr = enr[:EXPORT_MAX_ROWS]
    states = dict(LearnerCohortState.objects.filter(cohort=cohort).values_list("user_id", "state"))
    sessions = list(ProgramSession.objects.filter(cohort=cohort, is_published=True, is_cancelled=False))
    marks = {}
    for uid, st in SessionAttendance.objects.filter(session__in=sessions).values_list("user_id", "status"):
        marks.setdefault(uid, {}).setdefault(st, 0)
        marks[uid][st] += 1
    open_tasks = dict(
        AtRiskTask.objects.filter(cohort=cohort, status=AtRiskTask.STATUS_OPEN)
        .order_by().values_list("user_id").annotate(n=Count("id"))
    )
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["user_id", "state", "progress_percent", "sessions_present", "sessions_absent", "sessions_excused",
                "open_at_risk_tasks", "program_status"])
    for e in enr:
        m = marks.get(e.user_id, {})
        w.writerow([csv_safe(c) for c in (
            e.user_id, states.get(e.user_id, ""), e.progress_percentage, m.get("present", 0),
            m.get("absent", 0), m.get("excused", 0), open_tasks.get(e.user_id, 0), e.status)])
    if truncated:
        w.writerow([f"# export cut at {EXPORT_MAX_ROWS} rows"])
        logger.warning("cohort %s dashboard export cut at %s rows", cohort.pk, EXPORT_MAX_ROWS)
    return buf.getvalue(), truncated


def instructor_cohorts(user):
    """Cohorts the user may see here: all for staff, else only those where they are instructor or assistant."""
    qs = Cohort.objects.select_related("program").order_by("-created_at", "id")
    if not user.is_staff:
        ids = CohortMember.objects.filter(user=user, role__in=STAFF_ROLES).values_list("cohort_id", flat=True)
        qs = qs.filter(pk__in=ids)
    cohorts = list(qs[:200])
    ids = [c.pk for c in cohorts]
    learners = dict(
        ProgramEnrollment.objects.filter(cohort_id__in=ids).exclude(status=ProgramEnrollment.STATUS_DROPPED)
        .order_by().values_list("cohort_id").annotate(n=Count("id"))
    )
    tasks = dict(
        AtRiskTask.objects.filter(cohort_id__in=ids, status=AtRiskTask.STATUS_OPEN)
        .order_by().values_list("cohort_id").annotate(n=Count("id"))
    )
    at_risk_n = dict(
        LearnerCohortState.objects.filter(cohort_id__in=ids, state=LearnerCohortState.AT_RISK)
        .order_by().values_list("cohort_id").annotate(n=Count("id"))
    )
    return [
        {"id": c.pk, "name": c.name, "status": c.status, "program": c.program_id,
         "program_title_en": c.program.title_en, "program_title_ar": c.program.title_ar,
         "starts_on": c.starts_on, "ends_on": c.ends_on,
         "learners": learners.get(c.pk, 0), "at_risk": at_risk_n.get(c.pk, 0), "open_tasks": tasks.get(c.pk, 0)}
        for c in cohorts
    ]
