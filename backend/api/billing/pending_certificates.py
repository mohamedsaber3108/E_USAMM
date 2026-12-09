"""P13B-S2-T06: never lose a certificate a learner is owed.

record_denial() is called by the certificate service when the entitlement check denies.
resolve_for_user() is called after a grant, override or subscription is saved (signals.py)
and by the management command issue_pending_certificates.
"""

import logging

from django.db import transaction
from django.utils import timezone

logger = logging.getLogger(__name__)

MESSAGE_EN = (
    "Your course is complete. Your certificate is waiting for your plan. "
    "It will be issued automatically when your plan includes certificates."
)
MESSAGE_AR = (
    "لقد أكملت الدورة. شهادتك بانتظار خطتك. "
    "ستصدر تلقائيا عندما تشمل خطتك الشهادات."
)


def record_denial(user, course, reason):
    """One row per learner and course. A second denial updates the reason and re-opens it."""
    from api.billing.models import PendingCertificate

    row, created = PendingCertificate.objects.get_or_create(
        user=user, course=course, defaults={"reason": str(reason)[:40]}
    )
    if not created:
        row.reason = str(reason)[:40]
        row.resolved_at = None
        row.save(update_fields=["reason", "resolved_at", "updated_at"])
    return row


def pending_payload():
    return {"pending_plan": True, "message_en": MESSAGE_EN, "message_ar": MESSAGE_AR}


def resolve_for_user(user):
    """Issue every pending certificate of this learner that is now allowed. Returns the number issued."""
    from api.billing.errors import EntitlementDenied
    from api.billing.models import PendingCertificate
    from api.courses.models import CourseEnrollment
    from services.certificate_service import get_certificate_service

    issued = 0
    rows = PendingCertificate.objects.filter(user=user, resolved_at__isnull=True).select_related("course")
    for row in rows:
        try:
            enrollment = CourseEnrollment.objects.filter(user=user, course=row.course).first()
            cert = get_certificate_service().generate_certificate(user=user, course=row.course, enrollment=enrollment)
        except EntitlementDenied:
            continue  # still not allowed; the row stays open
        except Exception:
            logger.exception("pending certificate issue failed for user %s course %s", user.pk, row.course_id)
            continue
        if cert is not None:
            row.resolved_at = timezone.now()
            row.certificate = cert
            row.save(update_fields=["resolved_at", "certificate", "updated_at"])
            issued += 1
    return issued


def resolve_after_commit(user_id):
    """Signal helper: run after the grant is committed. Never raises into the grant path."""
    from django.contrib.auth import get_user_model
    from api.billing.models import PendingCertificate

    def run():
        try:
            if not PendingCertificate.objects.filter(user_id=user_id, resolved_at__isnull=True).exists():
                return
            user = get_user_model().objects.filter(pk=user_id).first()
            if user:
                resolve_for_user(user)
        except Exception:
            logger.exception("pending certificate resolve failed for user %s", user_id)

    transaction.on_commit(run)
