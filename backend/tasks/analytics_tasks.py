"""
Analytics Background Tasks
Async processing for analytics and reporting
"""

import logging
from django.utils import timezone
from datetime import timedelta

logger = logging.getLogger(__name__)


def update_course_analytics(course_id: int):
    """
    Update analytics for a specific course
    """
    from api.courses.models import Course, CourseEnrollment
    from api.analytics.models import CourseAnalytics

    try:
        course = Course.objects.get(id=course_id)

        # Get or create analytics record
        analytics, created = CourseAnalytics.objects.get_or_create(course=course)

        # Calculate enrollment stats
        enrollments = CourseEnrollment.objects.filter(course=course)
        analytics.total_enrollments = enrollments.count()
        analytics.active_enrollments = enrollments.filter(status="active").count()

        completed = enrollments.filter(status="completed").count()
        if analytics.total_enrollments > 0:
            analytics.completion_rate = (completed / analytics.total_enrollments) * 100

        # Calculate progress stats
        active_enrollments = enrollments.filter(status="active")
        if active_enrollments.exists():
            from django.db.models import Avg

            result = active_enrollments.aggregate(
                avg_progress=Avg("progress_percentage")
            )
            analytics.avg_progress_percentage = result["avg_progress"] or 0

        # Update review stats
        reviews = course.reviews.filter(is_approved=True)
        analytics.total_reviews = reviews.count()
        if analytics.total_reviews > 0:
            from django.db.models import Avg

            result = reviews.aggregate(avg_rating=Avg("rating"))
            analytics.avg_rating = result["avg_rating"] or 0

        analytics.save()

        logger.info(f"Updated analytics for course {course_id}")

        return {"success": True, "analytics_id": analytics.id}

    except Exception as e:
        logger.error(f"Course analytics update failed: {e}")
        return {"success": False, "error": str(e)}


def update_user_learning_stats(user_id: int):
    """
    Update learning stats for a specific user
    """
    from api.users.models import User
    from api.courses.models import CourseEnrollment, CardProgress
    from api.analytics.models import UserLearningStats

    try:
        user = User.objects.get(id=user_id)

        # Get or create stats record
        stats, created = UserLearningStats.objects.get_or_create(user=user)

        # Course stats
        enrollments = CourseEnrollment.objects.filter(user=user)
        stats.courses_enrolled = enrollments.count()
        stats.courses_completed = enrollments.filter(status="completed").count()
        stats.courses_in_progress = enrollments.filter(status="active").count()

        # Card stats
        card_progress = CardProgress.objects.filter(enrollment__user=user)
        stats.total_cards_revealed = card_progress.filter(is_revealed=True).count()
        stats.total_cards_completed = card_progress.filter(is_completed=True).count()
        stats.total_quizzes_passed = card_progress.filter(
            is_completed=True, is_correct=True
        ).count()

        # Get streak and XP from profile
        try:
            profile = user.profile
            stats.current_streak = profile.current_streak
            stats.longest_streak = profile.longest_streak
            stats.total_xp = profile.total_xp
            stats.current_level = profile.current_level
        except Exception:
            logger.debug("No profile found for user %s, skipping streak/XP stats", user_id)

        stats.save()

        logger.info(f"Updated learning stats for user {user_id}")

        return {"success": True, "stats_id": stats.id}

    except Exception as e:
        logger.error(f"User learning stats update failed: {e}")
        return {"success": False, "error": str(e)}


def update_platform_metrics():
    """
    Update platform-wide metrics
    """
    from api.users.models import User
    from api.courses.models import Course, CourseEnrollment
    from api.gamification.models import XPTransaction, UserBadge
    from api.analytics.models import PlatformMetrics, UserActivity
    from django.db.models import Sum

    try:
        # Get or create the singleton metrics record
        metrics, created = PlatformMetrics.objects.get_or_create(id=1)

        # User metrics
        today = timezone.now().date()
        week_ago = today - timedelta(days=7)
        month_ago = today - timedelta(days=30)

        metrics.total_users = User.objects.count()

        # Active users (users with activity in time period)
        metrics.active_users_today = (
            UserActivity.objects.filter(created_at__date=today)
            .values("user")
            .distinct()
            .count()
        )

        metrics.active_users_weekly = (
            UserActivity.objects.filter(created_at__date__gte=week_ago)
            .values("user")
            .distinct()
            .count()
        )

        metrics.active_users_monthly = (
            UserActivity.objects.filter(created_at__date__gte=month_ago)
            .values("user")
            .distinct()
            .count()
        )

        # Course metrics
        metrics.total_courses = Course.objects.filter(status="published").count()
        metrics.total_enrollments = CourseEnrollment.objects.count()
        metrics.total_completions = CourseEnrollment.objects.filter(
            status="completed"
        ).count()

        # Engagement metrics
        xp_result = XPTransaction.objects.aggregate(total=Sum("amount"))
        metrics.total_xp_awarded = xp_result["total"] or 0

        metrics.total_badges_earned = UserBadge.objects.count()

        from api.courses.models import CardProgress

        metrics.total_cards_revealed = CardProgress.objects.filter(
            is_revealed=True
        ).count()

        metrics.save()

        logger.info("Updated platform metrics")

        return {"success": True}

    except Exception as e:
        logger.error(f"Platform metrics update failed: {e}")
        return {"success": False, "error": str(e)}


def track_user_activity(
    user_id: int,
    activity_type: str,
    metadata: dict = None,
    session_id: str = "",
    platform: str = "",
    device_type: str = "",
):
    """
    Track a user activity for analytics
    """
    from api.users.models import User
    from api.analytics.models import UserActivity

    try:
        user = User.objects.get(id=user_id)

        activity = UserActivity.objects.create(
            user=user,
            activity_type=activity_type,
            metadata=metadata or {},
            session_id=session_id,
            platform=platform,
            device_type=device_type,
        )

        logger.info(f"Tracked activity for user {user_id}: {activity_type}")

        return {"success": True, "activity_id": activity.id}

    except Exception as e:
        logger.error(f"Activity tracking failed: {e}")
        return {"success": False, "error": str(e)}


def generate_weekly_report():
    """
    Generate weekly analytics report
    """
    from api.analytics.models import PlatformMetrics, UserLearningStats
    from api.users.models import User
    from api.courses.models import Course

    try:
        # Get current metrics
        metrics = PlatformMetrics.objects.first()

        report = {
            "generated_at": timezone.now().isoformat(),
            "users": {
                "total": metrics.total_users if metrics else User.objects.count(),
                "active_weekly": metrics.active_users_weekly if metrics else 0,
            },
            "courses": {
                "total": (
                    metrics.total_courses
                    if metrics
                    else Course.objects.filter(status="published").count()
                ),
                "enrollments": metrics.total_enrollments if metrics else 0,
                "completions": metrics.total_completions if metrics else 0,
            },
            "engagement": {
                "xp_awarded": metrics.total_xp_awarded if metrics else 0,
                "badges_earned": metrics.total_badges_earned if metrics else 0,
            },
        }

        logger.info("Generated weekly report")

        return {"success": True, "report": report}

    except Exception as e:
        logger.error(f"Weekly report generation failed: {e}")
        return {"success": False, "error": str(e)}
