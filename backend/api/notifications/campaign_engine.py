"""P20 A3-T6 (C4b): manual campaign engine. No views, no URLs (C4c).

Two steps, both behind the campaign switch (settings.EMAIL_CAMPAIGNS_ENABLED, default False):

1. enqueue_campaign(campaign): segment -> recipients -> one CampaignRecipient and one
   OutboxEmail each. Run twice = same rows (idempotency key camp:<campaign>:<user>).
2. dispatch(campaign): release stored mail through outbox.release, limited by the mailbox
   hourly and daily limits, outside quiet hours (Africa/Cairo by default), with bounded
   retry and backoff.

The engine never sends by itself. outbox.release still applies the send mode, approval,
the marketing block, opt-out and suppression.
"""

import hashlib
import logging
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from django.conf import settings
from django.utils import timezone

from . import mail_templates, outbox, suppression, unsubscribe
from .models import OutboxEmail
from .models_campaign import CampaignRecipient

logger = logging.getLogger(__name__)

STARTABLE = ("approved", "scheduled", "sending")
DEFAULT_QUIET = (time(21, 0), time(8, 0))
BACKOFF_MINUTES = 5  # attempt n waits 5 * 4**(n-1) minutes: 5, 20, 80
DEFAULT_HOURLY_LIMIT = 100
BATCH_LIMIT = 500


def enabled():
    # Same test as the views: exactly True. "1", 1 or "true" do not turn it on.
    return getattr(settings, "EMAIL_CAMPAIGNS_ENABLED", False) is True


def mail_category(campaign):
    """Engagement categories keep their own opt-out. Anything else is a promotion."""
    return campaign.category if unsubscribe.is_engagement(campaign.category) else "promotion"


# ---- quiet hours -------------------------------------------------------------------

def _schedule(campaign):
    return getattr(campaign, "schedule", None) if campaign.pk else None


def in_quiet_hours(campaign, now):
    sched = _schedule(campaign)
    if sched is not None and not sched.quiet_hours_enabled:
        return False
    tz = ZoneInfo(sched.timezone if sched is not None and sched.timezone else "Africa/Cairo")
    start = (sched.quiet_start if sched is not None else None) or DEFAULT_QUIET[0]
    end = (sched.quiet_end if sched is not None else None) or DEFAULT_QUIET[1]
    local = now.astimezone(tz).time()
    if start <= end:
        return start <= local < end
    return local >= start or local < end  # window crosses midnight


# ---- throttle ----------------------------------------------------------------------

def _mailbox_sent(campaign, since):
    return CampaignRecipient.objects.filter(
        campaign__mailbox=campaign.mailbox, sent_at__gte=since
    ).count()


def remaining_capacity(campaign, now):
    """How many mails this campaign's mailbox may still send now (hourly and daily)."""
    mb = campaign.mailbox
    hourly = (mb.hourly_send_limit if mb is not None else None) or getattr(
        settings, "EMAIL_CAMPAIGN_HOURLY_LIMIT", DEFAULT_HOURLY_LIMIT
    )
    left = hourly - _mailbox_sent(campaign, now - timedelta(hours=1))
    if mb is not None and mb.daily_send_limit:
        cairo = now.astimezone(ZoneInfo("Africa/Cairo"))
        day_start = datetime.combine(cairo.date(), time(0, 0), tzinfo=cairo.tzinfo)
        left = min(left, mb.daily_send_limit - _mailbox_sent(campaign, day_start))
    return max(left, 0)


# ---- unsubscribe token (stored hashed) -----------------------------------------------

def _hash(raw):
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def issue_unsubscribe_link(recipient):
    """New signed link for this recipient. Only the hash is stored. Returns the full URL."""
    cat = mail_category(recipient.campaign)
    raw = unsubscribe.make_token(recipient.user_id, cat)
    recipient.unsubscribe_token_hash = _hash(raw)
    recipient.save(update_fields=["unsubscribe_token_hash", "updated_at"])
    from urllib.parse import quote

    base = str(getattr(settings, "EMAIL_UNSUBSCRIBE_BASE_URL", "")).rstrip("/")
    return f"{base}/api/v1/notifications/unsubscribe/{quote(raw, safe='')}/", raw


def verify_unsubscribe_token(raw):
    """Return the CampaignRecipient the token was issued for, or None.

    The signature and age must pass, and the stored hash must match (a token that was
    replaced by a newer one stops working).
    """
    parsed = unsubscribe.read_token(raw or "")
    if parsed is None:
        return None
    user_id, category = parsed
    rec = (
        CampaignRecipient.objects.select_related("campaign")
        .filter(user_id=user_id, unsubscribe_token_hash=_hash(raw))
        .first()
    )
    if rec is None or mail_category(rec.campaign) != category:
        return None
    return rec


def apply_unsubscribe(raw):
    """Verify the token, record the opt-out, mark the recipient. Returns True when applied."""
    rec = verify_unsubscribe_token(raw)
    if rec is None:
        return False
    unsubscribe.record_choice(
        rec.user, mail_category(rec.campaign), False, unsubscribe.SOURCE_LINK
    )
    rec.status = "unsubscribed"
    rec.save(update_fields=["status", "updated_at"])
    return True


# ---- step 1: segment -> recipients -> outbox ------------------------------------------

def _candidates(campaign, now):
    from services import segments

    from .automations import _users

    if campaign.segment is None:
        return _users().none()
    return _users().filter(pk__in=segments.build_queryset(campaign.segment.definition, now).values("pk"))


def _skip_reason(user, campaign):
    from .automations import skip_reason

    reason = skip_reason(user)
    if reason is None and not unsubscribe.is_opted_in(user, mail_category(campaign)):
        reason = "unsubscribed"
    if reason is None and suppression.is_suppressed(user.email):
        reason = "suppressed"
    return reason


def enqueue_campaign(campaign, now=None):
    """Create recipients and outbox rows. Returns {'enabled', 'stored', 'skipped': {reason: n}}."""
    result = {"enabled": enabled(), "stored": 0, "skipped": {}, "more": False}

    def skip(reason):
        result["skipped"][reason] = result["skipped"].get(reason, 0) + 1

    if not result["enabled"]:
        return result
    if campaign.status not in STARTABLE:
        skip("not_approved")
        return result
    tpl = mail_templates.latest(campaign.template_key)
    if tpl is None:
        skip("no_template")
        return result
    now = now or timezone.now()
    cat = mail_category(campaign)
    base = str(getattr(settings, "EMAIL_UNSUBSCRIBE_BASE_URL", "")).rstrip("/")
    # shortcut: scans the whole segment each run, add a cursor if segments pass ~100k.
    for user in _candidates(campaign, now).order_by("pk").iterator(chunk_size=BATCH_LIMIT):
        key = f"camp:{campaign.pk}:{user.pk}"
        rec, created = CampaignRecipient.objects.get_or_create(
            campaign=campaign, user=user, defaults={"idempotency_key": key}
        )
        if rec.outbox_id or rec.status not in ("pending",):
            continue  # already handled: a second run adds nothing
        reason = _skip_reason(user, campaign)
        if reason:
            rec.status = "unsubscribed" if reason == "unsubscribed" else (
                "suppressed" if reason == "suppressed" else "skipped")
            rec.error_message = reason
            rec.save(update_fields=["status", "error_message", "updated_at"])
            skip(reason)
            continue
        lang = getattr(user.profile, "language", "en")
        subject, html, text = mail_templates.render(tpl, lang, {
            "first_name": user.first_name or "", "app_url": base,
            "next_card_url": f"{base}/dashboard",
            "streak_days": getattr(user.profile, "current_streak", 0),
        })
        # The link in the body is the one whose hash is stored. add_footer reuses the existing
        # approved footer wording and does not add a second footer at release time.
        link, _raw = issue_unsubscribe_link(rec)
        html, text = unsubscribe.add_footer(user, cat, html, text, link=link)
        row = outbox.enqueue(
            user, cat, subject, html, text, mode=campaign.send_mode, idempotency_key=key
        )
        if row is None:
            rec.status = "skipped"
            rec.error_message = "mode_off"
            rec.save(update_fields=["status", "error_message", "updated_at"])
            skip("mode_off")
            continue
        rec.outbox = row
        rec.status = "queued"
        rec.save(update_fields=["outbox", "status", "updated_at"])
        result["stored"] += 1
        if result["stored"] >= BATCH_LIMIT:
            result["more"] = True  # call again (send-next-batch) for the rest
            break
    return result


def finish_if_done(campaign):
    """sending -> completed when every candidate has a recipient row and none is pending or queued.

    A recipient held as "blocked" stays queued, so a blocked campaign never completes.
    Returns True when the campaign was completed now. No cron: callers do this.
    """
    if campaign.status != "sending" or not enabled():
        return False
    open_rows = CampaignRecipient.objects.filter(campaign=campaign, status__in=("pending", "queued"))
    if open_rows.exists():
        return False
    if _candidates(campaign, timezone.now()).exclude(campaign_recipients__campaign=campaign).exists():
        return False
    campaign.transition_to("completed")
    campaign.finished_at = timezone.now()
    campaign.save(update_fields=["status", "finished_at", "updated_at"])
    return True


# ---- step 2: throttled release with bounded retry ---------------------------------------

def _attempts(rec):
    msg = rec.error_message or ""
    if msg.startswith("attempt:"):
        try:
            return int(msg.split(":")[1].split(" ")[0])
        except ValueError:
            return 0
    return 0


def max_attempts():
    return int(getattr(settings, "EMAIL_CAMPAIGN_MAX_ATTEMPTS", 3))


def _retry_due(rec, now):
    n = _attempts(rec)
    if n == 0:
        return True
    return now >= rec.updated_at + timedelta(minutes=BACKOFF_MINUTES * 4 ** (n - 1))


def dispatch(campaign, now=None):
    """Release stored mail within limits. Returns {'sent', 'failed', 'retry', 'deferred', ...}."""
    result = {"enabled": enabled(), "sent": 0, "failed": 0, "retry": 0, "blocked": 0,
              "completed": False, "deferred": None}
    if not result["enabled"]:
        return result
    now = now or timezone.now()
    if campaign.status not in STARTABLE:
        result["deferred"] = "not_approved"
        return result
    sched = _schedule(campaign)
    if sched is not None and sched.send_at and now < sched.send_at:
        result["deferred"] = "not_yet"
        return result
    if in_quiet_hours(campaign, now):
        result["deferred"] = "quiet_hours"
        return result
    room = remaining_capacity(campaign, now)
    if room <= 0:
        result["deferred"] = "throttled"
        return result
    recs = CampaignRecipient.objects.filter(
        campaign=campaign, status="queued", outbox__isnull=False
    ).select_related("outbox").order_by("pk")
    for rec in recs:
        if room <= 0:
            result["deferred"] = "throttled"
            break
        if not _retry_due(rec, now):
            continue
        if rec.outbox.status in ("failed", "blocked"):
            if not outbox.requeue(rec.outbox_id):
                continue
        elif rec.outbox.status not in ("queued", "pending_approval"):
            continue
        status = outbox.release(rec.outbox_id)
        if status == "sent":
            rec.status, rec.sent_at, rec.error_message = "sent", now, ""
            result["sent"] += 1
            room -= 1
        elif status == "failed":
            n = _attempts(rec) + 1
            if n >= max_attempts():
                rec.status, rec.error_message = "failed", f"attempt:{n} gave up"
                result["failed"] += 1
            else:
                rec.error_message = f"attempt:{n}"
                result["retry"] += 1
            room -= 1
        elif status == "suppressed":
            rec.status, rec.error_message = "suppressed", "suppressed"
        elif status == "blocked":
            # Not terminal: the mail block is a switch. The row stays queued, is reported as
            # blocked, and goes again on the next dispatch once the block is lifted.
            rec.error_message = "blocked"
            result["blocked"] += 1
        elif status == "cancelled":
            rec.status, rec.error_message = "skipped", status
        rec.save(update_fields=["status", "sent_at", "error_message", "updated_at"])
    result["completed"] = finish_if_done(campaign)
    return result
