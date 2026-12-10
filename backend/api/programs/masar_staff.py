"""P22-A2-T4: what the Masar staff assistant may know about ONE cohort, and who may ask.

Read only, no model call, no write. Who may ask is decided here from the server only:
  * is_staff or is_superuser: any cohort (same rule as the staff cohort APIs);
  * instructor or assistant of a cohort: that cohort only;
  * everybody else (every learner): nothing. A learner never gets this role.
The text holds cohort-level data: learner states, open at-risk tasks, attendance counts, sessions and
materials. Staff see unpublished sessions and unreleased materials of the cohort; internal materials
only for is_staff. Never included: links, join URLs, e-mail addresses, survey comments, other cohorts.
Every line ends with a citation tag such as [session:12]; program_context.verify_citations checks them.
The text is wrapped in a <data> block and neutralised exactly like the learner context.
"""
from django.db.models import Count, Q
from django.utils import timezone

from . import learner_state as ls
from .models import (
    AtRiskTask,
    Cohort,
    CohortMember,
    LearnerCohortState,
    ProgramMaterial,
    ProgramSession,
    SessionAttendance,
    SessionJoinClick,
)
from .program_context import DATA_NOTE, _clean, _fmt_time, _pick

MAX_TASKS = 30
MAX_SESSIONS = 12
MAX_PAST = 3
MAX_ATTENDANCE_SESSIONS = 5
MAX_MATERIALS = 30
MAX_CONTEXT_CHARS = 7000

STAFF_PROMPT = (
    "PROGRAM STAFF ASSISTANT ROLE: you help the instructor or coordinator of one cohort. You can summarise "
    "attendance, list at-risk learners with their reasons, draft follow-up messages to learners and draft "
    "review cards for the next session. Everything you write is a DRAFT: you never send, publish or change "
    "anything, and a person approves every draft. Never give answers about other cohorts. "
    "Use the same language as the user."
)

NO_SOURCE = (
    "I cannot answer this from this cohort's program data, so I will not guess. Please check the cohort pages.",
    "لا أستطيع الإجابة من بيانات هذه الدفعة، لذلك لن أخمّن. يرجى مراجعة صفحات الدفعة.",
)


def teaching_cohorts(user):
    """Cohorts this user may ask about. Empty for a learner or an anonymous user."""
    if not getattr(user, "is_authenticated", False):
        return Cohort.objects.none()
    if getattr(user, "is_staff", False) or getattr(user, "is_superuser", False):
        return Cohort.objects.all()
    return Cohort.objects.filter(
        members__user=user,
        members__role__in=(CohortMember.ROLE_INSTRUCTOR, CohortMember.ROLE_ASSISTANT),
    ).distinct()


def build(user, cohort, now=None, lang="en"):
    """The data block text for this cohort. The caller has already checked cohort in teaching_cohorts(user)."""
    now = now or timezone.now()
    program = cohort.program
    is_admin = bool(getattr(user, "is_staff", False) or getattr(user, "is_superuser", False))
    lines = [
        f"Program: {_pick(program.title_en, program.title_ar, lang)}",
        f"Cohort: {_clean(cohort.name)} (status {cohort.status}; starts {cohort.starts_on or 'n/a'}; ends {cohort.ends_on or 'n/a'})",
        f"Now: {_fmt_time(now)}",
    ]

    counts = {k: 0 for k, _ in LearnerCohortState.STATE_CHOICES}
    for row in LearnerCohortState.objects.filter(cohort=cohort).order_by().values("state").annotate(n=Count("id")):
        counts[row["state"]] = row["n"]
    lines.append("Learner states: " + ", ".join(f"{k} {n}" for k, n in counts.items()) + f" [state:{cohort.pk}]")

    tasks = (
        AtRiskTask.objects.filter(cohort=cohort, status=AtRiskTask.STATUS_OPEN)
        .select_related("user").order_by("created_at", "id")[:MAX_TASKS]
    )
    for t in tasks:
        name = _clean(t.user.first_name, 40)
        who = f"Learner {t.user_id}" + (f" ({name})" if name else "")
        lines.append(f"At risk: {who} | {ls.reason_label(t.reason, 'ar' if lang.startswith('ar') else 'en')} [atrisk:{cohort.pk}]")

    sessions = ProgramSession.objects.filter(program=cohort.program, is_cancelled=False).filter(
        Q(cohort__isnull=True) | Q(cohort=cohort))
    upcoming = sessions.filter(starts_at__gte=now).order_by("starts_at", "id")[:MAX_SESSIONS]
    past = list(sessions.filter(starts_at__lt=now).order_by("-starts_at", "-id")[:MAX_PAST])
    for label, rows in (("upcoming", upcoming), ("past", past)):
        for s in rows:
            draft = "" if s.is_published else " | not published"
            lines.append(f"Session ({label}): {_pick(s.title_en, s.title_ar, lang)} | {_fmt_time(s.starts_at)} | {s.mode}{draft} [session:{s.pk}]")

    # Attendance of the last ended sessions of THIS cohort (counts only, no names).
    ended = ProgramSession.objects.filter(
        cohort=cohort, is_published=True, is_cancelled=False, starts_at__lt=now
    ).order_by("-starts_at", "-id")[:MAX_ATTENDANCE_SESSIONS]
    for s in ended:
        by = {r["status"]: r["n"] for r in SessionAttendance.objects.filter(session=s).order_by().values("status").annotate(n=Count("id"))}
        clicks = SessionJoinClick.objects.filter(session=s).values("user_id").distinct().count()
        lines.append(
            f"Attendance: {_pick(s.title_en, s.title_ar, lang, 80)} | present {by.get('present', 0)}, "
            f"absent {by.get('absent', 0)}, excused {by.get('excused', 0)}, join clicks {clicks} [attendance:{s.pk}]"
        )

    materials = ProgramMaterial.objects.filter(program=cohort.program).filter(Q(cohort__isnull=True) | Q(cohort=cohort))
    if not is_admin:
        materials = materials.exclude(visibility=ProgramMaterial.VIS_INTERNAL)
    for m in materials.select_related("release_session").order_by("order", "id")[:MAX_MATERIALS]:
        released = "released" if m.is_released(now) else "not released yet"
        lines.append(f"Material ({m.kind}): {_pick(m.title_en, m.title_ar, lang)} | {m.visibility} | {released} [material:{m.pk}]")

    kept, size = [], 0
    for line in lines:
        size += len(line) + 1
        if size > MAX_CONTEXT_CHARS:
            break
        kept.append(line)
    return f"{DATA_NOTE}\n<data name=\"cohort\">\n" + "\n".join(kept) + "\n</data>"


def system_prompt(user, cohort, now=None, lang="en"):
    return f"{STAFF_PROMPT}\n\n{build(user, cohort, now=now, lang=lang)}"
