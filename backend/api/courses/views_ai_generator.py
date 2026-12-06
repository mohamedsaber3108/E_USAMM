"""
Enhanced AI Course Generator API Views
"""
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAdminUser
from services.enhanced_course_generator import get_enhanced_generator
import logging

logger = logging.getLogger(__name__)


class AIGenerateCourseView(APIView):
    """
    API endpoint to generate courses using Enhanced AI.

    POST /api/v1/courses/generate-ai/
    {
        "title": "Python Basics",
        "description": "Learn Python programming fundamentals",
        "difficulty": "beginner",  // optional
        "language": "en",  // optional
        "cards": 35,  // optional, minimum 35 (platform floor)
        "publish": false,  // optional
        "force": false  // optional — publish even if the quality gate fails (admin override)
    }
    """
    permission_classes = [IsAdminUser]

    # Platform-wide minimum card floor (matches EnhancedCourseGenerator.MINIMUM_CARDS)
    MINIMUM_CARDS = 35

    def post(self, request):
        """Generate a complete course using Enhanced AI."""

        # Validate input
        title = request.data.get('title')
        description = request.data.get('description')

        if not title or not description:
            return Response(
                {"error": "Both 'title' and 'description' are required"},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Get optional parameters
        difficulty = request.data.get('difficulty', 'beginner')
        language = request.data.get('language', 'en')
        target_cards = request.data.get('cards', self.MINIMUM_CARDS)
        publish = request.data.get('publish', False)
        force = request.data.get('force', False)
        instructor_email = request.user.email

        # Validate difficulty
        if difficulty not in ['beginner', 'intermediate', 'advanced']:
            return Response(
                {"error": "Invalid difficulty. Must be: beginner, intermediate, or advanced"},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Validate card count against the platform floor
        if target_cards < self.MINIMUM_CARDS:
            return Response(
                {"error": f"Card count must be at least {self.MINIMUM_CARDS}"},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            # Get enhanced generator service
            generator = get_enhanced_generator()

            # Generate course
            logger.info(f"Generating course with Enhanced AI: {title} by {instructor_email}")
            generated_data = generator.generate_course(
                title=title,
                description=description,
                instructor_email=instructor_email,
                difficulty=difficulty,
                language=language,
                target_card_count=target_cards,
            )

            # Create in database
            course = generator.create_course_in_database(generated_data)

            if not course:
                return Response(
                    {"error": "Failed to create course in database"},
                    status=status.HTTP_500_INTERNAL_SERVER_ERROR
                )

            # Publish if requested
            if publish:
                # Run the full publish-quality gate (Phase 2.3/2.4/2.6) before
                # flipping status live. The gate is ENFORCING: blocking issues
                # keep the course in draft and return 422, unless the admin
                # explicitly passes force=true to override.
                from services.quality_assurance_service import PublishBlocked, ensure_publishable
                try:
                    qa_result = ensure_publishable(course, request.user, override=bool(force), request=request)
                except PublishBlocked as blocked:
                    # Do NOT publish — leave as draft and report why.
                    logger.warning(
                        "Course id=%s blocked from publish by quality gate: %s",
                        course.id, blocked.blocking_issues,
                    )
                    return Response(
                        {
                            "success": False,
                            "message": "Course created as draft — quality gate blocked publishing.",
                            "course": self._course_payload(course),
                            "quality_gate": blocked.payload(),
                            "hint": "Fix the blocking issues and re-publish, or resend with force=true to override.",
                        },
                        status=status.HTTP_400_BAD_REQUEST,
                    )

                quality_gate = {
                    "valid": qa_result["valid"],
                    "blocking_issues": qa_result["blocking_issues"],
                    "warnings": qa_result["warnings"],
                }

                # Gate passed (or force override) — publish.
                course.status = 'published'
                course.published_at = course.updated_at
                course.save()

                if not qa_result["valid"]:
                    logger.warning(
                        "Course id=%s FORCE-published despite %d blocking issue(s): %s",
                        course.id, len(qa_result["blocking_issues"]), qa_result["blocking_issues"],
                    )

                return Response(
                    {
                        "success": True,
                        "message": "Course generated and published successfully",
                        "course": self._course_payload(course),
                        "quality_gate": quality_gate,
                        "forced": bool(force and not qa_result["valid"]),
                    },
                    status=status.HTTP_201_CREATED,
                )

            # Draft (not published): return the course payload,
            # without running the publish-only quality gate.
            return Response({
                "success": True,
                "message": "Course generated successfully",
                "course": self._course_payload(course),
            }, status=status.HTTP_201_CREATED)

        except Exception as e:
            logger.error(f"Error generating course: {e}", exc_info=True)
            return Response(
                {"error": f"Failed to generate course: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @staticmethod
    def _course_payload(course):
        """Shared course response shape for draft/publish/blocked responses."""
        return {
            "id": course.id,
            "title": course.title,
            "title_ar": course.title_ar,
            "slug": course.slug,
            "total_cards": course.total_cards,
            "total_points": course.total_points,
            "status": course.status,
            "difficulty": course.difficulty,
            "duration_hours": course.duration_hours,
            "category": course.category.name if course.category else None,
            "admin_url": f"https://edu.usamif.com/admin/courses/course/{course.id}/change/",
            "public_url": f"https://edu.usamif.com/courses/{course.slug}/",
        }


class AIBulkGenerateCoursesView(APIView):
    """
    Bulk generate multiple courses using Enhanced AI.

    POST /api/v1/courses/generate-ai/bulk/
    {
        "courses": [
            {"title": "Python Basics", "description": "Learn Python", "difficulty": "beginner", "cards": 30},
            {"title": "Web Development", "description": "Build websites", "difficulty": "intermediate", "cards": 35}
        ]
    }
    """
    permission_classes = [IsAdminUser]

    def post(self, request):
        """Generate multiple courses in bulk using Enhanced AI."""

        courses_data = request.data.get('courses', [])

        if not courses_data or not isinstance(courses_data, list):
            return Response(
                {"error": "'courses' must be a non-empty array"},
                status=status.HTTP_400_BAD_REQUEST
            )

        if len(courses_data) > 10:
            return Response(
                {"error": "Maximum 10 courses per bulk request"},
                status=status.HTTP_400_BAD_REQUEST
            )

        results = []
        generator = get_enhanced_generator()

        for idx, course_data in enumerate(courses_data):
            title = course_data.get('title')
            description = course_data.get('description')

            if not title or not description:
                results.append({
                    "index": idx,
                    "success": False,
                    "error": "Missing title or description"
                })
                continue

            try:
                # Generate course
                generated_data = generator.generate_course(
                    title=title,
                    description=description,
                    instructor_email=request.user.email,
                    difficulty=course_data.get('difficulty', 'beginner'),
                    language=course_data.get('language', 'en'),
                    target_card_count=course_data.get('cards', 35),
                )

                # Create in database
                course = generator.create_course_in_database(generated_data)

                if course:
                    results.append({
                        "index": idx,
                        "success": True,
                        "course_id": course.id,
                        "title": course.title,
                        "slug": course.slug,
                        "total_cards": course.total_cards,
                        "category": course.category.name if course.category else None,
                    })
                else:
                    results.append({
                        "index": idx,
                        "success": False,
                        "error": "Failed to create in database"
                    })

            except Exception as e:
                logger.error(f"Error generating course {idx}: {e}")
                results.append({
                    "index": idx,
                    "success": False,
                    "error": str(e)
                })

        # Calculate success rate
        successful = sum(1 for r in results if r.get('success'))

        return Response({
            "total": len(courses_data),
            "successful": successful,
            "failed": len(courses_data) - successful,
            "results": results
        }, status=status.HTTP_200_OK)
