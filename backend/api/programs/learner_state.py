"""P19-A6-T1/T3: learner state per cohort member, and at-risk tasks for staff.

States: enrolled, active, at_risk, completed, certified, withdrawn.

Rules
- The target state is computed from facts: certificate, enrolment status, activity, at-risk rules.
- A learner who is completed or certified never moves to a lower state (no at_risk, no
  withdrawn, no back to active). completed can still become certified.
- Every change writes a LearnerStateChange row and an audit row in the same transaction.
- At-risk rules only apply while the cohort is running.
"""
from datetime import timedelta

from django.db import IntegrityError, transaction
from django.db.models import Max
from django.utils import timezone

from api.core.audit import record

from .models import (
    AtRiskTask,
    Cohort,
    LearnerCohortState as S,
    LearnerStateChange,
    ProgramCertificate,
    ProgramEnrollment,
    ProgramItemProgress,
    ProgramSession,
    SessionAttendance,
    SessionJoinClick,
)

INACTIVE_DAYS = 14  # shortcut: fixed thresholds, move them to cohort settings when staff ask to tune them
MISSED_IN_A_ROW = 2
RESEED_DAYS = 7  # a task staff closed is not recreated for this long

REASON_INACTIVE = "inactive"
REASON_MISSED = "missed_sessions"

RANK = {S.COMPLETED: 2, S.CERTIFIED: 3}  # states that never go down

LABELS = {
    S.ENROLLED: ("Enrolled", "مسجّل"),
    S.ACTIVE: ("Active", "نشط"),
    S.AT_RISK: ("At risk", "معرّض للتعثر"),
    S.COMPLETED: ("Completed", "أنهى البرنامج"),
    S.CERTIFIED: ("Certified", "حاصل على الشهادة"),
    S.WITHDRAWN: ("Withdrawn", "منسحب"),
}
REASON_LABELS = {
    REASON_INACTIVE: ("No activity for two weeks", "لا يوجد نشاط منذ أسبوعين"),
    REASON_MISSED: ("Missed the last two sessions", "غاب عن آخر جلستين"),
}


def label(state, lang="en"):
    return LABELS.get(state, (state, state))[1 if lang == "ar" else 0]


def reason_label(code, lang="en"):
    return REASON_LABELS.get(code, (code, code))[1 if lang == "ar" else 0]


def allowed(current, new):
    """False when the change would lower a completed or certified learner."""
    if current == new or current not in RANK:
        return True
    return RANK.get(new, 0) > RANK[current]


def _last_activity(enrollment, cohort):
    times = [
        ProgramItemProgress.objects.filter(enrollment=enrollment)
        .exclude(status=ProgramItemProgress.STATUS_NOT_STARTED)
        .aggregate(t=Max("updated_at"))["t"],
        SessionAttendance.objects.filter(
            session__cohort=cohort, user_id=enrollment.user_id, status=SessionAttendance.STATUS_PRESENT
        ).aggregate(t=Max("checked_in_at"))["t"],
        SessionJoinClick.objects.filter(session__cohort=cohort, user_id=enrollment.user_id)
        .aggregate(t=Max("clicked_at"))["t"],
    ]
    times = [t for t in times if t]
    return max(times) if times else None


def _missed_last_sessions(enrollment, cohort, now):
    recent = ProgramSession.objects.filter(
        cohort=cohort, is_published=True, is_cancelled=False, starts_at__isnull=False, starts_at__lt=now
    ).order_by("-starts_at")[:10]
    ended = [s for s in recent if s.starts_at + timedelta(minutes=s.duration_minutes) <= now][:MISSED_IN_A_ROW]
    if len(ended) < MISSED_IN_A_ROW:
        return False
    return not SessionAttendance.objects.filter(
        session__in=ended,
        user_id=enrollment.user_id,
        status__in=[SessionAttendance.STATUS_PRESENT, SessionAttendance.STATUS_EXCUSED],
    ).exists()


def compute(enrollment, cohort, now=None):
    """(state, reasons) from the facts. Does not look at the stored state."""
    now = now or timezone.now()
    if ProgramCertificate.objects.filter(
        user_id=enrollment.user_id, program_id=cohort.program_id, cohort=cohort, is_revoked=False
    ).exists():
        return S.CERTIFIED, []
    if enrollment.status == ProgramEnrollment.STATUS_COMPLETED:
        return S.COMPLETED, []
    if enrollment.status == ProgramEnrollment.STATUS_DROPPED:
        return S.WITHDRAWN, []
    last = _last_activity(enrollment, cohort)
    reasons = []
    if cohort.status == Cohort.STATUS_RUNNING:
        if (last or enrollment.enrolled_at) < now - timedelta(days=INACTIVE_DAYS):
            reasons.append(REASON_INACTIVE)
        if _missed_last_sessions(enrollment, cohort, now):
            reasons.append(REASON_MISSED)
    if reasons:
        return S.AT_RISK, reasons
    return (S.ACTIVE if last else S.ENROLLED), []


def _close_tasks(cohort, user_id):
    AtRiskTask.objects.filter(cohort=cohort, user_id=user_id, status=AtRiskTask.STATUS_OPEN).update(
        status=AtRiskTask.STATUS_AUTO_CLOSED, resolved_at=timezone.now()
    )


def _sync_tasks(cohort, user_id, state, reasons, now):
    if state != S.AT_RISK:
        _close_tasks(cohort, user_id)
        return
    AtRiskTask.objects.filter(cohort=cohort, user_id=user_id, status=AtRiskTask.STATUS_OPEN).exclude(
        reason__in=reasons
    ).update(status=AtRiskTask.STATUS_AUTO_CLOSED, resolved_at=now)
    recent = now - timedelta(days=RESEED_DAYS)
    for reason in reasons:
        if AtRiskTask.objects.filter(cohort=cohort, user_id=user_id, reason=reason).filter(
            status=AtRiskTask.STATUS_OPEN
        ).exists():
            continue
        if AtRiskTask.objects.filter(
            cohort=cohort, user_id=user_id, reason=reason,
            status__in=[AtRiskTask.STATUS_DONE, AtRiskTask.STATUS_DISMISSED], resolved_at__gte=recent,
        ).exists():
            continue
        AtRiskTask.objects.create(cohort=cohort, user_id=user_id, reason=reason)


def apply(cohort, user_id, state, reasons, actor=None, request=None, now=None):
    """Move one learner to `state` if allowed. Returns the new state, or the kept one when refused."""
    try:
        return _apply(cohort, user_id, state, reasons, actor, request, now)
    except IntegrityError:  # two first writes raced on the unique (cohort, user) row: the row exists now
        return _apply(cohort, user_id, state, reasons, actor, request, now)


def _apply(cohort, user_id, state, reasons, actor, request, now):
    now = now or timezone.now()
    with transaction.atomic():
        # No select_related here: Postgres cannot lock the nullable side of a join.
        row = S.objects.select_for_update().filter(cohort=cohort, user_id=user_id).first()
        old = row.state if row else ""
        if row is None:
            row = S.objects.create(cohort=cohort, user_id=user_id, state=state, reasons=reasons)
        elif not allowed(old, state):
            _close_tasks(cohort, user_id)
            return old
        elif old != state or row.reasons != reasons:
            row.state, row.reasons = state, reasons
            row.save(update_fields=["state", "reasons", "updated_at"])
        if old != state:
            LearnerStateChange.objects.create(
                cohort=cohort, user_id=user_id, from_state=old, to_state=state, reasons=reasons, changed_by=actor
            )
            record(actor, "learner_state_changed", "LearnerCohortState", object_id=row.pk,
                   object_repr=f"cohort {cohort.pk} user {user_id}",
                   changes={"user_id": user_id, "from": old, "to": state, "reasons": reasons}, request=request)
        _sync_tasks(cohort, user_id, row.state, row.reasons, now)
        return row.state


def sync_cohort(cohort, actor=None, request=None, now=None):
    """Recompute every enrolled learner of the cohort. Returns {state: count} afterwards."""
    now = now or timezone.now()
    for e in ProgramEnrollment.objects.filter(cohort=cohort).order_by("id"):
        state, reasons = compute(e, cohort, now)
        apply(cohort, e.user_id, state, reasons, actor=actor, request=request, now=now)
    counts = {k: 0 for k, _ in S.STATE_CHOICES}
    for st in S.objects.filter(cohort=cohort).values_list("state", flat=True):
        counts[st] = counts.get(st, 0) + 1
    return counts
