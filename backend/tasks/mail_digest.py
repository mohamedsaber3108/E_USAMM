"""C8 daily digest cron entry (line pre-registered by REG-3, PACK-BUILD-ADR section 2).

One email per staff recipient per day, through the outbox (no direct SMTP). It says nothing
when there is nothing to report, does nothing while all mail is paused, and a re-run on the
same day sends nothing new. A day counts as done for a user only once the digest row is sent
or queued; a blocked or failed row leaves the day open and is retried on the next run.
Counts only: no learner data. ops_digest is internal staff mail (allowlisted) and is never
counted in itself. The Arabic text is an AI draft for a human to review.
"""

import logging
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.utils import timezone

from api.admin_ai.flags import is_enabled

logger = logging.getLogger(__name__)

MODULE = "ops_automations_enabled"
CATEGORY = "ops_digest"
SUBJECT = "Mail digest / ملخص البريد"
LINES = (  # (key, English, Arabic)
    ("failed", "Failed in the last 24 hours", "فشل خلال آخر 24 ساعة"),
    ("blocked", "Blocked in the last 24 hours", "محجوب خلال آخر 24 ساعة"),
    ("suppressed", "Suppressed in the last 24 hours", "موقوف بسبب القائمة المحظورة خلال آخر 24 ساعة"),
    ("pending_approval", "Waiting for approval", "ينتظر الموافقة"),
    ("held", "Held by a pause", "محتجز بسبب الإيقاف"),
    ("pauses", "Active pauses", "إيقافات نشطة"),
)
SCOPE_AR = {"global": "عام", "mailbox": "صندوق بريد", "campaign": "حملة"}


def _counts(now):
    from api.notifications import mail_pause
    from api.notifications.models import OutboxEmail

    since = now - timedelta(hours=24)
    rows = OutboxEmail.objects.exclude(category=CATEGORY)  # the digest never counts itself
    out = {key: rows.filter(status=key, updated_at__gte=since).count() for key in ("failed", "blocked", "suppressed")}
    out["pending_approval"] = rows.filter(status="pending_approval").count()
    out["held"] = mail_pause.held_count(exclude_category=CATEGORY) if mail_pause.active().exists() else 0
    out["pauses"] = mail_pause.active().count()
    return out


def _body(counts):
    shown = [(en, ar, counts[key]) for key, en, ar in LINES if counts[key]]
    text = "\n".join(f"{en}: {n}" for en, _ar, n in shown) + "\n\n" + "\n".join(f"{ar}: {n}" for _en, ar, n in shown)
    html = (
        '<div dir="ltr"><ul>' + "".join(f"<li>{en}: {n}</li>" for en, _ar, n in shown) + "</ul></div>"
        '<div dir="rtl"><ul>' + "".join(f"<li>{ar}: {n}</li>" for _en, ar, n in shown) + "</ul></div>"
    )
    return html, text


def _staff():
    from api.notifications.views_campaigns import MANAGE, _allowed

    users = get_user_model().objects.filter(is_staff=True, is_active=True).exclude(email="").order_by("pk")
    return [u for u in users if _allowed(u, MANAGE)]


def run_daily_digest(now=None):
    try:
        if not is_enabled(MODULE):
            return {"skipped": "module_off"}
    except Exception:  # fail closed: a flag lookup error must never start a mail job
        logger.warning("daily digest skipped: module lookup failed", exc_info=True)
        return {"skipped": "module_lookup_failed"}
    from api.notifications import mail_pause, outbox
    from api.notifications.models_pause import DigestRun

    if mail_pause.global_paused():
        return {"skipped": "paused"}
    now = now or timezone.now()
    counts = _counts(now)
    if not any(counts.values()):
        return {"skipped": "nothing_to_report"}
    html, text = _body(counts)
    day = timezone.localdate(now)
    result = {"queued": 0, "already_sent": 0, "retry": 0}
    for user in _staff():
        if DigestRun.objects.filter(day=day, user=user).exists():
            result["already_sent"] += 1
            continue
        try:
            row = outbox.enqueue(
                user, CATEGORY, SUBJECT, html, text, mode="auto",
                idempotency_key=f"digest:{user.pk}:{day.isoformat()}",
            )
            if row.status in ("failed", "blocked"):  # an earlier try today did not go out
                outbox.requeue(row.pk)
            outbox.release(row.pk)
            row.refresh_from_db()
        except Exception:  # one bad recipient must not stop the others
            logger.warning("daily digest: one recipient failed", exc_info=True)
            result["retry"] += 1
            continue
        if row.status in ("sent", "queued"):
            DigestRun.objects.get_or_create(day=day, user=user, defaults={"outbox": row})
            result["queued"] += 1
        else:
            result["retry"] += 1
    return result
