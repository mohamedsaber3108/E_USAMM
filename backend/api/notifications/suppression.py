"""Bounce and complaint handling (P20-A3-T8).

A hard bounce or a complaint puts the address on the suppression list. A suppressed
address gets no engagement mail (the outbox and the send path both check). Account and
security mail is not touched. A soft bounce is only logged, and never suppresses.
A complaint also turns off every engagement category for that user (a consent record each).
"""

import logging

from django.utils import timezone

from .models import EmailLog, EmailSuppression

logger = logging.getLogger(__name__)

HARD = "hard_bounce"
SOFT = "soft_bounce"
COMPLAINT = "complaint"
KINDS = (HARD, SOFT, COMPLAINT)


def _norm(email):
    return (email or "").strip().lower()


def is_suppressed(email):
    e = _norm(email)
    return bool(e) and EmailSuppression.objects.filter(email=e).exists()


def process_event(email, kind, provider_id=""):
    """Handle one bounce or complaint event. Returns True when the address is now suppressed."""
    from api.users.models import User

    from . import unsubscribe

    if kind not in KINDS:
        raise ValueError(f"unknown event kind: {kind!r}")
    e = _norm(email)
    if not e:
        return False
    user = User.objects.filter(email__iexact=e).first()
    log = EmailLog.objects.filter(recipient_email__iexact=e).order_by("-created_at").first()
    if provider_id:
        log = EmailLog.objects.filter(provider_id=provider_id).first() or log
    if log is not None:
        log.status = "bounced"
        log.error_message = f"{kind}"[:200]
        log.save(update_fields=["status", "error_message"])
    if kind == SOFT:
        return is_suppressed(e)
    EmailSuppression.objects.get_or_create(
        email=e, defaults=dict(user=user, reason=kind, provider_id=(provider_id or "")[:200])
    )
    if kind == COMPLAINT and user is not None:
        for category in unsubscribe.CATEGORY_FIELDS:
            unsubscribe.record_choice(user, category, False, "email_complaint")
    mark_suppressed_rows(e)
    logger.info("Address suppressed (reason=%s)", kind)
    return True


def mark_suppressed_rows(email):
    """Cancel mail still waiting in the outbox for this address."""
    from .models import OutboxEmail

    return OutboxEmail.objects.filter(
        user__email__iexact=_norm(email), status__in=("draft", "pending_approval", "queued")
    ).update(status="suppressed", error_message="address suppressed", updated_at=timezone.now())
