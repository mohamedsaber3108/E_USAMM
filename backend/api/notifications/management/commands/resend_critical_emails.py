"""Resend the course completion email that the html= bug stopped (PR 322).

DRY-RUN unless --confirm is given. Only course completion is ever selected.
Verification and password reset are not affected, and no receipt email exists.
Reminders, streaks, digests and marketing are never selected.

Usage:
  manage.py resend_critical_emails [--since DAYS] [--type T] [--limit N] [--confirm]

Rules: active users only; skips a user who turned off course emails or has no
18+ confirmation; one email per user (their latest completion); each real send
writes an EmailLog row (sent or failed) tagged gmail_path:course_completion:USER:COURSE.
No email address is printed.
"""

from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from api.notifications import email_health
from api.notifications.models import EmailLog
from services.notification_service import GMAIL_PATH_TAG

TYPES = ("verification", "password_reset", "receipt", "course_completion")
NOT_SENDABLE = {
    "verification": "not affected (ACCOUNT_EMAIL_VERIFICATION is none, no mail is sent)",
    "password_reset": "not affected (SES path works)",
    "receipt": "no receipt email exists",
}


def skip_reason(user):
    """Return why this user must not get the email, or None."""
    from api.notifications.models import NotificationPreference

    if not user.is_active:
        return "inactive"
    profile = getattr(user, "profile", None)
    if profile is None or profile.age_confirmed_at is None:
        return "no_18_plus_confirmation"
    if not profile.email_notifications:
        return "unsubscribed"
    prefs = NotificationPreference.objects.filter(user=user).first()
    if prefs is not None and not prefs.email_course_updates:
        return "unsubscribed"
    return None


class Command(BaseCommand):
    help = "Resend course completion emails that failed. Dry-run unless --confirm."

    def add_arguments(self, parser):
        parser.add_argument("--since", type=int, default=60, help="days back (default 60)")
        parser.add_argument("--type", choices=TYPES, default=None, help="one type only")
        parser.add_argument("--limit", type=int, default=None, help="send at most N emails")
        parser.add_argument("--confirm", action="store_true", help="really send (default is a dry run)")

    def handle(self, *args, **options):
        out = self.stdout.write
        confirm = options["confirm"]
        chosen = options["type"]
        out(f"MODE|{'SEND' if confirm else 'DRY-RUN (nothing is sent; add --confirm to send)'}")

        for name, text in NOT_SENDABLE.items():
            if chosen in (None, name):
                out(f"TYPE|{name}|{text}")
        if chosen not in (None, "course_completion"):
            return

        since = timezone.now() - timedelta(days=options["since"])
        found = email_health.completions_without_mail(since)  # ordered by user, newest first
        picked, skipped, seen = [], {}, set()
        for e in found:
            if e.user_id in seen:
                skipped["older_completion_same_user"] = skipped.get("older_completion_same_user", 0) + 1
                continue
            seen.add(e.user_id)
            when = e.completed_at or e.updated_at
            if EmailLog.objects.filter(
                user_id=e.user_id, status="sent", created_at__gte=when,
                template_id__startswith=f"{GMAIL_PATH_TAG}:course_completion:",
            ).exists():
                skipped["already_got_a_later_completion_mail"] = skipped.get("already_got_a_later_completion_mail", 0) + 1
                continue
            reason = skip_reason(e.user)
            if reason:
                skipped[reason] = skipped.get(reason, 0) + 1
                continue
            picked.append(e)
        limit = options["limit"]
        if limit is not None:
            picked = picked[: max(limit, 0)]

        out(
            f"TYPE|course_completion|found={len(found)}|will_send={len(picked)}"
            f"|skipped={sum(skipped.values())} {sorted(skipped.items())}"
        )
        if not confirm:
            return

        from tasks.notification_tasks import send_course_completion_email

        sent = failed = 0
        for e in picked:
            result = send_course_completion_email(e.user_id, e.course_id)
            if result.get("sent"):
                sent += 1
            else:
                failed += 1
        out(f"RESULT|course_completion|sent={sent}|failed={failed}")
