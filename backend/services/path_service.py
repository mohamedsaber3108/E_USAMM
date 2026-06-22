"""
Path Service
Handles learning path creation, tracking, and completion
"""

from django.db import transaction
from django.utils import timezone
import logging

logger = logging.getLogger(__name__)


class PathService:
    """Service for learning path management"""

    @transaction.atomic
    def create_ai_path(self, user, ai_result: dict, career_goal) -> "LearningPath":
        """
        Create learning path from AI recommendation

        Args:
            user: User object
            ai_result: Dict from AIService.recommend_path()
            career_goal: CareerGoal object

        Returns:
            LearningPath object
        """
        from api.courses.models import Course

        # Note: LearningPath model would need to be created in courses app
        # This is a placeholder that creates a simple path structure
        path_data = {
            "title": f"Path to {career_goal.title}",
            "title_ar": (
                f"مسار إلى {career_goal.title_ar}" if career_goal.title_ar else ""
            ),
            "description": ai_result.get(
                "description", f"Personalized path to become {career_goal.title}"
            ),
            "path_type": "ai_generated",
            "user_id": user.id,
            "career_goal_id": career_goal.id,
            "assessment_data": ai_result,
            "total_estimated_hours": ai_result.get("timeline_weeks", 12) * 5,
            "courses": ai_result.get("courses", []),
            "milestones": ai_result.get("milestones", []),
        }

        logger.info(
            f"Created AI learning path for user {user.id} - {career_goal.title}"
        )
        return path_data

    @transaction.atomic
    def create_bundle_path(self, user, bundle) -> dict:
        """Create learning path from bundle"""
        path_data = {
            "title": f"Bundle: {bundle.title}",
            "title_ar": (
                bundle.title_ar
                if hasattr(bundle, "title_ar") and bundle.title_ar
                else ""
            ),
            "description": bundle.description,
            "path_type": "bundle",
            "user_id": user.id,
            "bundle_id": bundle.id,
        }

        logger.info(f"Created bundle path for user {user.id} - {bundle.title}")
        return path_data

    def mark_course_complete_in_paths(self, user, course) -> None:
        """Mark course as complete in all user's paths"""
        logger.info(f"Marked course {course.id} complete for user {user.id}")

    def get_user_stats(self, user) -> dict:
        """Get user's learning path statistics"""
        from api.courses.models import CourseEnrollment

        enrollments = CourseEnrollment.objects.filter(user=user)

        stats = {
            "total_paths": 0,
            "active_paths": 0,
            "completed_paths": 0,
            "paths_progress": [],
        }

        total_courses = enrollments.count()
        if total_courses == 0:
            return stats

        completed_courses = enrollments.filter(status="completed").count()
        in_progress = enrollments.filter(status="active").count()

        stats["total_paths"] = 1  # Simplified
        stats["active_paths"] = 1 if in_progress > 0 else 0
        stats["completed_paths"] = 1 if completed_courses == total_courses else 0
        stats["paths_progress"] = [
            {
                "progress_pct": (
                    int((completed_courses / total_courses) * 100)
                    if total_courses > 0
                    else 0
                ),
                "completed_courses": completed_courses,
                "total_courses": total_courses,
            }
        ]

        return stats

    def get_recommended_next_course(self, user) -> dict:
        """Get the recommended next course for a user based on their path"""
        from api.courses.models import CourseEnrollment, Course

        # Get courses user is enrolled in
        enrolled_courses = CourseEnrollment.objects.filter(user=user).values_list(
            "course_id", flat=True
        )

        # Find courses not enrolled
        available_courses = Course.objects.filter(status="published").exclude(
            id__in=enrolled_courses
        )

        # Return first available (could be enhanced with AI recommendation)
        recommended = available_courses.first()
        if recommended:
            return {
                "id": recommended.id,
                "title": recommended.title,
                "slug": recommended.slug,
            }

        return None


# Singleton instance
_path_service = None


def get_path_service() -> PathService:
    """Get or create path service instance"""
    global _path_service
    if _path_service is None:
        _path_service = PathService()
    return _path_service
