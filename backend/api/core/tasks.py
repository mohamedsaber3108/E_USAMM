import logging
import os
from datetime import timedelta

from django.conf import settings
from django.core.cache import cache
from django.core.mail import EmailMultiAlternatives
from django.utils import timezone
from django_rq import job

logger = logging.getLogger(__name__)

SYNTHETIC_LOCK_KEY = "synthetic_job_lock"
SYNTHETIC_LOCK_SECONDS = 4 * 60  # minimum gap between two runs
SYNTHETIC_RETENTION_DEFAULT_DAYS = 30


def _retention_days():
    try:
        days = int(os.environ.get("SYNTHETIC_RETENTION_DAYS", SYNTHETIC_RETENTION_DEFAULT_DAYS))
    except ValueError:
        return SYNTHETIC_RETENTION_DEFAULT_DAYS
    return days if days >= 1 else SYNTHETIC_RETENTION_DEFAULT_DAYS


def prune_synthetic_runs(days=None):
    """Delete SyntheticCheckRun rows older than `days` (default 30). Returns the count deleted."""
    from .models import SyntheticCheckRun

    cutoff = timezone.now() - timedelta(days=days or _retention_days())
    deleted, _ = SyntheticCheckRun.objects.filter(created_at__lt=cutoff).delete()
    return deleted


@job("default")
def run_synthetic_job():
    """Run the synthetic checks, then prune old rows.

    A cache lock with a 4 minute TTL stops two runs from overlapping and is also the
    minimum gap between runs. If the lock is held, the run is skipped.
    """
    from .synthetic import run_checks

    if not cache.add(SYNTHETIC_LOCK_KEY, "1", SYNTHETIC_LOCK_SECONDS):
        logger.info("synthetic job skipped: another run holds the lock")
        return {"status": "skipped", "reason": "locked"}
    try:
        rows = run_checks()
    except Exception:
        cache.delete(SYNTHETIC_LOCK_KEY)  # a failed start must not block the next try
        raise
    pruned = prune_synthetic_runs()
    return {
        "status": "ok",
        "checks": len(rows),
        "failed": [r.check_name for r in rows if not r.ok],
        "pruned": pruned,
    }


@job("email")
def send_email_in_background(
    subject, html_body, recipient_list, from_email=None, plain_body=None, category=None
):
    """Send one mail on the "email" queue.

    While EMAIL_REMINDERS_MARKETING_BLOCKED is on, only an allowlisted category sends.
    category=None is an old queued job: it sends only if the subject is a known
    transactional subject. Everything else is blocked and returns 0 (no address logged).
    """
    from services.notification_service import (
        LEGACY_TRANSACTIONAL_SUBJECTS,
        marketing_blocked,
    )

    if category is None:
        category = LEGACY_TRANSACTIONAL_SUBJECTS.get(subject, "")
    if marketing_blocked(category):
        logger.info("Background email blocked (category=%r): not on the allowlist", category or "")
        return 0
    from api.notifications import mail_pause

    if mail_pause.direct_held(category):  # C8: a global pause holds the mail in the outbox
        recipients = recipient_list if isinstance(recipient_list, (list, tuple)) else [recipient_list]
        held = mail_pause.hold_direct(  # PausedError (job fails visibly) when it cannot be stored
            recipients, subject, html_body, plain_body, category, from_email=from_email)
        logger.info("Background email held (category=%r): mail is paused", category or "")
        return len(held)
    msg = EmailMultiAlternatives(
        subject=subject,
        body=plain_body or "",
        from_email=from_email or settings.DEFAULT_FROM_EMAIL,
        to=(
            recipient_list
            if isinstance(recipient_list, (list, tuple))
            else [recipient_list]
        ),
    )
    if html_body:
        msg.attach_alternative(html_body, "text/html")
    return msg.send(fail_silently=False)
