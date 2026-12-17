"""C3 (A1-T9): write and read one learner's communication timeline.

Write side (called from the existing choke points, never changes what they do):
  record_outbox(row, kind)  outbox.release: "mail_sent" after a send, "mail_held" when a pause holds the row
  record_inbox(message)     inbox_fetch.store: "inbox_message", only for mail linked to a learner by a
                            verified address (link_state "address"); unverified, ambiguous and unknown stay off
Each write is idempotent (one entry per kind + source row) and never raises: a failed write is logged
with the exception class name only and the mail flow goes on. Staff recipients (digests) are not learners
and get no entry. Entries hold the subject only, never a body.

Read side: for_user(user) gives a queryset, newest first; present(entry) gives the dict the API returns.
Digest and pause events: a digest goes to staff, so it has no learner entry; a pause shows as "mail_held".

Retention: purge_inbox_entries(days) deletes inbox entries older than the days (INBOX_RETENTION_DAYS).
Outbox entries are kept until the account is deleted (CASCADE).
"""

import logging
from datetime import timedelta

from django.conf import settings
from django.db import IntegrityError, transaction
from django.utils import timezone

from .models_timeline import TimelineEntry

logger = logging.getLogger(__name__)

# EN / AR label for each kind. The API sends both, the page picks one.
LABELS = {
    "mail_sent": ("Mail sent", "تم إرسال بريد"),
    "mail_held": ("Mail held by a pause", "بريد موقوف مؤقتاً"),
    "inbox_message": ("Message received", "رسالة واردة"),
}


def _write(user, kind, source_type, source_id, summary, occurred_at, category=""):
    try:
        with transaction.atomic():  # savepoint: a failed write must not poison the caller's transaction
            entry, created = TimelineEntry.objects.get_or_create(
                kind=kind, source_type=source_type, source_id=source_id,
                defaults=dict(user=user, summary=(summary or "")[:300], category=(category or "")[:60],
                              occurred_at=occurred_at),
            )
        return entry if created else None
    except IntegrityError:
        return None
    except Exception as exc:
        logger.warning("timeline write failed: %s", type(exc).__name__)
        return None


def record_outbox(row, kind):
    """One entry for an outbox row that was sent or held. Not for staff or a missing user."""
    if kind not in ("mail_sent", "mail_held"):
        raise ValueError("kind")
    user = getattr(row, "user", None)
    if user is None or user.is_staff:
        return None
    when = (row.sent_at if kind == "mail_sent" else None) or timezone.now()
    return _write(user, kind, "outbox", row.pk, row.subject, when, row.category)


def record_inbox(message):
    """One entry for a stored inbox message, only when linked to a learner by a verified address."""
    if message.user_id is None or message.link_state != "address":
        return None
    return _write(message.user, "inbox_message", "inbox", message.pk, message.subject, message.received_at)


def for_user(user, kinds=None):
    qs = TimelineEntry.objects.filter(user=user)
    if kinds:
        qs = qs.filter(kind__in=kinds)
    return qs


def present(entry):
    en, ar = LABELS.get(entry.kind, (entry.kind, entry.kind))
    return {
        "id": entry.pk, "kind": entry.kind, "label_en": en, "label_ar": ar,
        "summary": entry.summary, "category": entry.category,
        "source_type": entry.source_type, "source_id": entry.source_id,
        "occurred_at": entry.occurred_at.isoformat(), "created_at": entry.created_at.isoformat(),
    }


def purge_inbox_entries(days=None, dry_run=False):
    """Delete inbox entries older than the retention days. Returns the count."""
    days = days if days is not None else getattr(settings, "INBOX_RETENTION_DAYS", 180)
    if days < 1:
        raise ValueError("days must be 1 or more")
    old = TimelineEntry.objects.filter(kind="inbox_message", occurred_at__lt=timezone.now() - timedelta(days=days))
    n = old.count()
    if not dry_run:
        old.delete()
    return n
