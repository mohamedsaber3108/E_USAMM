"""P20-A2 / P24-A3: send one mail through the mailbox pool (flag MAILBOX_POOLS_ENABLED).

Called from NotificationService.send_email_with_retry after the allowlist block.
Returns True (sent), or None (nothing sent here: flag off, no mailbox fits, or the
send failed). On None the caller goes on with its old path (Gmail singleton, then
SES), so a pool problem never stops mail. Only mailboxes with a pool name are used.
The caller writes the EmailLog row; this module never logs addresses or secrets.
"""
import logging

from django.conf import settings
from django.core.cache import cache
from django.db import transaction
from django.utils import timezone

from services import mailbox_pool
from services.mailbox_schedule import quota_day
from services.mailbox_adapters import OutMessage, get_adapter

logger = logging.getLogger(__name__)


def pools_enabled():
    return bool(getattr(settings, "MAILBOX_POOLS_ENABLED", False))


def pick_mailbox(category, now=None):
    """The GmailAccount to use now, or None."""
    from api.core.models import GmailAccount

    now = now or timezone.now()
    from api.notifications import mail_pause

    boxes = {  # C8: a mailbox under a mail pause is not picked
        b.pk: b
        for b in GmailAccount.objects.filter(is_active=True).exclude(pool="").exclude(pk__in=mail_pause.paused_mailbox_ids())
    }
    if not boxes:
        return None
    last = max((b for b in boxes.values() if b.last_used), key=lambda b: b.last_used, default=None)
    chosen = mailbox_pool.select(
        [mailbox_pool.to_candidate(b, now) for b in boxes.values()],
        category=category, now=now,
        global_pause=bool(getattr(settings, "MAILBOX_GLOBAL_PAUSE", False)),
        last_used_id=last.pk if last else None,
    )
    return boxes.get(chosen)


def _count_sent(box, now):
    from api.core.models import GmailAccount

    with transaction.atomic():
        row = GmailAccount.objects.select_for_update().get(pk=box.pk)
        day = quota_day(row.schedule, now)  # same zone as the schedule (Africa/Cairo default)
        if row.last_sent_date != day:
            row.sent_today = 0
        row.sent_today += 1
        row.last_sent_date = day
        row.last_used = now
        row.last_error = ""
        row.save(update_fields=["sent_today", "last_sent_date", "last_used", "last_error", "updated_at"])


SENT_TTL = 7 * 24 * 3600


def _cache_key(key):
    return f"mailbox-sent:{key}"


def _remember(key, box_id, message_id):
    """Record that the provider accepted this message (box id and provider message id)."""
    if not key:
        return
    try:
        cache.set(_cache_key(key), {"box": box_id, "message_id": message_id or ""}, SENT_TTL)
    except Exception as exc:
        logger.warning("Mailbox sent-marker not stored: %s", type(exc).__name__)


def try_pool_send(to_email, subject, html_content, text_content, category,
                  adapter_fakes=None, key=""):
    """Returns (True, mailbox_id) when sent, else (None, None).

    `key` is the message key (for example the outbox row). A key already accepted by a
    provider returns True without sending again. Once a provider accepts, this function
    returns True even if counting or recording fails.
    """
    if not pools_enabled():
        return None, None
    try:
        if key:
            seen = cache.get(_cache_key(key))
            if seen:
                return True, seen.get("box")
        now = timezone.now()
        box = pick_mailbox(category, now)
        if box is None:
            return None, None
        result = get_adapter(box, **(adapter_fakes or {})).send(
            OutMessage(to=to_email, subject=subject, body=text_content or html_content,
                       html_body=html_content or "")
        )
        if not result.ok:
            type(box).objects.filter(pk=box.pk).update(last_error=result.error[:300])
            return None, None
    except Exception as exc:  # before acceptance: the old path may still send
        logger.warning("Mailbox pool send skipped: %s", type(exc).__name__)
        return None, None
    # The provider accepted the mail. From here nothing may make the caller send again.
    _remember(key, box.pk, result.message_id)
    try:
        _count_sent(box, now)
    except Exception as exc:
        logger.warning("Mailbox send counted late (count failed): %s", type(exc).__name__)
    return True, box.pk
