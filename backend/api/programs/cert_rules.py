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

    reasons = []
    if enrollment.status != ProgramEnrollment.STATUS_COMPLETED:
        reasons.append("not_completed")
    cohort_id = enrollment.cohort_id
    if rule.min_attendance_percent and attendance_percent(enrollment.user, cohort_id) < rule.min_attendance_percent:
        reasons.append("attendance")
    if rule.require_assignments and not _assignments_done(enrollment.user, cohort_id):
        reasons.append("assignments")
    if rule.require_exam and not assessment.final_assessment_check(enrollment):
        reasons.append("exam")
    return not reasons, reasons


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
        rows.append({"user": e.user_id, "email": e.user.email, "eligible": ok, "reasons": reasons})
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
                skipped.append({"user": uid, "reason": "not_enrolled"})
                continue
            if ProgramCertificate.objects.filter(user_id=uid, program=e.program, cohort=cohort).exists():
                skipped.append({"user": uid, "reason": "already_issued"})
                continue
            ok, reasons = check(e, rule)
            if not ok:
                skipped.append({"user": uid, "reason": ",".join(reasons)})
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
    out = []
    for s in Sponsor.objects.all()[:500]:
        pools = SeatPool.objects.filter(sponsor=s)
        users = set(
            SeatAssignment.objects.filter(pool__in=pools, status=SeatAssignment.STATUS_ACTIVE).values_list("user_id", flat=True)
        )
        if len(users) < MIN_GROUP_SIZE:
            out.append({"sponsor": s.pk, "name": s.name, "suppressed": True, "min_group_size": MIN_GROUP_SIZE})
            continue
        cohort_ids = list(pools.values_list("cohort_id", flat=True))
        completed = ProgramEnrollment.objects.filter(
            user_id__in=users, cohort_id__in=cohort_ids, status=ProgramEnrollment.STATUS_COMPLETED
        ).count()
        certs = ProgramCertificate.objects.filter(user_id__in=users, cohort_id__in=cohort_ids, is_revoked=False).count()
        out.append({
            "sponsor": s.pk, "name": s.name, "suppressed": False, "learners": len(users),
            "completed": completed, "certificates": certs,
        })
    return out
