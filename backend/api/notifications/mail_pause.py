"""C8: pause and resume of mail, audited.

Outbox rows: outbox.release asks holds(row) before it sends. A held row keeps its status
(queued or pending_approval), so nothing is dropped and the next release after resume sends it.
Direct sends (NotificationService.send_email_with_retry and the send_email_in_background job)
ask direct_held(category): a global pause stops them. They are not stored, so a direct mail
stopped by a pause is NOT queued for later; the caller sees False (or 0).
Security mail is never paused: see SECURITY_CATEGORIES (the one place that defines the set).
"""

from django.db import IntegrityError, transaction
from django.db.models import Q
from django.utils import timezone

from api.core.audit import record

from .models import OutboxEmail
from .models_campaign import CampaignRecipient
from .models_pause import MailPause

SCOPES = tuple(s for s, _ in MailPause.SCOPES)
HELD_STATUSES = ("queued", "pending_approval")
REASON_MAX = 200
# Mail in these categories is ALWAYS sent, paused or not: password reset, email verification,
# MFA and step-up codes, account security notices. Match is exact and case-sensitive.
SECURITY_CATEGORIES = frozenset({
    "password_reset", "email_verification", "mfa_code", "step_up_code", "account_security", "security",
})


def is_security(category):
    return category in SECURITY_CATEGORIES


def _check(scope, target_id):
    if scope not in SCOPES:
        raise ValueError("scope")
    return 0 if scope == "global" else int(target_id or 0)


def pause(scope, user, reason, target_id=0, request=None):
    """Start a pause. Returns (MailPause, created). A second pause on the same target is a no-op."""
    target_id = _check(scope, target_id)
    if scope != "global" and not target_id:
        raise ValueError("target_id")
    reason = reason or ""
    if len(reason) > REASON_MAX:
        raise ValueError("reason")
    with transaction.atomic():
        row = MailPause.objects.select_for_update().filter(scope=scope, target_id=target_id, active=True).first()
        if row is not None:
            return row, False
        try:
            with transaction.atomic():  # savepoint: a concurrent create must not poison the outer block
                row = MailPause.objects.create(scope=scope, target_id=target_id, reason=reason, paused_by=user)
        except IntegrityError:
            return MailPause.objects.get(scope=scope, target_id=target_id, active=True), False
        record(user, "mail_pause", "MailPause", object_id=row.pk, object_repr=str(row),
               changes={"scope": scope, "target_id": target_id}, request=request, reason=reason)
    return row, True


def resume(scope, user, target_id=0, request=None, reason=""):
    """End a pause. Returns (MailPause or None, held count for this scope). Held mail is kept, not sent here."""
    target_id = _check(scope, target_id)
    reason = reason or ""
    if len(reason) > REASON_MAX:
        raise ValueError("reason")
    with transaction.atomic():
        row = MailPause.objects.select_for_update().filter(scope=scope, target_id=target_id, active=True).first()
        if row is None:
            return None, 0
        row.active, row.resumed_by, row.resumed_at = False, user, timezone.now()
        row.save(update_fields=["active", "resumed_by", "resumed_at"])
        record(user, "mail_resume", "MailPause", object_id=row.pk, object_repr=str(row),
               changes={"scope": scope, "target_id": target_id, "paused_reason": row.reason},
               request=request, reason=reason)
    return row, held_count(scope, target_id)


def active():
    return MailPause.objects.filter(active=True)


def global_paused():
    return MailPause.objects.filter(active=True, scope="global").exists()


class _PausedResult:
    """Falsy result of send_email_with_retry for an outbox send stopped by a pause.

    It is False for any caller that only tests the result; outbox.release compares with
    `is PAUSED` and puts the row back to held instead of marking it failed.
    """

    def __bool__(self):
        return False

    def __repr__(self):
        return "PAUSED"


PAUSED = _PausedResult()


class PausedError(Exception):
    """A direct mail arrived during a pause and cannot be stored as an outbox row."""


def hold_direct(recipients, subject, html_content, text_content, category, user=None, from_email=None):
    """Store direct mail as held outbox rows (status queued) so resume sends each one once.

    An outbox row has one user and sends from the default sender. A mail that does not fit
    (no account for the address, a custom sender, a subject over 200 characters, a
    never-auto category) raises PausedError and nothing is stored. Returns the rows.
    """
    import uuid
    from django.conf import settings
    from django.contrib.auth import get_user_model

    from . import outbox

    if from_email and from_email != getattr(settings, "DEFAULT_FROM_EMAIL", None):
        raise PausedError("mail is paused and this mail has its own sender: it cannot be held")
    if outbox.never_auto(category) or len(subject or "") > 200:
        raise PausedError("mail is paused and this mail cannot be stored as an outbox row")
    users = []
    for addr in recipients:
        if user is not None and (user.email or "").lower() == (addr or "").lower():
            users.append(user)
            continue
        found = list(get_user_model().objects.filter(email__iexact=addr)[:2])
        if len(found) != 1:
            raise PausedError("mail is paused and the recipient is not one account: it cannot be held")
        users.append(found[0])
    return [
        outbox.enqueue(u, category, subject, html_content, text_content or "", mode="auto",
                       idempotency_key=f"held:{uuid.uuid4().hex}")
        for u in users
    ]


def direct_held(category):
    """True when a direct (not stored) send of this category must stop now."""
    return not is_security(category) and global_paused()


def paused_mailbox_ids():
    return set(active().filter(scope="mailbox").values_list("target_id", flat=True))


def held_count(scope="global", target_id=0, exclude_category=None):
    """Held outbox rows covered by this scope (global: all of them)."""
    rows = OutboxEmail.objects.filter(status__in=HELD_STATUSES)
    if exclude_category:
        rows = rows.exclude(category=exclude_category)
    if scope == "global":
        return rows.count()
    link = Q(campaign_id=target_id) if scope == "campaign" else Q(campaign__mailbox_id=target_id)
    ids = CampaignRecipient.objects.filter(link, outbox__isnull=False).values("outbox_id")
    return rows.filter(pk__in=ids).count()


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
