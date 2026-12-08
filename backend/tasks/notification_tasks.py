"""
Notification Background Tasks
Async processing for notifications and emails
"""

import logging
from django.utils import timezone
from datetime import timedelta

logger = logging.getLogger(__name__)

# Every job that sends email goes on this rq queue (served by eusam-rq-email-worker).
EMAIL_QUEUE = "email"


def email_queue():
    import django_rq

    return django_rq.get_queue(EMAIL_QUEUE)


def send_daily_digest(user_id: int):
    """
    Send daily activity digest to user
    """
    from api.users.models import User
    from api.notifications.models import Notification
    from services.notification_service import marketing_blocked, send_email_with_retry

    if marketing_blocked("digest"):  # check first, log nothing as sent
        return {"success": True, "sent": False, "blocked": True}

    try:
        user = User.objects.get(id=user_id)

        # Get unread notifications from last 24 hours
        yesterday = timezone.now() - timedelta(hours=24)
        notifications = Notification.objects.filter(
            user=user, created_at__gte=yesterday, is_read=False
        )

        if not notifications.exists():
            logger.info(f"No notifications for daily digest: user {user_id}")
            return {"success": True, "sent": False}

        # Build digest content
        notif_list = "\n".join(
            [f"- {n.title}: {n.body[:100]}" for n in notifications[:10]]
        )

        html_content = f"""
        <h2>Your Daily Summary</h2>
        <p>Here's what you missed in the last 24 hours:</p>
        <ul>
        {notif_list}
        </ul>
        <p><a href="https://e-usam.com/notifications">View all notifications</a></p>
        """

        sent = send_email_with_retry(
            subject="Your Daily E-USAM Summary",
            to_email=user.email,
            html_content=html_content,
            category="digest",
        )

        if sent:
            logger.info(f"Daily digest sent to user {user_id}")

        return {"success": True, "sent": sent}

    except Exception as e:
        logger.error(f"Daily digest failed: {e}")
        return {"success": False, "error": str(e)}


def send_streak_reminder(user_id: int):
    """
    Send streak warning reminder to user
    """
    from api.users.models import User
    from services.notification_service import marketing_blocked, send_email_with_retry

    if marketing_blocked("streak_reminder"):  # check first, log nothing as sent
        return {"success": True, "sent": False, "blocked": True}

    try:
        user = User.objects.get(id=user_id)

        try:
            profile = user.profile
            current_streak = profile.current_streak
        except:
            current_streak = 0

        html_content = f"""
        <h2>Don't lose your streak! 🔥</h2>
        <p>You're on a <strong>{current_streak} day streak</strong>!</p>
        <p>Keep your momentum going by completing a lesson today.</p>
        <p><a href="https://e-usam.com/dashboard">Continue Learning</a></p>
        """

        sent = send_email_with_retry(
            subject=f"Keep your {current_streak}-day streak going! 🔥",
            to_email=user.email,
            html_content=html_content,
            category="streak_reminder",
        )

        if sent:
            logger.info(f"Streak reminder sent to user {user_id}")

        return {"success": True, "sent": sent}

    except Exception as e:
        logger.error(f"Streak reminder failed: {e}")
        return {"success": False, "error": str(e)}


def send_reengagement_email(user_id: int, days_inactive: int):
    """
    Send re-engagement email to inactive user
    """
    from api.users.models import User
    from api.courses.models import CourseEnrollment
    from services.ai_service import get_ai_service
    from services.notification_service import marketing_blocked, send_email_with_retry

    if marketing_blocked("reengagement"):  # skip the AI call too
        return {"success": True, "sent": False, "blocked": True}

    try:
        user = User.objects.get(id=user_id)

        # Get user's last course
        last_enrollment = (
            CourseEnrollment.objects.filter(user=user)
            .order_by("-last_accessed_at")
            .first()
        )

        last_course = (
            last_enrollment.course.title if last_enrollment else "your courses"
        )
        progress = last_enrollment.progress_percentage if last_enrollment else 0

        try:
            career_goal = user.profile.career_goals.first()
            goal_title = career_goal.title if career_goal else "your goals"
        except:
            goal_title = "your goals"

        # Generate personalized message
        ai = get_ai_service()
        message = ai.generate_reengagement(
            user_name=user.first_name or user.email,
            days_inactive=days_inactive,
            last_course=last_course,
            progress=int(progress),
            career_goal=goal_title,
        )

        html_content = f"""
        <h2>{message.get('subject', 'We miss you!')}</h2>
        <p>{message.get('body', 'Come back and continue your learning journey.')}</p>
        <p><a href="https://e-usam.com/dashboard">{message.get('cta', 'Continue Learning')}</a></p>
        """

        sent = send_email_with_retry(
            subject=message.get("subject", "We miss you!"),
            to_email=user.email,
            html_content=html_content,
            category="reengagement",
        )

        logger.info(f"Re-engagement email sent to user {user_id}")

        return {"success": True, "sent": sent}

    except Exception as e:
        logger.error(f"Re-engagement email failed: {e}")
        return {"success": False, "error": str(e)}


def send_course_completion_email(user_id: int, course_id: int):
    """
    Send course completion congratulations email
    """
    from api.users.models import User
    from api.courses.models import Course
    from services.notification_service import send_email_with_retry

    try:
        user = User.objects.get(id=user_id)
        course = Course.objects.get(id=course_id)

        html_content = f"""
        <h2>🎉 Congratulations!</h2>
        <p>You've completed <strong>{course.title}</strong>!</p>
        <p>Great job on finishing this course. Keep up the amazing work!</p>
        <p><a href="https://e-usam.com/courses">Explore more courses</a></p>
        """

        sent = send_email_with_retry(
            subject=f"🎉 You completed {course.title}!",
            to_email=user.email,
            html_content=html_content,
            user=user,
            tag=f"course_completion:{user_id}:{course_id}",
            category="course_completion",
        )

        if sent:
            logger.info(f"Course completion email sent to user {user_id}")
        else:
            logger.error(f"Course completion email not sent to user {user_id}")

        return {"success": True, "sent": sent}

    except Exception as e:
        logger.error(f"Course completion email failed: {e}")
        return {"success": False, "error": str(e)}


def scheduled_streak_warnings():
    """
    Scheduled task: Send streak warning emails to users whose streak is about to break.
    Runs daily at 8 AM via django-crontab.
    """
    from api.core.models import PlatformSettings
    from api.users.models import User
    from api.notifications.models import NotificationPreference

    settings = PlatformSettings.load()
    if not settings.email_automation_enabled:
        logger.info("Email automation disabled, skipping streak warnings")
        return {"sent": 0}
    from services.notification_service import marketing_blocked

    if marketing_blocked("streak_reminder"):
        logger.info("Streak warnings skipped: blocked by EMAIL_REMINDERS_MARKETING_BLOCKED")
        return {"sent": 0, "blocked": True}

    hours_threshold = settings.streak_warning_hours_before
    cutoff = timezone.now() - timedelta(hours=24 - hours_threshold)

    sent_count = 0
    users_with_streaks = User.objects.filter(
        is_active=True,
        profile__current_streak__gte=3,
        profile__last_activity_date__lte=cutoff.date(),
    ).select_related("profile")[:100]

    for user in users_with_streaks:
        prefs = NotificationPreference.objects.filter(user=user).first()
        if prefs and not prefs.email_streak_warnings:
            continue
        email_queue().enqueue(send_streak_reminder, user.id)
        sent_count += 1

    logger.info(f"Streak warnings queued: {sent_count}")
    return {"sent": sent_count}


def scheduled_weekly_digest():
    """
    Scheduled task: Send weekly digest emails to opted-in users.
    Runs weekly (Sundays) via django-crontab.
    """
    from api.core.models import PlatformSettings
    from api.users.models import User
    from api.notifications.models import NotificationPreference

    settings = PlatformSettings.load()
    if not settings.email_automation_enabled:
        logger.info("Email automation disabled, skipping weekly digest")
        return {"sent": 0}
    from services.notification_service import marketing_blocked

    if marketing_blocked("digest"):
        logger.info("Weekly digest skipped: blocked by EMAIL_REMINDERS_MARKETING_BLOCKED")
        return {"sent": 0, "blocked": True}

    sent_count = 0
    active_users = User.objects.filter(
        is_active=True,
        last_login__gte=timezone.now() - timedelta(days=90),
    )[:500]

    for user in active_users:
        prefs = NotificationPreference.objects.filter(user=user).first()
        if prefs and not prefs.digest_enabled:
            continue
        email_queue().enqueue(send_daily_digest, user.id)
        sent_count += 1

    logger.info(f"Weekly digest queued: {sent_count}")
    return {"sent": sent_count}


def scheduled_reengagement_scan():
    """
    Scheduled task: Send re-engagement emails to inactive users.
    Runs daily via django-crontab.
    """
    from api.core.models import PlatformSettings
    from api.users.models import User
    from api.notifications.models import NotificationPreference

    settings = PlatformSettings.load()
    if not settings.email_automation_enabled:
        logger.info("Email automation disabled, skipping re-engagement scan")
        return {"sent": 0}
    from services.notification_service import marketing_blocked

    if marketing_blocked("reengagement"):
        logger.info("Re-engagement scan skipped: blocked by EMAIL_REMINDERS_MARKETING_BLOCKED")
        return {"sent": 0, "blocked": True}

    days_threshold = settings.reengagement_days_threshold
    inactive_since = timezone.now() - timedelta(days=days_threshold)
    too_old = timezone.now() - timedelta(days=90)

    inactive_users = User.objects.filter(
        is_active=True,
        last_login__lt=inactive_since,
        last_login__gt=too_old,
    ).exclude(
        last_login__isnull=True,
    )[:50]

    sent_count = 0
    for user in inactive_users:
        prefs = NotificationPreference.objects.filter(user=user).first()
        if prefs and not prefs.email_promotions:
            continue
        days_inactive = (timezone.now() - user.last_login).days
        email_queue().enqueue(send_reengagement_email, user.id, days_inactive)
        sent_count += 1

    logger.info(f"Re-engagement emails queued: {sent_count}")
    return {"sent": sent_count}


def send_new_course_announcement(course_id: int):
    """
    Send new course announcement email to interested users.
    Called when a new course is published.
    """
    from api.users.models import User
    from api.courses.models import Course, CourseEnrollment
    from api.notifications.models import NotificationPreference
    from services.notification_service import marketing_blocked, send_email_with_retry

    if marketing_blocked("new_course_announcement"):
        return {"success": True, "sent": 0, "blocked": True}

    try:
        course = Course.objects.get(id=course_id)

        interested_users = User.objects.filter(
            is_active=True,
            enrollments__course__category=course.category,
        ).distinct()[:200]

        sent_count = 0
        for user in interested_users:
            prefs = NotificationPreference.objects.filter(user=user).first()
            if prefs and not prefs.email_promotions:
                continue

            html_content = f"""
            <h2>New Course Available! 🎓</h2>
            <p>A new course you might be interested in is now available:</p>
            <h3>{course.title}</h3>
            <p>{(course.description or '')[:200]}...</p>
            <p><a href="https://edu.usamif.com/courses/{course.slug}">Start Learning</a></p>
            """

            send_email_with_retry(
                subject=f"New Course: {course.title}",
                to_email=user.email,
                html_content=html_content,
                category="new_course_announcement",
            )
            sent_count += 1

        logger.info(f"Course announcement sent to {sent_count} users for course #{course_id}")
        return {"success": True, "sent": sent_count}

    except Exception as e:
        logger.error(f"Course announcement failed: {e}")
        return {"success": False, "error": str(e)}


def create_notification(
    user_id: int,
    notif_type: str,
    title: str,
    body: str,
    action_url: str = "",
    related_type: str = "",
    related_id: int = None,
):
    """
    Create a notification for a user
    """
    from api.users.models import User
    from api.notifications.models import Notification

    try:
        user = User.objects.get(id=user_id)

        notification = Notification.objects.create(
            user=user,
            notif_type=notif_type,
            title=title,
            body=body,
            action_url=action_url,
            related_type=related_type,
            related_id=related_id,
        )

        logger.info(f"Notification created for user {user_id}: {title}")

        return {"success": True, "notification_id": notification.id}

    except Exception as e:
        logger.error(f"Notification creation failed: {e}")
        return {"success": False, "error": str(e)}
