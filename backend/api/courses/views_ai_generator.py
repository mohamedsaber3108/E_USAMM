"""
Platform-Aware AI Course Generator API Views
"""
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAdminUser
from services.platform_aware_course_generator import get_platform_aware_generator
import logging

logger = logging.getLogger(__name__)


class AIGenerateCourseView(APIView):
    """
    API endpoint to generate platform-native courses using AI.

    POST /api/v1/courses/generate-ai/
    {
        "title": "Python Basics",
        "description": "Learn Python programming fundamentals",
        "difficulty": "beginner",  // optional
        "language": "en",  // optional
        "cards": 30,  // optional, minimum 30
        "publish": false  // optional
    }
    """
    permission_classes = [IsAdminUser]

    def post(self, request):
        """Generate a complete platform-native course using AI."""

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
        target_cards = request.data.get('cards', 30)
        publish = request.data.get('publish', False)
        instructor_email = request.user.email

        # Validate difficulty
        if difficulty not in ['beginner', 'intermediate', 'advanced']:
            return Response(
                {"error": "Invalid difficulty. Must be: beginner, intermediate, or advanced"},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Validate card count
        if target_cards < 30:
            return Response(
                {"error": "Card count must be at least 30"},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            # Get platform-aware generator service
            generator = get_platform_aware_generator()

            # Generate course
            logger.info(f"Generating platform-native course: {title} by {instructor_email}")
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
                course.status = 'published'
                course.published_at = course.updated_at
                course.save()

            # Return response
            return Response({
                "success": True,
                "message": "Platform-native course generated successfully",
                "course": {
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
            }, status=status.HTTP_201_CREATED)

        except Exception as e:
            logger.error(f"Error generating course: {e}", exc_info=True)
            return Response(
                {"error": f"Failed to generate course: {str(e)}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class AIBulkGenerateCoursesView(APIView):
    """
    Bulk generate multiple platform-native courses from a list.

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
        """Generate multiple platform-native courses in bulk."""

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
        generator = get_platform_aware_generator()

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
                    target_card_count=course_data.get('cards', 30),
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
