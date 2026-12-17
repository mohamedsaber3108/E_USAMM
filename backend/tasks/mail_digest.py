"""C8 daily digest cron entry (line pre-registered by REG-3, PACK-BUILD-ADR section 2).

One email per staff recipient per day, through the outbox (no direct SMTP). It says nothing
when there is nothing to report, does nothing while mail is paused, and a re-run on the same
day sends nothing new (DigestRun is unique per day and user). Counts only: no learner data.
The Arabic text is an AI draft for a human to review.
"""

import logging
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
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
)


def _counts(now):
    from api.notifications.models import OutboxEmail

    since = now - timedelta(hours=24)
    out = {}
    for key in ("failed", "blocked", "suppressed"):
        out[key] = OutboxEmail.objects.filter(status=key, updated_at__gte=since).count()
    out["pending_approval"] = OutboxEmail.objects.filter(status="pending_approval").count()
    return out


def _body(counts):
    shown = [(en, ar, counts[key]) for key, en, ar in LINES if counts[key]]
    text = "\n".join(f"{en}: {n}" for en, _ar, n in shown) + "\n\n" + "\n".join(f"{ar}: {n}" for _en, ar, n in shown)
    html = "<ul>" + "".join(f"<li>{en} / {ar}: {n}</li>" for en, ar, n in shown) + "</ul>"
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
    result = {"queued": 0, "already_sent": 0}
    for user in _staff():
        try:
            with transaction.atomic():
                run = DigestRun.objects.create(day=day, user=user)
                run.outbox = outbox.enqueue(
                    user, CATEGORY, SUBJECT, html, text, mode="auto",
                    idempotency_key=f"digest:{user.pk}:{day.isoformat()}",
                )
                run.save(update_fields=["outbox"])
        except IntegrityError:
            result["already_sent"] += 1
            continue
        result["queued"] += 1
        if run.outbox_id:
            outbox.release(run.outbox_id)
    return result
