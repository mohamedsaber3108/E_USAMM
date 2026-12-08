"""Read-only report on emails that did not go out. Writes nothing.

Usage: manage.py email_failure_report [--since DAYS]   (default 60)

Sources (EmailLog never recorded failures before the fix):
  - Notification.email_sent=False, by notif_type. Includes notifications that never
    asked for an email, so read it as an estimate, not an exact count.
  - Completed enrollments with no sent course-completion email (lower bound: only
    users who completed a course; other mail types are not counted here).
  - EmailLog rows by type and status. Failure rows exist only from the fix onward.
No email address is printed.
"""

from datetime import timedelta

from django.core.management.base import BaseCommand
from django.db.models import Count, Min
from django.utils import timezone

from api.notifications import email_health
from api.notifications.models import EmailLog, Notification


def _day(value):
    return value.date().isoformat() if value else "none"


class Command(BaseCommand):
    help = "Read-only: count emails that failed or were never sent. One SUMMARY| line per type."

    def add_arguments(self, parser):
        parser.add_argument("--since", type=int, default=60, help="days back (default 60)")

    def out(self, line):
        self.stdout.write(line)

    def handle(self, *args, **options):
        days = options["since"]
        since = timezone.now() - timedelta(days=days)
        self.out(f"REPORT|since_days={days}|note=counts are a lower bound; no addresses printed")

        # 1. Notifications that were not emailed, by type.
        rows = (
            Notification.objects.filter(created_at__gte=since)
            .values("notif_type")
            .annotate(
                total=Count("id"),
                unsent=Count("id", filter=_unsent()),
                users=Count("user", distinct=True, filter=_unsent()),
                first=Min("created_at", filter=_unsent()),
            )
            .order_by("notif_type")
        )
        for r in rows:
            self.out(
                f"SUMMARY|type=notification:{r['notif_type']}|source=Notification.email_sent=False"
                f"|failed={r['unsent']}|of={r['total']}|users={r['users']}|first_failure={_day(r['first'])}"
            )

        # 2. Course completions with no sent email.
        missing = email_health.completions_without_mail(since)
        first = min((e.completed_at or e.updated_at for e in missing), default=None)
        self.out(
            f"SUMMARY|type=course_completion|source=CourseEnrollment completed, no sent EmailLog"
            f"|failed={len(missing)}|users={len({e.user_id for e in missing})}|first_failure={_day(first)}"
        )

        # 3. EmailLog by type and status (failed rows exist only after the fix).
        logs = (
            EmailLog.objects.filter(created_at__gte=since)
            .values("email_type", "status")
            .annotate(n=Count("id"), users=Count("user", distinct=True), first=Min("created_at"))
            .order_by("email_type", "status")
        )
        seen = False
        for r in logs:
            seen = True
            self.out(
                f"SUMMARY|type=emaillog:{r['email_type']}|status={r['status']}"
                f"|count={r['n']}|users={r['users']}|first={_day(r['first'])}"
            )
        if not seen:
            self.out("SUMMARY|type=emaillog|no log, cannot count")
        failed_logs = EmailLog.objects.filter(created_at__gte=since, status="failed")
        if not failed_logs.exists():
            self.out("SUMMARY|type=emaillog:failed|no log, cannot count (failures are logged only after the fix)")

        # 4. Types with no data.
        self.out("SUMMARY|type=verification|not affected: ACCOUNT_EMAIL_VERIFICATION is none, no mail is sent")
        self.out("SUMMARY|type=password_reset|not affected: sent through SES, not the Gmail path")
        self.out("SUMMARY|type=receipt|no receipt email exists")


def _unsent():
    from django.db.models import Q

    return Q(email_sent=False)
