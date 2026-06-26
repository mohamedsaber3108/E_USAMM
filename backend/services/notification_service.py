"""
Notification Service for E-USAM backend.

This module provides user notification functionality for various events
including course enrollments, completions, achievements, and streak reminders.
It integrates with the email service to deliver notifications to users.

Key Features:
    - Course enrollment notifications
    - Course completion notifications
    - Achievement/badge notifications
    - Streak maintenance reminders
    - Weekly progress reports

Example:
    >>> from services.notification_service import get_notification_service
    >>> service = get_notification_service()
    >>> service.send_achievement_notification(
    ...     'user@example.com', 'John', 'First Steps', 'Complete your first lesson'
    ... )
"""

import logging
from typing import Optional

logger = logging.getLogger(__name__)


class NotificationService:
    """
    Service for managing user notifications.

    Provides methods for sending various types of notifications to users
    including course updates, achievements, and reminders. Uses the email
    service for delivery.

    Example:
        >>> service = NotificationService()
        >>> service.send_course_enrollment_notification(
        ...     'user@example.com', 'John', 'Python Basics'
        ... )
    """

    def __init__(self):
        """
        Initialize the notification service.

        Lazily imports and initializes the email service to avoid
        circular import issues.
        """
        # Lazy import to avoid circular import
        from .email_service import get_email_service

        self.email_service = get_email_service()

    def send_course_enrollment_notification(
        self, user_email: str, user_name: str, course_name: str
    ) -> bool:
        """
        Send a notification when a user enrolls in a course.

        Args:
            user_email: The user's email address.
            user_name: The user's display name for personalization.
            course_name: The name of the course the user enrolled in.

        Returns:
            bool: True if the notification was sent successfully, False otherwise.
        """
        return self.email_service.send_course_notification(
            user_email, course_name, f"Welcome to {course_name}! Start learning now."
        )

    def send_course_completion_notification(
        self, user_email: str, user_name: str, course_name: str
    ) -> bool:
        """
        Send a notification when a user completes a course.

        Args:
            user_email: The user's email address.
            user_name: The user's display name for personalization.
            course_name: The name of the completed course.

        Returns:
            bool: True if the notification was sent successfully, False otherwise.
        """
        return self.email_service.send_course_notification(
            user_email, course_name, f"Congratulations on completing {course_name}!"
        )

    def send_achievement_notification(
        self,
        user_email: str,
        user_name: str,
        achievement_name: str,
        achievement_description: str,
    ) -> bool:
        """
        Send a notification when a user earns an achievement.

        Args:
            user_email: The user's email address.
            user_name: The user's display name for personalization.
            achievement_name: The name of the earned achievement.
            achievement_description: A description of the achievement.

        Returns:
            bool: True if the notification was sent successfully, False otherwise.
        """
        return self.email_service.send_achievement_email(
            user_email, user_name, achievement_name, achievement_description
        )

    def send_streak_reminder(
        self, user_email: str, user_name: str, streak_days: int
    ) -> bool:
        """
        Send a streak maintenance reminder.

        Encourages users to continue their learning streak by reminding
        them of their current streak count.

        Args:
            user_email: The user's email address.
            user_name: The user's display name for personalization.
            streak_days: The user's current streak in days.

        Returns:
            bool: True if the notification was sent successfully, False otherwise.
        """
        return self.email_service.send_streak_reminder(
            user_email, user_name, streak_days
        )

    def send_weekly_progress_report(
        self,
        user_email: str,
        user_name: str,
        courses_in_progress: int,
        courses_completed: int,
        points_earned: int,
        current_streak: int,
    ) -> bool:
        """
        Send a weekly progress report to the user.

        Summarizes the user's learning activity for the week including
        courses, points, and streak information.

        Args:
            user_email: The user's email address.
            user_name: The user's display name for personalization.
            courses_in_progress: Number of courses currently in progress.
            courses_completed: Number of courses completed this week.
            points_earned: Total points earned this week.
            current_streak: The user's current learning streak in days.

        Returns:
            bool: True if the report was sent successfully, False otherwise.
        """
        subject = "Your Weekly Progress Report"
        html_content = f"""
        <h1>Weekly Progress Report</h1>
        <p>Hi {user_name},</p>
        <h2>Your Stats This Week:</h2>
        <ul>
            <li>Courses in Progress: {courses_in_progress}</li>
            <li>Courses Completed: {courses_completed}</li>
            <li>Points Earned: {points_earned}</li>
            <li>Current Streak: {current_streak} days</li>
        </ul>
        <p>Keep up the great work!</p>
        """
        return self.email_service.send_email(user_email, subject, html_content)


# Singleton instance
_notification_service_instance: Optional[NotificationService] = None


def get_notification_service() -> NotificationService:
    """
    Get the notification service singleton instance.

    Returns the global NotificationService instance, creating it if
    necessary. Use this function instead of directly instantiating
    NotificationService to ensure consistent state across the application.

    Returns:
        NotificationService: The singleton notification service instance.

    Example:
        >>> service = get_notification_service()
        >>> service.send_streak_reminder('user@example.com', 'John', 7)
    """
    global _notification_service_instance
    if _notification_service_instance is None:
        _notification_service_instance = NotificationService()
    return _notification_service_instance
