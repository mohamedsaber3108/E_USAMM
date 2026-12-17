"""
Notification Service for E-USAM Platform
Handles email delivery using Gmail OAuth2 with retry logic
"""

import time
import logging
from django.template.loader import render_to_string
from django.conf import settings
from django.utils import timezone
from datetime import timedelta
from services.email_service import get_email_service

logger = logging.getLogger(__name__)

# EmailLog.template_id for every row written by send_email_with_retry.
# The failure monitor and email_failure_report read these rows.
GMAIL_PATH_TAG = "gmail_path"


# ALLOWLIST. While settings.EMAIL_REMINDERS_MARKETING_BLOCKED is True (default), a mail
# sends only if its category is listed here. Empty or unknown category is blocked.
# Streak, digest, re-engagement, new-course, reminder and promotion mail need
# unsubscribe and consent first (P20-A3).
ALLOWED_CATEGORIES = frozenset(
    {"course_completion", "certificate", "enrollment", "achievement", "transactional",
     "ops_digest"}  # ops_digest (C8): internal staff operations mail, not marketing
)
# Notification.notif_type -> category. Any type not listed here is blocked.
NOTIF_TYPE_CATEGORIES = {"achievement": "achievement", "enrollment": "enrollment"}
# Old queued api.core.tasks.send_email_in_background jobs have no category. They are
# allowed only when the subject is one of these known transactional subjects.
LEGACY_TRANSACTIONAL_SUBJECTS = {
    "Course Completed!": "course_completion",
    "Assessment Passed!": "achievement",
    "Certificate Ready!": "certificate",
    "Bundle Completed!": "achievement",
}


def marketing_blocked(category):
    """True when the category is not on the allowlist and the engagement mail is not unlocked.

    Unlocked needs BOTH: the block setting off AND EMAIL_UNSUBSCRIBE_LIVE on.
    """
    if category in ALLOWED_CATEGORIES:
        return False
    return getattr(settings, "EMAIL_REMINDERS_MARKETING_BLOCKED", True) or not getattr(
        settings, "EMAIL_UNSUBSCRIBE_LIVE", False
    )


def _send_django_mail(to_email, subject, html_content, text_content, headers=None):
    """Send through Django mail (the SES backend). Returns True when one message went out."""
    from django.core.mail import EmailMultiAlternatives, get_connection

    connection = get_connection(fail_silently=False)
    # The caller writes the one EmailLog row for the final outcome. The SES backend must
    # not also write a row per attempt, or one failed mail counts 3 or 4 times.
    connection.write_log_rows = False
    msg = EmailMultiAlternatives(
        subject,
        text_content or html_content,
        getattr(settings, "DEFAULT_FROM_EMAIL", None),
        [to_email],
        connection=connection,
        headers=headers or None,
    )
    if html_content:
        msg.attach_alternative(html_content, "text/html")
    return msg.send(fail_silently=False) == 1


def _record_send(user, subject, to_email, tag, ok, error=None, via=""):
    """Write one EmailLog row for the final outcome. Never raises, never logs the address.

    via="django_mail" marks the SES fallback in error_message (no new column).
    """
    try:
        from api.notifications.models import EmailLog

        now = timezone.now()
        EmailLog.objects.create(
            user=user,
            email_type="transactional",
            subject=(subject or "")[:200],
            recipient_email=to_email,
            template_id=(f"{GMAIL_PATH_TAG}:{tag}" if tag else GMAIL_PATH_TAG)[:100],
            status="sent" if ok else "failed",
            sent_at=now if ok else None,
            error_message=(f"via={via}" if via else "")
            if ok
            else f"{('via=' + via + ' ') if via else ''}{type(error).__name__}: {str(error)[:150]}",
        )
    except Exception as exc:  # the log row must never break a send
        logger.warning("EmailLog row not written: %s", type(exc).__name__)


class NotificationService:
    """
    Service for managing notifications and email delivery.
    Integrates with Brevo (formerly Sendinblue) for email delivery.
    """

    @staticmethod
    def send_email_with_retry(
        subject, to_email, html_content, text_content=None, max_retries=3,
        user=None, tag="", category="", from_outbox=False,
        idempotency_key="",
    ):
        """
        Send email using Gmail OAuth2 with retry logic and exponential backoff.

        When the Gmail service cannot start (no token or credentials file), the mail
        goes through Django mail (SES) instead. Both paths write the same EmailLog row.
        A blocked category (see BLOCKED_CATEGORIES) is never sent and returns False.

        Args:
            subject: Email subject
            to_email: Recipient email address
            html_content: HTML email content
            text_content: Plain text fallback (optional)
            max_retries: Maximum number of retry attempts (default: 3)
            user: optional User, stored on the EmailLog row
            tag: optional label stored in EmailLog.template_id

        Returns:
            bool: True if email sent successfully, False otherwise.
            The final outcome is written to EmailLog (template_id GMAIL_PATH_TAG).
        """
        if marketing_blocked(category):
            logger.info("Email blocked (category=%r): not on the allowlist", category or "")
            return False
        headers = None
        from api.notifications import mail_pause, unsubscribe

        if mail_pause.direct_held(category):  # C8: a global pause holds all but security mail
            if from_outbox:
                # A pause landed after outbox.release claimed the row. PAUSED is falsy, and
                # release puts the row back to held (not failed, no attempt burned).
                return mail_pause.PAUSED
            if not unsubscribe.is_engagement(category):  # engagement mail is stored in the outbox below
                try:
                    mail_pause.hold_direct([to_email], subject, html_content, text_content, category, user)
                except mail_pause.PausedError as exc:
                    # Keep the bool contract: this mail cannot be held, so it is not sent.
                    logger.warning("Email not sent and not held (category=%r, user=%s): %s",
                                   category or "", getattr(user, "pk", None), exc)
                    return False
                logger.info("Email held (category=%r): mail is paused", category or "")
                return True  # accepted: it is a held outbox row and goes out once on resume

        if unsubscribe.is_engagement(category):
            # Engagement mail needs a known user (for the unsubscribe link) who has not opted out.
            if user is None or not unsubscribe.is_opted_in(user, category):
                logger.info("Email not sent (category=%r): no user or user opted out", category)
                return False
            from api.notifications import suppression

            if suppression.is_suppressed(to_email):
                logger.info("Email not sent (category=%r): address suppressed", category)
                return False
            if not from_outbox:
                # Every engagement mail goes through the Outbox first (P20-A3). It is
                # stored by its send mode and sent later by outbox.release.
                from api.notifications import outbox

                outbox.enqueue(user, category, subject, html_content, text_content or "")
                return False
            headers = unsubscribe.mail_headers(user, category)
            html_content, text_content = unsubscribe.add_footer(
                user, category, html_content, text_content
            )

        # Pool adapters cannot carry the unsubscribe headers, so mail that needs them
        # stays on the old path. Pool is off by default.
        if headers is None and getattr(settings, "MAILBOX_POOLS_ENABLED", False):
            from services.mailbox_send import try_pool_send

            sent, box_id = try_pool_send(
                to_email, subject, html_content, text_content, category, key=idempotency_key
            )
            if sent:
                try:
                    _record_send(user, subject, to_email, tag, True, via=f"mailbox:{box_id}")
                except Exception as exc:  # the mail is out: a log failure must not cause a re-send
                    logger.warning("EmailLog write failed after send: %s", type(exc).__name__)
                return True

        email_service = None
        via = "django_mail"
        try:
            email_service = get_email_service()
            via = ""
        except Exception as exc:
            logger.warning(
                "Gmail service not available (%s). Sending through Django mail.", type(exc).__name__
            )

        for attempt in range(max_retries):
            try:
                if email_service is None:
                    success = _send_django_mail(
                        to_email, subject, html_content, text_content, headers=headers
                    )
                else:
                    kwargs = {"headers": headers} if headers else {}
                    success = email_service.send_email(
                        to=to_email,
                        subject=subject,
                        body=text_content or html_content,
                        html_body=html_content,
                        **kwargs,
                    )

                if success:
                    logger.info("Email sent successfully")
                    _record_send(user, subject, to_email, tag, True, via=via)
                    return True
                else:
                    raise Exception("Email service returned False")

            except Exception as e:
                if attempt < max_retries - 1:
                    wait_time = 2**attempt
                    logger.warning(
                        f"Email send attempt {attempt + 1} failed. "
                        f"Retrying in {wait_time}s. Error: {type(e).__name__}"
                    )
                    time.sleep(wait_time)
                    continue
                else:
                    logger.error(
                        f"Email failed after {max_retries} attempts. "
                        f"Error class: {type(e).__name__}. Details are not logged."
                    )
                    _record_send(user, subject, to_email, tag, False, e, via=via)
                    return False
        return False

    @staticmethod
    def render_email_template(template_name, context):
        """
        Render an email template with the given context.

        Args:
            template_name: Path to the template file
            context: Dictionary of template variables

        Returns:
            str: Rendered HTML content
        """
        return render_to_string(template_name, context)

    @staticmethod
    def create_notification(
        user,
        notif_type,
        title,
        body,
        action_url="",
        action_text="",
        related_type="",
        related_id=None,
        send_email=False,
    ):
        """
        Create a notification for a user.

        Args:
            user: User object
            notif_type: Notification type (course, achievement, reminder, etc.)
            title: Notification title
            body: Notification body
            action_url: URL for action button (optional)
            action_text: Text for action button (optional)
            related_type: Type of related object (optional)
            related_id: ID of related object (optional)
            send_email: Whether to send an email notification (default: False)

        Returns:
            Notification: Created notification object
        """
        from api.notifications.models import (
            Notification,
            NotificationPreference,
            EmailLog,
        )

        notification = Notification.objects.create(
            user=user,
            notif_type=notif_type,
            title=title,
            body=body,
            action_url=action_url,
            action_text=action_text,
            related_type=related_type,
            related_id=related_id,
        )

        if send_email:
            # Check user preferences
            prefs, _ = NotificationPreference.objects.get_or_create(user=user)

            should_send = NotificationService._check_email_preference(prefs, notif_type)

            if should_send:
                success = NotificationService.send_notification_email(
                    user, notification
                )

                if success:
                    notification.email_sent = True
                    notification.email_sent_at = timezone.now()
                    notification.save()

                    # Log email
                    EmailLog.objects.create(
                        user=user,
                        email_type="notification",
                        subject=title,
                        recipient_email=user.email,
                        status="sent",
                        sent_at=timezone.now(),
                    )

        return notification

    @staticmethod
    def _check_email_preference(prefs, notif_type):
        """Check if user has email notifications enabled for this type."""
        preference_map = {
            "course": prefs.email_course_updates,
            "achievement": prefs.email_achievements,
            "reminder": prefs.email_reminders,
            "streak": prefs.email_streak_warnings,
            "promotion": prefs.email_promotions,
        }
        return preference_map.get(notif_type, True)

    @staticmethod
    def send_notification_email(user, notification):
        """
        Send a notification email to a user.

        Args:
            user: User object with email attribute
            notification: Notification object with title and body

        Returns:
            bool: True if email sent successfully
        """
        context = {
            "user": user,
            "notification": notification,
            "site_name": "E-USAM",
            "current_year": timezone.now().year,
        }

        try:
            html_content = NotificationService.render_email_template(
                "emails/notification.html", context
            )
        except Exception as e:
            logger.warning(f"Template not found, using default: {e}")
            html_content = f"""
            <html>
            <body>
                <h2>{notification.title}</h2>
                <p>{notification.body}</p>
                {f'<a href="{notification.action_url}">{notification.action_text}</a>' if notification.action_url else ''}
            </body>
            </html>
            """

        return NotificationService.send_email_with_retry(
            subject=notification.title,
            to_email=user.email,
            html_content=html_content,
            text_content=notification.body,
            category=NOTIF_TYPE_CATEGORIES.get(notification.notif_type, ""),
        )

    @staticmethod
    def send_enrollment_confirmation_email(user, course):
        """
        Send enrollment confirmation email.

        Args:
            user: User object
            course: Course object

        Returns:
            bool: True if email sent successfully
        """
        context = {
            "user": user,
            "course": course,
            "site_name": "E-USAM",
            "current_year": timezone.now().year,
        }

        try:
            html_content = NotificationService.render_email_template(
                "emails/enrollment_confirmation.html", context
            )
        except Exception:
            html_content = f"""
            <html>
            <body>
                <h2>Welcome to {course.title}!</h2>
                <p>You have been enrolled in {course.title}. Start learning now!</p>
            </body>
            </html>
            """

        return NotificationService.send_email_with_retry(
            subject=f"Welcome to {course.title}!",
            to_email=user.email,
            html_content=html_content,
            text_content=f"You have been enrolled in {course.title}. Start learning now!",
            category="enrollment",
        )

    @staticmethod
    def send_achievement_email(user, badge):
        """
        Send achievement/badge earned email.

        Args:
            user: User object
            badge: Badge object

        Returns:
            bool: True if email sent successfully
        """
        context = {
            "user": user,
            "badge": badge,
            "site_name": "E-USAM",
            "current_year": timezone.now().year,
        }

        try:
            html_content = NotificationService.render_email_template(
                "emails/achievement.html", context
            )
        except Exception:
            html_content = f"""
            <html>
            <body>
                <h2>🎉 Achievement Unlocked!</h2>
                <p>Congratulations! You've earned the <strong>{badge.title}</strong> badge!</p>
                <p>{badge.description}</p>
            </body>
            </html>
            """

        return NotificationService.send_email_with_retry(
            subject=f"🎉 You earned the {badge.title} badge!",
            to_email=user.email,
            html_content=html_content,
            text_content=f"Congratulations! You've earned the {badge.title} badge!",
            category="achievement",
        )

    @staticmethod
    def send_streak_warning_email(user, streak_days):
        """
        Send streak warning email (risk of losing streak).

        Args:
            user: User object
            streak_days: Current streak days

        Returns:
            bool: True if email sent successfully
        """
        context = {
            "user": user,
            "streak_days": streak_days,
            "site_name": "E-USAM",
            "current_year": timezone.now().year,
        }

        try:
            html_content = NotificationService.render_email_template(
                "emails/streak_warning.html", context
            )
        except Exception:
            html_content = f"""
            <html>
            <body>
                <h2>🔥 Don't lose your streak!</h2>
                <p>Your {streak_days}-day learning streak is at risk!</p>
                <p>Complete a lesson today to keep your streak going.</p>
            </body>
            </html>
            """

        return NotificationService.send_email_with_retry(
            subject=f"🔥 Your {streak_days}-day streak is at risk!",
            to_email=user.email,
            html_content=html_content,
            text_content=f"Your {streak_days}-day learning streak is at risk! Complete a lesson today.",
            category="streak_reminder",
        )

    @staticmethod
    def send_course_completion_email(user, course, certificate_url=None):
        """
        Send course completion email with optional certificate.

        Args:
            user: User object
            course: Course object
            certificate_url: URL to certificate (optional)

        Returns:
            bool: True if email sent successfully
        """
        context = {
            "user": user,
            "course": course,
            "certificate_url": certificate_url,
            "site_name": "E-USAM",
            "current_year": timezone.now().year,
        }

        try:
            html_content = NotificationService.render_email_template(
                "emails/course_completion.html", context
            )
        except Exception:
            html_content = f"""
            <html>
            <body>
                <h2>🎓 Course Completed!</h2>
                <p>Congratulations! You've completed {course.title}!</p>
                {f'<a href="{certificate_url}">View your certificate</a>' if certificate_url else ''}
            </body>
            </html>
            """

        return NotificationService.send_email_with_retry(
            subject=f"🎓 You completed {course.title}!",
            to_email=user.email,
            html_content=html_content,
            text_content=f"Congratulations! You've completed {course.title}!",
            category="course_completion",
        )

    @staticmethod
    def send_reengagement_email(user, days_inactive):
        """
        Send re-engagement email to inactive users.

        Args:
            user: User object
            days_inactive: Number of days since last activity

        Returns:
            bool: True if email sent successfully
        """
        context = {
            "user": user,
            "days_inactive": days_inactive,
            "site_name": "E-USAM",
            "current_year": timezone.now().year,
        }

        try:
            html_content = NotificationService.render_email_template(
                "emails/reengagement.html", context
            )
        except Exception:
            html_content = f"""
            <html>
            <body>
                <h2>We miss you!</h2>
                <p>It's been {days_inactive} days since your last learning session.</p>
                <p>Come back and continue your learning journey!</p>
            </body>
            </html>
            """

        return NotificationService.send_email_with_retry(
            subject="We miss you! Come back to learning",
            to_email=user.email,
            html_content=html_content,
            text_content=f"It's been {days_inactive} days since your last learning session. Come back!",
            category="reengagement",
        )

    @staticmethod
    def send_weekly_digest(user, stats):
        """
        Send weekly learning digest email.

        Args:
            user: User object
            stats: Dictionary with weekly stats

        Returns:
            bool: True if email sent successfully
        """
        context = {
            "user": user,
            "stats": stats,
            "site_name": "E-USAM",
            "current_year": timezone.now().year,
        }

        try:
            html_content = NotificationService.render_email_template(
                "emails/weekly_digest.html", context
            )
        except Exception:
            html_content = f"""
            <html>
            <body>
                <h2>Your Weekly Learning Summary</h2>
                <ul>
                    <li>Cards completed: {stats.get('cards_completed', 0)}</li>
                    <li>XP earned: {stats.get('xp_earned', 0)}</li>
                    <li>Learning time: {stats.get('learning_minutes', 0)} minutes</li>
                </ul>
            </body>
            </html>
            """

        return NotificationService.send_email_with_retry(
            subject="Your Weekly Learning Summary",
            to_email=user.email,
            html_content=html_content,
            text_content=f"Weekly summary: {stats.get('cards_completed', 0)} cards, {stats.get('xp_earned', 0)} XP",
            category="digest",
        )

    @staticmethod
    def send_level_up_email(user, new_level, level_name):
        """
        Send level up email.

        Args:
            user: User object
            new_level: New level number
            level_name: Name of the new level

        Returns:
            bool: True if email sent successfully
        """
        context = {
            "user": user,
            "new_level": new_level,
            "level_name": level_name,
            "site_name": "E-USAM",
            "current_year": timezone.now().year,
        }

        try:
            html_content = NotificationService.render_email_template(
                "emails/level_up.html", context
            )
        except Exception:
            html_content = f"""
            <html>
            <body>
                <h2>⬆️ Level Up!</h2>
                <p>Congratulations! You've reached Level {new_level}: {level_name}!</p>
            </body>
            </html>
            """

        return NotificationService.send_email_with_retry(
            subject=f"⬆️ You reached Level {new_level}!",
            to_email=user.email,
            html_content=html_content,
            text_content=f"Congratulations! You've reached Level {new_level}: {level_name}!",
            category="achievement",
        )

    @staticmethod
    def send_certificate_earned(user, certificate):
        """
        Send notification when user earns certificate.

        Args:
            user: User object
            certificate: Certificate object

        Returns:
            bool: True if email sent successfully
        """
        from api.notifications.models import Notification

        # Prepare email content
        certificate_url = (
            certificate.pdf_file.url if certificate.pdf_file else "Processing..."
        )
        share_url = getattr(certificate, "share_url", f"/certificates/{certificate.id}")

        context = {
            "user": user,
            "certificate": certificate,
            "certificate_url": certificate_url,
            "share_url": share_url,
            "site_name": "E-USAM",
            "current_year": timezone.now().year,
        }

        try:
            html_content = NotificationService.render_email_template(
                "emails/certificate_earned.html", context
            )
        except Exception:
            html_content = f"""
            <html>
            <body>
                <h2>🎓 Certificate Earned: {certificate.course.title}</h2>
                <p>Congratulations {user.get_full_name() or user.email}!</p>
                <p>You have successfully completed <strong>{certificate.course.title}</strong> and earned your certificate!</p>
                <ul>
                    <li><strong>Certificate ID:</strong> {certificate.certificate_id}</li>
                    <li><strong>Completion Date:</strong> {certificate.completion_date.strftime('%B %d, %Y') if certificate.completion_date else 'N/A'}</li>
                    <li><strong>XP Earned:</strong> {getattr(certificate, 'total_xp_earned', 'N/A')}</li>
                </ul>
                <p><a href="{certificate_url}">Download your certificate</a></p>
                <p><a href="{share_url}">Share your achievement</a></p>
                <p>Keep up the great work!</p>
                <p>Best regards,<br>The E-USAM Team</p>
            </body>
            </html>
            """

        text_content = f"""
        Congratulations {user.get_full_name() or user.email}!
        
        You have successfully completed {certificate.course.title} and earned your certificate!
        
        Certificate ID: {certificate.certificate_id}
        Completion Date: {certificate.completion_date.strftime('%B %d, %Y') if certificate.completion_date else 'N/A'}
        XP Earned: {getattr(certificate, 'total_xp_earned', 'N/A')}
        
        Download your certificate: {certificate_url}
        Share your achievement: {share_url}
        
        Keep up the great work!
        
        Best regards,
        The E-USAM Team
        """

        # Send email
        email_sent = NotificationService.send_email_with_retry(
            subject=f"🎓 Certificate Earned: {certificate.course.title}",
            to_email=user.email,
            html_content=html_content,
            text_content=text_content,
            category="certificate",
        )

        # Create in-app notification
        Notification.objects.create(
            user=user,
            notif_type="achievement",
            title="Certificate Earned!",
            body=f"You earned a certificate for completing {certificate.course.title}",
            action_url=f"/certificates/{certificate.id}",
            action_text="View Certificate",
            related_type="certificate",
            related_id=certificate.id,
        )

        return email_sent


# Convenience functions for backward compatibility
def send_email_with_retry(
    subject, to_email, html_content, text_content=None, max_retries=3,
    user=None, tag="", category="",
):
    return NotificationService.send_email_with_retry(
        subject, to_email, html_content, text_content, max_retries,
        user=user, tag=tag, category=category,
    )


def render_email_template(template_name, context):
    return NotificationService.render_email_template(template_name, context)


def send_notification_email(user, notification):
    return NotificationService.send_notification_email(user, notification)


def send_enrollment_confirmation_email(user, course):
    return NotificationService.send_enrollment_confirmation_email(user, course)


# Singleton instance
_notification_service = None


def get_notification_service():
    """Get or create notification service instance"""
    global _notification_service
    if _notification_service is None:
        _notification_service = NotificationService()
    return _notification_service
