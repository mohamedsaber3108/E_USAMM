"""
Management command to send reminder emails to inactive users.

Sends reminders to:
- Users who haven't logged in for a while
- Users with incomplete courses
- Users who enrolled but never started

Run via cron weekly.

Usage:
    python manage.py send_reminder_emails
    python manage.py send_reminder_emails --days 7
    python manage.py send_reminder_emails --dry-run
    python manage.py send_reminder_emails --type inactive
"""

from django.core.management.base import BaseCommand
from django.utils import timezone
from django.conf import settings
from datetime import timedelta
import logging

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = "Send reminder emails to inactive users."

    def add_arguments(self, parser):
        parser.add_argument(
            "--days",
            type=int,
            default=7,
            help="Number of days of inactivity before sending reminder (default: 7)",
        )
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Show what would be sent without actually sending",
        )
        parser.add_argument(
            "--type",
            type=str,
            choices=["inactive", "incomplete", "not_started", "all"],
            default="all",
            help="Type of reminder to send (default: all)",
        )
        parser.add_argument(
            "--limit",
            type=int,
            default=100,
            help="Maximum number of emails to send (default: 100)",
        )

    def handle(self, *args, **options):
        days = options["days"]
        dry_run = options["dry_run"]
        reminder_type = options["type"]
        limit = options["limit"]

        cutoff_date = timezone.now() - timedelta(days=days)

        self.stdout.write(
            f"Finding users inactive for {days}+ days (since {cutoff_date.date()})..."
        )
        if dry_run:
            self.stdout.write(self.style.WARNING("DRY RUN - No emails will be sent"))

        results = {
            "inactive": 0,
            "incomplete": 0,
            "not_started": 0,
        }

        # Send different types of reminders
        if reminder_type in ["inactive", "all"]:
            results["inactive"] = self._send_inactive_reminders(
                cutoff_date, limit, dry_run
            )

        if reminder_type in ["incomplete", "all"]:
            results["incomplete"] = self._send_incomplete_reminders(
                cutoff_date, limit, dry_run
            )

        if reminder_type in ["not_started", "all"]:
            results["not_started"] = self._send_not_started_reminders(
                cutoff_date, limit, dry_run
            )

        # Summary
        self.stdout.write("\n" + "=" * 50)
        self.stdout.write("Reminder Summary:")
        total = 0
        for key, count in results.items():
            self.stdout.write(f"  {key}: {count} emails")
            total += count
        self.stdout.write(f"  Total: {total} emails")

        if dry_run:
            self.stdout.write(
                self.style.WARNING(
                    "\nThis was a dry run. Run without --dry-run to actually send."
                )
            )
        else:
            self.stdout.write(self.style.SUCCESS("\nReminders sent successfully."))

    def _send_inactive_reminders(self, cutoff_date, limit, dry_run):
        """Send reminders to users who haven't logged in recently."""
        from api.users.models import User

        # Find users who haven't logged in since cutoff
        inactive_users = (
            User.objects.filter(
                is_active=True,
                last_login__lt=cutoff_date,
            )
            .exclude(last_login=None)
            .order_by("last_login")[:limit]
        )

        count = 0
        for user in inactive_users:
            if dry_run:
                self.stdout.write(
                    f"  [DRY RUN] Would send inactive reminder to: {user.email}"
                )
            else:
                try:
                    self._send_email(user, "inactive")
                    count += 1
                    self.stdout.write(f"  Sent inactive reminder to: {user.email}")
                except Exception as e:
                    self.stderr.write(f"  Error sending to {user.email}: {e}")

        return count

    def _send_incomplete_reminders(self, cutoff_date, limit, dry_run):
        """Send reminders to users with incomplete courses."""
        from api.courses.models import CourseEnrollment

        # Find enrollments that are active but haven't been accessed recently
        incomplete_enrollments = (
            CourseEnrollment.objects.filter(
                status="active",
                last_accessed_at__lt=cutoff_date,
            )
            .select_related("user", "course")
            .order_by("last_accessed_at")[:limit]
        )

        count = 0
        sent_to = set()

        for enrollment in incomplete_enrollments:
            user = enrollment.user
            if user.id in sent_to:
                continue
            sent_to.add(user.id)

            if dry_run:
                self.stdout.write(
                    f"  [DRY RUN] Would send incomplete reminder to: {user.email} "
                    f"(course: {enrollment.course.title})"
                )
            else:
                try:
                    self._send_email(user, "incomplete", enrollment.course)
                    count += 1
                    self.stdout.write(f"  Sent incomplete reminder to: {user.email}")
                except Exception as e:
                    self.stderr.write(f"  Error sending to {user.email}: {e}")

        return count

    def _send_not_started_reminders(self, cutoff_date, limit, dry_run):
        """Send reminders to users who enrolled but never started."""
        from api.courses.models import CourseEnrollment

        # Find enrollments with 0% progress that haven't been accessed
        not_started = (
            CourseEnrollment.objects.filter(
                status="active",
                progress_percentage=0,
                enrolled_at__lt=cutoff_date,
            )
            .select_related("user", "course")
            .order_by("enrolled_at")[:limit]
        )

        count = 0
        sent_to = set()

        for enrollment in not_started:
            user = enrollment.user
            if user.id in sent_to:
                continue
            sent_to.add(user.id)

            if dry_run:
                self.stdout.write(
                    f"  [DRY RUN] Would send not-started reminder to: {user.email} "
                    f"(course: {enrollment.course.title})"
                )
            else:
                try:
                    self._send_email(user, "not_started", enrollment.course)
                    count += 1
                    self.stdout.write(f"  Sent not-started reminder to: {user.email}")
                except Exception as e:
                    self.stderr.write(f"  Error sending to {user.email}: {e}")

        return count

    def _send_email(self, user, reminder_type, course=None):
        """Send the actual reminder email."""
        try:
            from services.email_service import send_reminder_email

            send_reminder_email(user, reminder_type, course)
        except ImportError:
            # Fallback if email service doesn't have this function
            logger.warning(
                f"Email service not available. Would send {reminder_type} reminder to {user.email}"
            )
        except Exception as e:
            logger.error(f"Failed to send email: {e}")
            raise
