"""C8: pause and resume of outbox sends, audited.

outbox.release asks holds(row) before it sends. A held row keeps its status (queued or
pending_approval), so nothing is dropped and the next release_ready after resume sends it.
"""

from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from api.core.audit import record

from .models import OutboxEmail
from .models_campaign import CampaignRecipient
from .models_pause import MailPause

SCOPES = tuple(s for s, _ in MailPause.SCOPES)
HELD_STATUSES = ("queued", "pending_approval")


def _check(scope, target_id):
    if scope not in SCOPES:
        raise ValueError("scope")
    return 0 if scope == "global" else int(target_id or 0)


def pause(scope, user, reason, target_id=0, request=None):
    """Start a pause. Returns (MailPause, created). A second pause on the same target is a no-op."""
    target_id = _check(scope, target_id)
    if scope != "global" and not target_id:
        raise ValueError("target_id")
    with transaction.atomic():
        row = MailPause.objects.select_for_update().filter(scope=scope, target_id=target_id, active=True).first()
        if row is not None:
            return row, False
        row = MailPause.objects.create(
            scope=scope, target_id=target_id, reason=(reason or "")[:200], paused_by=user
        )
        record(user, "mail_pause", "MailPause", object_id=row.pk, object_repr=str(row),
               changes={"scope": scope, "target_id": target_id}, request=request, reason=reason or "")
    return row, True


def resume(scope, user, target_id=0, request=None):
    """End a pause. Returns (MailPause or None, held_count). Held mail is kept, not sent here."""
    target_id = _check(scope, target_id)
    with transaction.atomic():
        row = MailPause.objects.select_for_update().filter(scope=scope, target_id=target_id, active=True).first()
        if row is None:
            return None, 0
        row.active, row.resumed_by, row.resumed_at = False, user, timezone.now()
        row.save(update_fields=["active", "resumed_by", "resumed_at"])
        record(user, "mail_resume", "MailPause", object_id=row.pk, object_repr=str(row),
               changes={"scope": scope, "target_id": target_id}, request=request, reason=row.reason)
    return row, held_count()


def active():
    return MailPause.objects.filter(active=True)


def global_paused():
    return MailPause.objects.filter(active=True, scope="global").exists()


def held_count():
    return OutboxEmail.objects.filter(status__in=HELD_STATUSES).count()


def holds(row):
    """True when an active pause covers this outbox row."""
    pauses = list(active().values_list("scope", "target_id"))
    if not pauses:
        return False
    if any(scope == "global" for scope, _ in pauses):
        return True
    campaigns = {t for s, t in pauses if s == "campaign"}
    mailboxes = {t for s, t in pauses if s == "mailbox"}
    return CampaignRecipient.objects.filter(outbox_id=row.pk).filter(
        Q(campaign_id__in=campaigns) | Q(campaign__mailbox_id__in=mailboxes)
    ).exists()
