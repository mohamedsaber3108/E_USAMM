"""Engagement email Outbox with send modes (P20-A3 / A5).

Modes: off (nothing stored for sending), draft (kept, never sent), approve_each (one
ops.ApprovalRequest per mail), approve_batch (one request for a set of mails), auto.
Money, dispute, complaint, legal and sponsor mail is never auto: it is turned into
approve_each. Nobody approves their own request (ops.services.decide enforces it).
Sending still goes through NotificationService.send_email_with_retry, so the block
(EMAIL_REMINDERS_MARKETING_BLOCKED + EMAIL_UNSUBSCRIBE_LIVE), the opt-out check and the
unsubscribe headers apply to every release.
"""

import hashlib
import logging

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from api.ops import services as approvals

from . import mail_pause, suppression, timeline, unsubscribe
from .models import OutboxEmail

logger = logging.getLogger(__name__)

MODES = ("off", "draft", "approve_each", "approve_batch", "auto")
# A category that starts with one of these is never auto.
# C5b fix1: grade_dispute, deletion and crisis added so every inbox never-auto category is blocked here too.
NEVER_AUTO_PREFIXES = ("money", "payment", "refund", "dispute", "complaint", "legal", "sponsor",
                       "grade_dispute", "deletion", "crisis")


def never_auto(category):
    return (category or "").lower().startswith(NEVER_AUTO_PREFIXES)


def resolve_mode(category, requested=None):
    """The mode that really applies. Unknown becomes draft. Auto is refused for never-auto mail."""
    mode = (requested or getattr(settings, "EMAIL_OUTBOX_DEFAULT_MODE", "draft") or "draft").lower()
    if mode not in MODES:
        mode = "draft"
    if mode == "auto" and never_auto(category):
        mode = "approve_each"
    return mode


def _key(user, category, subject):
    digest = hashlib.sha256(subject.encode("utf-8")).hexdigest()[:16]
    return f"{category}:{user.pk}:{digest}:{timezone.now():%Y-%m-%d}"


def enqueue(user, category, subject, html_content, text_content="", mode=None,
            idempotency_key=None, requested_by=None):
    """Store one mail. Returns the OutboxEmail, or None when the mode is off.

    The same key returns the existing row, so a retry never makes a second mail.
    approve_each with requested_by opens its approval request now. Without requested_by
    (a scheduled task), the row waits as pending_approval until submit_for_approval.
    """
    mode = resolve_mode(category, mode)
    if mode == "off":
        return None
    status = {"draft": "draft", "auto": "queued"}.get(mode, "pending_approval")
    row, created = OutboxEmail.objects.get_or_create(
        idempotency_key=idempotency_key or _key(user, category, subject),
        defaults=dict(
            user=user, category=category, subject=(subject or "")[:200],
            html_content=html_content or "", text_content=text_content or "",
            mode=mode, status=status,
        ),
    )
    if created and mode == "approve_each" and requested_by is not None:
        submit_for_approval([row], requested_by)
    return row


def submit_for_approval(rows, requested_by):
    """One ApprovalRequest for the rows (one mode per call). Returns the request."""
    rows = list(rows)
    if not rows:
        raise ValidationError("No emails to approve.")
    if any(r.status != "pending_approval" or r.approval_id for r in rows):
        raise ValidationError("Only emails waiting for approval, with no request yet, can be submitted.")
    if len({r.mode for r in rows}) != 1:
        raise ValidationError("Submit one send mode at a time.")
    if rows[0].mode == "approve_each" and len(rows) != 1:
        raise ValidationError("approve_each is one request per email.")
    req = approvals.request(
        "other",
        {"outbox_ids": [r.pk for r in rows], "mode": rows[0].mode, "categories": sorted({r.category for r in rows})},
        requested_by,
        f"Send {len(rows)} engagement email(s), mode {rows[0].mode}",
    )
    OutboxEmail.objects.filter(pk__in=[r.pk for r in rows]).update(approval=req)
    for r in rows:
        r.approval = req
    return req


# Other apps register guards: callable(row) -> reason text (do not send) or None. They run at
# release time, so a switch turned off after the mail was stored still stops it.
RELEASE_GUARDS = []
# Categories that are not opt-in engagement mail but must still honour the suppression list.
SUPPRESSION_CATEGORIES = ("program",)


def _guard_reason(row):
    for guard in RELEASE_GUARDS:
        reason = guard(row)
        if reason:
            return reason
    return None


def _may_send(row):
    """True when the row's mode and approval allow a send right now."""
    if row.status == "queued":
        return row.mode == "auto" and not never_auto(row.category)
    if row.status == "pending_approval":
        return row.approval_id is not None and row.approval.status == "approved"
    return False


def release(row_id):
    """Send one row if allowed. Returns the final status. Safe to call twice: a sent row is skipped."""
    from services.notification_service import NotificationService, marketing_blocked

    with transaction.atomic():
        row = OutboxEmail.objects.select_for_update(of=("self",)).select_related("approval", "user").get(pk=row_id)
        if not _may_send(row):
            return row.status
        if mail_pause.holds(row):  # C8: a pause holds the row as it is; resume lets it go
            timeline.record_outbox(row, "mail_held")  # C3: one entry per row, never raises
            return row.status
        if row.user is None:
            row.status = "failed"
            row.error_message = "no user"
            row.save(update_fields=["status", "error_message", "updated_at"])
            return row.status
        reason = _guard_reason(row)
        if reason:
            row.status = "cancelled"
            row.error_message = reason[:200]
            row.save(update_fields=["status", "error_message", "updated_at"])
            return row.status
        if (
            unsubscribe.is_engagement(row.category) or row.category in SUPPRESSION_CATEGORIES
        ) and suppression.is_suppressed(row.user.email):
            row.status = "suppressed"
            row.error_message = "address suppressed"
            row.save(update_fields=["status", "error_message", "updated_at"])
            return row.status
        if marketing_blocked(row.category):
            row.status = "blocked"
            row.save(update_fields=["status", "updated_at"])
            return row.status
        row.status = "sending"
        row.save(update_fields=["status", "updated_at"])
    ok = NotificationService.send_email_with_retry(
        row.subject, row.user.email, row.html_content, row.text_content or None,
        user=row.user, tag=f"outbox:{row.pk}", category=row.category, from_outbox=True,
        idempotency_key=f"outbox:{row.pk}",
    )
    if ok is mail_pause.PAUSED:  # a pause landed after the claim: back to held, nothing failed
        row.status = "queued" if row.mode == "auto" else "pending_approval"
        row.error_message = ""
        row.save(update_fields=["status", "error_message", "updated_at"])
        timeline.record_outbox(row, "mail_held")  # C3
        return row.status
    row.status = "sent" if ok else "failed"
    row.sent_at = timezone.now() if ok else None
    row.error_message = "" if ok else "send failed or user opted out"
    row.save(update_fields=["status", "sent_at", "error_message", "updated_at"])
    if ok:
        timeline.record_outbox(row, "mail_sent")  # C3
    _close_approval(row)
    return row.status


def _close_approval(row):
    req = row.approval
    if req is None or req.status != "approved":
        return
    if not OutboxEmail.objects.filter(approval=req, status__in=("pending_approval", "sending")).exists():
        approvals.mark_executed(req, req.requested_by)


def requeue(row_id):
    """Put one failed or blocked row back so release can try again (campaign retry, C4b).

    Only an auto row (back to queued) or a row whose approval is still approved (back to
    pending_approval) can go again. Returns True when the row is ready to release.
    """
    with transaction.atomic():
        row = OutboxEmail.objects.select_for_update(of=("self",)).select_related("approval").get(pk=row_id)
        if row.status not in ("failed", "blocked"):
            return False
        if row.mode == "auto":
            row.status = "queued"
        elif row.approval_id and row.approval.status == "approved":
            row.status = "pending_approval"
        else:
            return False
        row.save(update_fields=["status", "updated_at"])
        return True


def release_ready(limit=100):
    """Release every auto-queued and approved row. Returns {status: count}.

    Campaign rows are skipped: campaign_engine.dispatch releases them within the mailbox
    limits and quiet hours.
    """
    from .models_campaign import CampaignRecipient

    campaign_rows = CampaignRecipient.objects.filter(outbox__isnull=False).values("outbox_id")
    ids = list(
        OutboxEmail.objects.filter(status__in=("queued", "pending_approval"))
        .exclude(pk__in=campaign_rows)
        .values_list("pk", flat=True)[:limit]
    )
    counts = {}
    for pk in ids:
        status = release(pk)
        counts[status] = counts.get(status, 0) + 1
    return counts
