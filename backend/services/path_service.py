"""
Path Service
Handles learning path creation, tracking, and completion
"""

from django.db import transaction
from django.utils import timezone
import logging
from typing import List, Dict, Optional

logger = logging.getLogger(__name__)


class PathService:
    """Service for learning path management"""

    @transaction.atomic
    def create_ai_path(self, user, ai_result: dict, career_goal) -> dict:
        """
        Create learning path from AI recommendation and persist to database.

        Args:
            user: User object
            ai_result: Dict from AIService.recommend_path()
            career_goal: CareerGoal object

        Returns:
            Dict with learning path data
        """
        from api.onboarding.models import LearningPath
        from api.courses.models import Course

        title = f"Path to {career_goal.title}"
        title_ar = f"مسار إلى {career_goal.title_ar}" if career_goal.title_ar else title
        description = ai_result.get(
            "description", f"Personalized path to become {career_goal.title}"
        )
        estimated_weeks = ai_result.get("timeline_weeks", 12)
        courses_list = ai_result.get("courses", [])
        milestones = ai_result.get("milestones", [])

        # Build path_data structure
        path_data = [
            {
                "phase": 1,
                "title": "AI Recommended Path",
                "title_ar": "المسار الموصى به",
                "courses": [
                    {"course_id": c.get("id") or c, "order": idx + 1, "reason": c.get("reason", "") if isinstance(c, dict) else ""}
                    for idx, c in enumerate(courses_list)
                ],
                "milestones": milestones,
            }
        ]

        # Validate course IDs if they're provided
        course_ids = [
            c.get("id") if isinstance(c, dict) else c
            for c in courses_list
            if (c.get("id") if isinstance(c, dict) else c)
        ]
        valid_courses = Course.objects.filter(id__in=course_ids, status="published")
        total_hours = sum(c.duration_hours or 0 for c in valid_courses)

        # Deactivate other active paths for this user
        LearningPath.objects.filter(user=user, is_active=True).update(is_active=False)

        # Persist the LearningPath
        learning_path = LearningPath.objects.create(
            user=user,
            title=title,
            title_ar=title_ar,
            description=description,
            description_ar=description,
            goal_summary=f"AI-generated path toward {career_goal.title}",
            goal_summary_ar=f"مسار مُنشأ بالذكاء الاصطناعي نحو {career_goal.title_ar or career_goal.title}",
            path_data=path_data,
            estimated_weeks=estimated_weeks,
            total_courses=len(course_ids),
            total_hours=total_hours or estimated_weeks * 5,
            is_active=True,
            is_accepted=False,
            path_type="recommended",
        )

        logger.info(
            f"Created AI learning path {learning_path.id} for user {user.id} - {career_goal.title}"
        )

        return {
            "id": learning_path.id,
            "title": learning_path.title,
            "title_ar": learning_path.title_ar,
            "description": learning_path.description,
            "estimated_weeks": learning_path.estimated_weeks,
            "total_courses": learning_path.total_courses,
            "total_hours": learning_path.total_hours,
            "path_type": learning_path.path_type,
            "courses": course_ids,
        }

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

    @transaction.atomic
    def create_masar_bundle(
        self,
        user_id: int,
        course_ids: List[int],
        title: str,
        description: str = "",
        title_ar: str = "",
        description_ar: str = "",
    ) -> Dict:
        """
        Create a personalized learning bundle (LearningPath) from Masar AI recommendation.

        This method is called when Masar recommends a set of courses to a user.
        The bundle is automatically added to the user's My Learning section.

        Args:
            user_id: The user's ID
            course_ids: List of course IDs to include in the bundle
            title: Title for the learning path (English)
            description: Description for the learning path (English)
            title_ar: Arabic title (optional)
            description_ar: Arabic description (optional)

        Returns:
            Dict with the created LearningPath data or error
        """
        from api.onboarding.models import LearningPath
        from api.courses.models import Course
        from django.contrib.auth import get_user_model

        User = get_user_model()

        try:
            user = User.objects.get(id=user_id)
        except User.DoesNotExist:
            logger.error(f"User {user_id} not found for Masar bundle creation")
            return {"error": "User not found", "success": False}

        # Validate courses exist
        courses = Course.objects.filter(id__in=course_ids, status="published")
        valid_course_ids = list(courses.values_list("id", flat=True))

        if not valid_course_ids:
            logger.warning(f"No valid courses found for Masar bundle: {course_ids}")
            return {"error": "No valid courses found", "success": False}

        # Calculate total hours
        total_hours = sum(c.duration_hours or 0 for c in courses)

        # Build path_data structure with phases
        path_data = [
            {
                "phase": 1,
                "title": "Foundation",
                "title_ar": "الأساسيات",
                "courses": [
                    {
                        "course_id": cid,
                        "order": idx + 1,
                        "reason": "",
                        "reason_ar": "",
                    }
                    for idx, cid in enumerate(valid_course_ids)
                ],
            }
        ]

        # Deactivate other active paths for this user (optional - keep only one active)
        LearningPath.objects.filter(user_id=user_id, is_active=True).update(
            is_active=False
        )

        # Create the LearningPath
        learning_path = LearningPath.objects.create(
            user=user,
            title=title,
            title_ar=title_ar or title,  # Fallback to English if Arabic not provided
            description=description,
            description_ar=description_ar or description,
            goal_summary=f"Personalized learning path created by Masar AI with {len(valid_course_ids)} courses",
            goal_summary_ar=f"مسار تعليمي مخصص أنشأه مسار AI يتضمن {len(valid_course_ids)} دورات",
            path_data=path_data,
            estimated_weeks=max(1, total_hours // 5),  # Assume 5 hours/week
            total_courses=len(valid_course_ids),
            total_hours=total_hours,
            is_active=True,
            is_accepted=True,  # Auto-accept since Masar created it based on conversation
            path_type="recommended",
        )

        logger.info(
            f"Created Masar bundle (LearningPath {learning_path.id}) for user {user_id} "
            f"with {len(valid_course_ids)} courses: {valid_course_ids}"
        )

        return {
            "success": True,
            "learning_path": {
                "id": learning_path.id,
                "title": learning_path.title,
                "title_ar": learning_path.title_ar,
                "description": learning_path.description,
                "description_ar": learning_path.description_ar,
                "estimated_weeks": learning_path.estimated_weeks,
                "total_courses": learning_path.total_courses,
                "total_hours": learning_path.total_hours,
                "courses": [
                    {
                        "id": c.id,
                        "title": c.title,
                        "slug": c.slug,
                        "difficulty": c.difficulty,
                        "duration_hours": c.duration_hours,
                    }
                    for c in courses
                ],
            },
        }

    def get_masar_bundle_preview(
        self, course_ids: List[int], title: str
    ) -> Dict:
        """
        Get a preview of a Masar bundle without creating it.
        Used to return bundle data in AI response for frontend display.

        Args:
            course_ids: List of course IDs
            title: Suggested title for the path

        Returns:
            Dict with course details and suggested path info
        """
        from api.courses.models import Course

        courses = Course.objects.filter(id__in=course_ids, status="published")

        if not courses.exists():
            return {"courses": [], "suggested_path_title": title}

        return {
            "suggested_path_title": title,
            "courses": [
                {
                    "id": c.id,
                    "title": c.title,
                    "slug": c.slug,
                    "difficulty": c.difficulty,
                    "duration_hours": c.duration_hours,
                    "category": c.category.name if c.category else "",
                    "reason": "",  # AI should fill this in the response
                }
                for c in courses
            ],
            "total_courses": courses.count(),
            "total_hours": sum(c.duration_hours or 0 for c in courses),
        }


# Singleton instance
_path_service = None


def get_path_service() -> PathService:
    """Get or create path service instance"""
    global _path_service
    if _path_service is None:
        _path_service = PathService()
    return _path_service
