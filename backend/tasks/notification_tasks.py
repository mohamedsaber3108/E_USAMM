"""
Notification Background Tasks
Async processing for notifications and emails
"""

import logging
from django.utils import timezone
from datetime import timedelta

logger = logging.getLogger(__name__)


def send_daily_digest(user_id: int):
    """
    Send daily activity digest to user
    """
    from api.users.models import User
    from api.notifications.models import Notification
    from services.notification_service import send_email_with_retry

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
        )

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
    from services.notification_service import send_email_with_retry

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
        )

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
    from services.notification_service import send_email_with_retry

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
        )

        logger.info(f"Course completion email sent to user {user_id}")

        return {"success": True, "sent": sent}

    except Exception as e:
        logger.error(f"Course completion email failed: {e}")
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
