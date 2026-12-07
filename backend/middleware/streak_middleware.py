"""
Streak Middleware
Updates user streak on each authenticated request
"""

import logging
from datetime import date

logger = logging.getLogger(__name__)


class StreakMiddleware:
    """
    Middleware to update user streak on each authenticated request.
    This ensures streaks are tracked for daily activity.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # Process request before view is called
        if hasattr(request, "user") and request.user.is_authenticated:
            self._update_streak(request.user)

        response = self.get_response(request)

        return response

    def _update_streak(self, user):
        """Update user's streak if not already updated today"""
        try:
            # Import here to avoid circular imports
            from api.users.models import UserProfile
            from services.gamification_service import get_gamification_service

            # Get or create profile
            try:
                profile = user.profile
            except UserProfile.DoesNotExist:
                profile = UserProfile.objects.create(user=user)

            today = date.today()

            # Only update once per day
            if profile.last_activity_date == today:
                return

            # Update streak using gamification service
            gamif = get_gamification_service()
            result = gamif.update_streak(user)

            if result.get("streak_extended"):
                logger.info(
                    f"Streak updated for {user.email}: "
                    f"{result.get('current_streak')} days"
                )

        except Exception as e:
            # Don't break the request if streak update fails
            logger.error(f"Error updating streak: {e}")


class ActivityTrackingMiddleware:
    """
    Middleware to track user activities for analytics.
    """

    EXCLUDED_PATHS = [
        "/static/",
        "/media/",
        "/django-admin/jsi18n/",
        "/__debug__/",
        "/health/",
        "/favicon.ico",
    ]

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # Process request
        response = self.get_response(request)

        # Track activity after response
        if hasattr(request, "user") and request.user.is_authenticated:
            self._track_activity(request, response)

        return response

    def _track_activity(self, request, response):
        """Track user activity for analytics"""
        try:
            path = request.path

            # Skip excluded paths
            if any(path.startswith(excluded) for excluded in self.EXCLUDED_PATHS):
                return

            # Skip non-GET requests for now (to reduce noise)
            if request.method != "GET":
                return

            # Skip successful responses only
            if response.status_code >= 400:
                return

            # Import here to avoid circular imports
            from tasks.analytics_tasks import track_user_activity

            # Determine activity type from path
            activity_type = self._get_activity_type(path)

            if activity_type:
                # Track asynchronously (could be queued for background processing)
                track_user_activity(
                    user_id=request.user.id,
                    activity_type=activity_type,
                    metadata={"path": path, "method": request.method},
                    platform="web",
                    device_type=self._get_device_type(request),
                )

        except Exception as e:
            logger.error(f"Error tracking activity: {e}")

    def _get_activity_type(self, path):
        """Determine activity type from request path"""
        if "/courses/" in path:
            if "/content/" in path:
                return "course_view"
            return "course_view"
        elif "/cards/" in path:
            return "card_reveal"
        elif "/dashboard" in path:
            return "login"
        elif "/search" in path:
            return "search"
        elif "/profile" in path:
            return "profile_update"
        elif "/coach" in path:
            return "coach_chat"
        return None

    def _get_device_type(self, request):
        """Determine device type from user agent"""
        user_agent = request.META.get("HTTP_USER_AGENT", "").lower()

        if "mobile" in user_agent or "android" in user_agent or "iphone" in user_agent:
            if "tablet" in user_agent or "ipad" in user_agent:
                return "tablet"
            return "mobile"
        return "desktop"
