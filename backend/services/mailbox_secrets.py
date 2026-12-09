"""P20-A2-T2: write a mailbox credential (encrypt, audit, alert). No sending here.

The secret is never returned, logged, or put in an audit row or an alert mail.
Only the fingerprint is shown. Call from a view that already checked Super Admin
and step-up.
"""
import logging
import os

from django.conf import settings
from django.core.mail import send_mail
from django.db import transaction

from api.core import audit
from api.core.models import GmailAccount

logger = logging.getLogger(__name__)


def _alert_recipients():
    raw = os.environ.get("MAILBOX_ALERT_EMAIL", "")
    found = [a.strip() for a in raw.split(",") if a.strip()]
    if found:
        return found
    from django.contrib.auth import get_user_model

    qs = get_user_model().objects.filter(is_superuser=True, is_active=True)
    return [e for e in qs.values_list("email", flat=True) if e]


def _send_alert(mailbox_id, mailbox_name, op, fingerprint, actor_email):
    """Alert through Django mail (SES in production), never through the mailbox being changed."""
    try:
        recipients = _alert_recipients()
        if not recipients:
            logger.warning("Mailbox credential alert: no recipient configured (mailbox %s)", mailbox_id)
            return
        send_mail(
            subject="Mailbox credential changed",
            message=(
                f"Mailbox: {mailbox_name} (id {mailbox_id})\n"
                f"Action: {op}\nBy: {actor_email}\nFingerprint: {fingerprint}\n"
                "If this was not you, rotate the credential and check the audit log."
            ),
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=recipients,
            fail_silently=False,
        )
    except Exception:  # alert failure must not undo the change; no addresses in the log
        logger.error("Mailbox credential alert failed (mailbox %s)", mailbox_id, exc_info=False)


def write_credential(request, mailbox_id, secret, reason):
    """Encrypt and store `secret` on the mailbox. Returns the saved row.

    Raises GmailAccount.DoesNotExist, ValidationError (bad secret) or
    SecretBoxUnavailable (no master key). On any error nothing is saved.
    The audit row is written in the same transaction (fail closed).
    """
    with transaction.atomic():
        box = GmailAccount.objects.select_for_update().get(pk=mailbox_id)
        op = "rotate" if box.has_secret else "set"
        box.set_secret(secret)
        box.save(update_fields=["secret_ciphertext", "secret_fingerprint", "updated_at"])
        audit.record(
            request.user,
            "update",
            "GmailAccount",
            object_id=box.pk,
            object_repr=f"mailbox {box.pk} ({box.provider})",
            changes={"op": f"credential_{op}", "provider": box.provider,
                     "fingerprint": box.secret_fingerprint},
            request=request,
            reason=reason,
        )
        name, fp, actor = box.name, box.secret_fingerprint, getattr(request.user, "email", "")
        transaction.on_commit(lambda: _send_alert(box.pk, name, op, fp, actor))
    return box
