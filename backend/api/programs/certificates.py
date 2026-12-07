"""Program certificate evaluator (ADR-P10-002).

Reads progress only. Issues at most one certificate per user and program.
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


def evaluate_certificate(enrollment):
    """Return the ProgramCertificate for this enrollment, or None if not earned.

    A second call returns the same row. A revoked row is still returned
    (check is_valid); it is never re-issued.
    """
    existing = ProgramCertificate.objects.filter(user=enrollment.user, program=enrollment.program).first()
    if existing:
        return existing
    if enrollment.status == ProgramEnrollment.STATUS_DROPPED:
        return None
    enrollment = services.recompute(enrollment)
    if enrollment.status != ProgramEnrollment.STATUS_COMPLETED:
        return None
    if (enrollment.program.completion_rules or {}).get("requires_sim_verified") and not sim_verified_ok(enrollment):
        return None
    try:
        with transaction.atomic():
            return ProgramCertificate.objects.create(
                user=enrollment.user, program=enrollment.program, enrollment=enrollment
            )
    except IntegrityError:
        return ProgramCertificate.objects.filter(user=enrollment.user, program=enrollment.program).first()
