"""Email health helpers shared by the three email recovery commands.

Only mail sent through NotificationService.send_email_with_retry (the Gmail
path) writes EmailLog rows with template_id starting with GMAIL_PATH_TAG.
Mail sent through Django/SES (password reset, contact form) writes none, so it
is not counted here.
"""

from datetime import timedelta

from django.conf import settings
from django.core.mail import send_mail
from django.db.models import Count
from django.utils import timezone

from services.notification_service import GMAIL_PATH_TAG

ALERT_DEDUP_KEY = "email_failure_rate"
ALERT_CATEGORY = "email"
MIN_SENDS = 10
MAX_RATE = 0.05
WINDOW = timedelta(hours=1)


def completion_tag(user_id, course_id):
    """EmailLog tag of one course completion email. Same tag on first send and resend."""
    return f"course_completion:{user_id}:{course_id}"


def gmail_path_logs(since=None):
    from api.notifications.models import EmailLog

    qs = EmailLog.objects.filter(template_id__startswith=GMAIL_PATH_TAG)
    return qs.filter(created_at__gte=since) if since else qs


def monitored_logs(since):
    """Rows the failure monitor counts: Gmail-path sends plus every SES send.

    Direct SES sends (Django mail) are logged by the SES backend, one row per attempt
    (template_id SES_BACKEND_TAG). When send_email_with_retry falls back to SES it turns
    that per-attempt logging off and writes ONE Gmail-path row (via=django_mail) for the
    final outcome, so one mail is one row whatever the number of attempts.
    """
    from django.db.models import Q

    from api.notifications.models import EmailLog
    from services.ses_email_backend import SES_BACKEND_TAG

    gmail = Q(template_id__startswith=GMAIL_PATH_TAG)
    return EmailLog.objects.filter(gmail | Q(template_id=SES_BACKEND_TAG), created_at__gte=since)


def completions_without_mail(since):
    """Completed enrollments since `since` with no 'sent' EmailLog for the same user and course.

    Before the fix no row was ever written, so every completion in the window shows up.
    Returns a list of CourseEnrollment (user and course loaded).
    """
    from django.db.models import Q

    from api.courses.models import CourseEnrollment
    from api.notifications.models import EmailLog

    sent = set(
        EmailLog.objects.filter(
            status="sent", template_id__startswith=f"{GMAIL_PATH_TAG}:course_completion:"
        ).values_list("template_id", flat=True)
    )
    qs = (
        CourseEnrollment.objects.filter(status="completed")
        .filter(Q(completed_at__gte=since) | Q(completed_at__isnull=True, updated_at__gte=since))
        .select_related("user", "course")
        .order_by("user_id", "-completed_at", "-id")
    )
    prefix = f"{GMAIL_PATH_TAG}:"
    return [e for e in qs if prefix + completion_tag(e.user_id, e.course_id) not in sent]


def window_stats(now=None):
    """Return (total, failed) Gmail-path and SES sends in the last hour."""
    now = now or timezone.now()
    qs = monitored_logs(now - WINDOW)
    counts = {r["status"]: r["n"] for r in qs.values("status").annotate(n=Count("id"))}
    total = sum(counts.values())
    return total, counts.get("failed", 0)


MIN_FAILS_ALL_DOWN = 3


def should_alert(total, failed):
    if failed >= MIN_FAILS_ALL_DOWN and failed == total:  # provider fully down: no success at all
        return True
    return total >= MIN_SENDS and failed / total > MAX_RATE


def monitor_enabled():
    return bool(getattr(settings, "EMAIL_FAILURE_MONITOR_ENABLED", True))


def already_alerted(now=None):
    """True when an alert row was opened or bumped in the last hour (one alert per hour)."""
    from api.admin_ai.models import AdminNotification

    now = now or timezone.now()
    return AdminNotification.objects.filter(
        dedup_key=ALERT_DEDUP_KEY, last_seen_at__gte=now - WINDOW
    ).exists()


def raise_alert(total, failed, now=None):
    """Create the inbox row and email the owner. Returns 'alerted', 'deduped' or 'below_threshold'.

    The owner address comes from the EMAIL_FAILURE_ALERT_TO setting (env var). It is
    never printed or logged. Mail goes through Django mail (SES in production).
    """
    from api.admin_ai.admin_notifications import notify_admins

    now = now or timezone.now()
    if not should_alert(total, failed):
        return "below_threshold"
    if already_alerted(now):
        return "deduped"
    pct = round(100 * failed / total, 1)
    title = f"Email failures: {failed} of {total} sends failed in the last hour"
    body = (
        f"{pct}% of Gmail-path and SES emails failed in the last hour (limit {int(MAX_RATE * 100)}%, "
        f"or {MIN_FAILS_ALL_DOWN}+ failures with no success). "
        "Check the Gmail token file and the rq worker log. "
        "Run: manage.py email_failure_report"
    )
    notify_admins("critical", ALERT_CATEGORY, title, body, dedup_key=ALERT_DEDUP_KEY)
    to = (getattr(settings, "EMAIL_FAILURE_ALERT_TO", "") or "").strip()
    if to:
        try:
            send_mail(
                title, body, getattr(settings, "DEFAULT_FROM_EMAIL", None),
                [a.strip() for a in to.split(",") if a.strip()], fail_silently=False,
            )
        except Exception as exc:  # the inbox row already exists; do not crash the timer
            import logging

            logging.getLogger(__name__).error("failure alert mail not sent: %s", type(exc).__name__)
    return "alerted"
