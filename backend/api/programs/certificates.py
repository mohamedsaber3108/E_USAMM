"""Program certificate evaluator (ADR-P10-002).

Reads progress only. Issues at most one certificate per user and program.
services.recompute() calls issue_if_earned() when it finds a completed
enrollment, so a certificate appears the moment the program is done.
"""
from django.db import IntegrityError, transaction

from . import services
from .models import ProgramCertificate, ProgramEnrollment


def sim_verified_ok(enrollment):
    """Stub until P04 T8 (SimulationCertificate) and P13B T6 are merged.

    shortcut: always denies, so a program that sets requires_sim_verified
    never issues. Replace with the real check once those PRs are on main.
    """
    return False


def _existing(enrollment):
    return ProgramCertificate.objects.filter(
        user=enrollment.user, program=enrollment.program, cohort_id=enrollment.cohort_id
    ).first()


def issue_if_earned(enrollment):
    """Issue the certificate for an enrollment that is already completed.

    Does not recompute (recompute calls this). Idempotent: an existing row,
    revoked or not, is returned and never replaced.
    """
    existing = _existing(enrollment)
    if existing:
        return existing
    if enrollment.status != ProgramEnrollment.STATUS_COMPLETED:
        return None
    if (enrollment.program.completion_rules or {}).get("requires_sim_verified") and not sim_verified_ok(enrollment):
        return None
    try:
        with transaction.atomic():
            return ProgramCertificate.objects.create(
                user=enrollment.user, program=enrollment.program, enrollment=enrollment,
                cohort_id=enrollment.cohort_id,
                # P19-A9-T1: the program's default template, or NULL when it has none.
                template_id=enrollment.program.certificate_template_id,
            )
    except IntegrityError:
        # Another request issued it first.
        return _existing(enrollment)


def evaluate_certificate(enrollment):
    """Return the ProgramCertificate for this enrollment, or None if not earned.

    A second call returns the same row. A revoked row is still returned
    (check is_valid); it is never re-issued.
    """
    existing = _existing(enrollment)
    if existing:
        return existing
    if enrollment.status == ProgramEnrollment.STATUS_DROPPED:
        return None
    # recompute() issues the certificate when the enrollment is complete.
    enrollment = services.recompute(enrollment)
    return _existing(enrollment)
