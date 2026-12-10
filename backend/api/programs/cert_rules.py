"""P19-A9-T3 / P19-A6-T5: certificate issue rules, batch preview and approval, revoke, overview.

Reads server state only (attendance rows, submissions, released grades through the assessment
gate). Nothing here reads a request value to decide eligibility. No email is sent.
"""
from django.db import transaction
from django.db.models import Count, Q
from django.utils import timezone

from . import flags
from .models import (
    Cohort, ProgramCertificate, ProgramEnrollment, ProgramSession, SeatAssignment, SeatPool,
    SessionAttendance, Sponsor, Submission,
)
from .models_assignment import Assignment
from .models_certrules import CertificateRule
from .models_material import ProgramMaterial

# A sponsor group smaller than this is not shown as numbers (privacy), only as "suppressed".
MIN_GROUP_SIZE = 5
MAX_BATCH = 200


# Reason code -> (English, Arabic). Every reason the API returns has both.
REASON_TEXT = {
    "not_completed": ("The learner has not completed the program.", "لم يُكمل المتعلم البرنامج."),
    "sim_verified": ("The program needs a verified simulation first.", "يتطلب البرنامج محاكاة موثّقة أولاً."),
    "attendance": ("Attendance is below the required percent.", "نسبة الحضور أقل من المطلوب."),
    "assignments": ("Not every assignment is submitted.", "لم تُسلَّم كل الواجبات."),
    "exam": ("The final exam is not passed.", "لم يُجتز الاختبار النهائي."),
    "not_enrolled": ("The learner is not in this cohort.", "المتعلم ليس في هذه الدفعة."),
    "already_issued": ("A certificate already exists.", "الشهادة موجودة بالفعل."),
}


def reason_labels(codes):
    return [{"code": c, "en": REASON_TEXT[c][0], "ar": REASON_TEXT[c][1]} for c in codes if c in REASON_TEXT]


class CertError(Exception):
    def __init__(self, code, detail, detail_ar, status=400):
        super().__init__(detail)
        self.code, self.detail, self.detail_ar, self.status = code, detail, detail_ar, status


def active_rule(cohort_id):
    """The rule that applies, or None (flag off, no cohort, no rule: old behaviour)."""
    if cohort_id is None or not flags.cert_rules_enabled():
        return None
    return CertificateRule.objects.filter(cohort_id=cohort_id).first()


def attendance_percent(user, cohort_id):
    """Present sessions as a percent of the cohort's published, not cancelled sessions. No sessions: 100."""
    sessions = list(
        ProgramSession.objects.filter(cohort_id=cohort_id, is_published=True, is_cancelled=False).values_list("pk", flat=True)
    )
    if not sessions:
        return 100.0
    present = SessionAttendance.objects.filter(
        user=user, session_id__in=sessions, status=SessionAttendance.STATUS_PRESENT
    ).count()
    return round(present * 100 / len(sessions), 1)


def _assignments_done(user, cohort_id):
    ids = list(
        Assignment.objects.filter(
            cohort_id=cohort_id, kind=Assignment.KIND_ASSIGNMENT, visibility__in=ProgramMaterial.LEARNER_VISIBLE
        ).values_list("pk", flat=True)
    )
    if not ids:
        return True
    done = set(Submission.objects.filter(user=user, assignment_id__in=ids).values_list("assignment_id", flat=True))
    return set(ids) == done


def check(enrollment, rule):
    """(ok, reasons). Reasons are codes: attendance, assignments, exam, not_completed."""
    from . import assessment  # lazy: the assessment module pulls in the AI services

    from .certificates import sim_verified_blocks  # lazy: certificates imports this module

    reasons = []
    if enrollment.status != ProgramEnrollment.STATUS_COMPLETED:
        reasons.append("not_completed")
    # Same program rule issue_if_earned enforces, so approval never issues what the automatic path refuses.
    if sim_verified_blocks(enrollment):
        reasons.append("sim_verified")
    cohort_id = enrollment.cohort_id
    if rule.min_attendance_percent and attendance_percent(enrollment.user, cohort_id) < rule.min_attendance_percent:
        reasons.append("attendance")
    if rule.require_assignments and not _assignments_done(enrollment.user, cohort_id):
        reasons.append("assignments")
    if rule.require_exam and not assessment.final_assessment_check(enrollment):
        reasons.append("exam")
    return not reasons, reasons


# What a learner reads when a finished program has no certificate yet (plain words, no staff terms).
LEARNER_HOLD_TEXT = {
    "awaiting_approval": ("Your certificate is waiting for a staff check.", "شهادتك بانتظار مراجعة الطاقم."),
    "sim_verified": ("The program needs a verified simulation first.", "يتطلب البرنامج محاكاة موثّقة أولاً."),
    "attendance": ("Your attendance is below what the program needs.", "نسبة حضورك أقل من المطلوب في البرنامج."),
    "assignments": ("Some assignments are not handed in yet.", "لم تُسلّم بعض الواجبات بعد."),
    "exam": ("The final exam is not passed yet.", "لم تجتز الاختبار النهائي بعد."),
}


def hold_for(enrollment):
    """For the learner's own enrolment: why a finished program has no certificate yet, or None.

    Only when the flag is on, the cohort has a rule, the learner completed and no certificate exists.
    """
    if enrollment.status != ProgramEnrollment.STATUS_COMPLETED:
        return None
    rule = active_rule(enrollment.cohort_id)
    if rule is None:
        return None
    if ProgramCertificate.objects.filter(
        user_id=enrollment.user_id, program_id=enrollment.program_id, cohort_id=enrollment.cohort_id
    ).exists():
        return None
    ok, reasons = check(enrollment, rule)
    if ok and not rule.require_approval:
        return None
    codes = [c for c in reasons if c in LEARNER_HOLD_TEXT] or ["awaiting_approval"]
    return {"reasons": [{"code": c, "en": LEARNER_HOLD_TEXT[c][0], "ar": LEARNER_HOLD_TEXT[c][1]} for c in codes]}


def preview(cohort):
    """Completed learners of the cohort with no certificate yet: who is eligible, and why not for the rest."""
    rule = CertificateRule.objects.filter(cohort=cohort).first()
    if rule is None:
        raise CertError("no_rule", "This cohort has no certificate rule.", "لا توجد قاعدة شهادة لهذه الدفعة.", 404)
    have = set(ProgramCertificate.objects.filter(cohort=cohort).values_list("user_id", flat=True))
    rows = []
    qs = ProgramEnrollment.objects.filter(cohort=cohort).exclude(status=ProgramEnrollment.STATUS_DROPPED)
    for e in qs.select_related("user", "program").order_by("user_id")[:500]:
        if e.user_id in have:
            continue
        ok, reasons = check(e, rule)
        rows.append({
            "user": e.user_id, "email": e.user.email, "eligible": ok, "reasons": reasons,
            "reason_labels": reason_labels(reasons),
        })
    return {"rule": rule_data(rule), "rows": rows, "eligible": sum(1 for r in rows if r["eligible"])}


def rule_data(rule):
    return {
        "cohort": rule.cohort_id, "min_attendance_percent": rule.min_attendance_percent,
        "require_assignments": rule.require_assignments, "require_exam": rule.require_exam,
        "require_approval": rule.require_approval,
    }


def approve(cohort, user_ids, approver):
    """Issue certificates for the listed learners if each is eligible now. Returns (issued_ids, skipped).

    The approver can never be in the list. A learner who is not eligible, already has a certificate,
    or is not in the cohort is skipped with a reason, and nothing is created for them.
    """
    from .certificates import _create

    rule = CertificateRule.objects.filter(cohort=cohort).first()
    if rule is None:
        raise CertError("no_rule", "This cohort has no certificate rule.", "لا توجد قاعدة شهادة لهذه الدفعة.", 404)
    if approver.pk in user_ids:
        raise CertError("self_approval", "You cannot approve your own certificate.", "لا يمكنك اعتماد شهادتك بنفسك.", 403)
    issued, skipped = [], []
    with transaction.atomic():
        for uid in user_ids:
            e = (
                ProgramEnrollment.objects.select_for_update()
                .filter(cohort=cohort, user_id=uid)
                .exclude(status=ProgramEnrollment.STATUS_DROPPED)
                .select_related("user", "program").first()
            )
            if e is None:
                skipped.append({"user": uid, "reason": "not_enrolled", "reason_labels": reason_labels(["not_enrolled"])})
                continue
            if ProgramCertificate.objects.filter(user_id=uid, program=e.program, cohort=cohort).exists():
                skipped.append({"user": uid, "reason": "already_issued", "reason_labels": reason_labels(["already_issued"])})
                continue
            ok, reasons = check(e, rule)
            if not ok:
                skipped.append({"user": uid, "reason": ",".join(reasons), "reason_labels": reason_labels(reasons)})
                continue
            _create(e, approved_by=approver)
            issued.append(uid)
    return issued, skipped


def revoke(cert, reason):
    reason = (reason or "").strip() if isinstance(reason, str) else ""
    if not reason or len(reason) > 500:
        raise CertError("invalid_reason", "A reason of 1 to 500 characters is required.", "السبب مطلوب (من 1 إلى 500 حرف).")
    if cert.is_revoked:
        return False
    cert.revoke(reason)
    return True


def overview():
    """Staff only. One row per program with certificate counts, plus the sponsor aggregate."""
    programs = []
    from .models import Program

    for p in Program.objects.annotate(
        enrolled=Count("enrollments", filter=~Q(enrollments__status=ProgramEnrollment.STATUS_DROPPED), distinct=True),
        completed=Count("enrollments", filter=Q(enrollments__status=ProgramEnrollment.STATUS_COMPLETED), distinct=True),
        issued=Count("certificates", filter=Q(certificates__is_revoked=False), distinct=True),
        revoked=Count("certificates", filter=Q(certificates__is_revoked=True), distinct=True),
    ).order_by("id")[:500]:
        programs.append({
            "program": p.pk, "slug": p.slug, "title": p.title_en, "enrolled": p.enrolled,
            "completed": p.completed, "issued": p.issued, "revoked": p.revoked,
            "waiting": max(p.completed - p.issued - p.revoked, 0),
        })
    return {"programs": programs, "sponsors": sponsor_aggregate()}


def sponsor_aggregate():
    """Per sponsor: seats and completions. A group under MIN_GROUP_SIZE learners shows no numbers."""
    # Fixed number of queries (4), whatever the number of sponsors. A learner counts for a
    # sponsor in the cohort where the sponsor's seat was assigned.
    pairs = {}  # sponsor id -> set of (user id, cohort id)
    for sid, uid, cid in SeatAssignment.objects.filter(status=SeatAssignment.STATUS_ACTIVE).values_list(
        "pool__sponsor_id", "user_id", "pool__cohort_id"
    ):
        pairs.setdefault(sid, set()).add((uid, cid))
    all_users = {uid for s in pairs.values() for uid, _ in s}
    done = set(
        ProgramEnrollment.objects.filter(user_id__in=all_users, status=ProgramEnrollment.STATUS_COMPLETED)
        .values_list("user_id", "cohort_id")
    )
    certs = set(
        ProgramCertificate.objects.filter(user_id__in=all_users, is_revoked=False).values_list("user_id", "cohort_id")
    )
    out = []
    for s in Sponsor.objects.all()[:500]:
        mine = pairs.get(s.pk, set())
        learners = len({uid for uid, _ in mine})
        if learners < MIN_GROUP_SIZE:
            out.append({"sponsor": s.pk, "name": s.name, "suppressed": True, "min_group_size": MIN_GROUP_SIZE})
            continue
        out.append({
            "sponsor": s.pk, "name": s.name, "suppressed": False, "learners": learners,
            "completed": len(mine & done), "certificates": len(mine & certs),
        })
    return out
