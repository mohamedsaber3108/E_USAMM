"""
Admin Views for Course & Bundle Generation
"""
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAdminUser
from services.course_generator import create_course_from_topic, create_bundle_from_topic
from .serializers import CourseSerializer
from .serializers_bundle import CourseBundleSerializer


class GenerateCourseView(APIView):
    """
    POST /api/admin/courses/generate/
    Generate a course using AI

    Body:
    {
        "topic": "Cybersecurity Fundamentals",
        "requirements": "Focus on web security, OWASP Top 10",  // optional
        "category_slug": "web-development"  // optional
    }
    """
    permission_classes = [IsAdminUser]

    def post(self, request):
        topic = request.data.get("topic")
        requirements = request.data.get("requirements", "")
        category_slug = request.data.get("category_slug")

        if not topic:
            return Response(
                {"error": "Topic is required"},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            course = create_course_from_topic(topic, requirements, category_slug)
            if course:
                return Response({
                    "success": True,
                    "message": f"Course created: {course.title}",
                    "course": CourseSerializer(course).data
                }, status=status.HTTP_201_CREATED)
            else:
                return Response({
                    "success": False,
                    "error": "Failed to generate course - check server logs"
                }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        except Exception as e:
            return Response({
                "success": False,
                "error": str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class GenerateBundleView(APIView):
    """
    POST /api/admin/bundles/generate/
    Generate a bundle using AI

    Body:
    {
        "topic": "Full Stack Web Developer",
        "course_titles": ["React & TypeScript", "Node.js API Development", "SQL Fundamentals"]  // optional
    }
    """
    permission_classes = [IsAdminUser]

    def post(self, request):
        topic = request.data.get("topic")
        course_titles = request.data.get("course_titles")

        if not topic:
            return Response(
                {"error": "Topic is required"},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            bundle = create_bundle_from_topic(topic, course_titles)
            if bundle:
                return Response({
                    "success": True,
                    "message": f"Bundle created: {bundle.title}",
                    "bundle": CourseBundleSerializer(bundle, context={'request': request}).data
                }, status=status.HTTP_201_CREATED)
            else:
                return Response({
                    "success": False,
                    "error": "Failed to generate bundle - check server logs"
                }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        except Exception as e:
            return Response({
                "success": False,
                "error": str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
