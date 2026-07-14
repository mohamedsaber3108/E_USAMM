"""
Translation Pipeline API Views.
"""

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAdminUser, IsAuthenticated
from rest_framework import status
from django.db import models

from api.courses.models import Course
from .models import TranslationJob
from .engine import translate_course_async, translate_course


class TranslationStatusView(APIView):
    """GET /api/v1/translation/status/ - Overview of translation coverage."""

    permission_classes = [IsAdminUser]

    def get(self, request):
        total = Course.objects.filter(status="published").count()
        translated = Course.objects.filter(status="published").exclude(title_ar="").exclude(description_ar="").count()
        pending_jobs = TranslationJob.objects.filter(status="pending").count()
        failed_jobs = TranslationJob.objects.filter(status="failed").count()

        return Response({
            "total_courses": total,
            "fully_translated": translated,
            "missing_translation": total - translated,
            "coverage_percentage": round((translated / total * 100) if total else 0, 1),
            "pending_jobs": pending_jobs,
            "failed_jobs": failed_jobs,
        })


class TranslateCourseView(APIView):
    """POST /api/v1/translation/course/<id>/ - Trigger translation for a course."""

    permission_classes = [IsAdminUser]

    def post(self, request, course_id):
        try:
            course = Course.objects.get(id=course_id)
        except Course.DoesNotExist:
            return Response({"error": "Course not found"}, status=status.HTTP_404_NOT_FOUND)

        async_mode = request.data.get("async", True)

        if async_mode:
            translate_course_async(course_id, triggered_by="manual")
            return Response({"status": "queued", "course": course.title})
        else:
            job = translate_course(course_id, triggered_by="manual")
            return Response({
                "status": job.status,
                "fields_translated": job.fields_translated,
                "error": job.error_message or None,
            })


class TranslateBulkView(APIView):
    """POST /api/v1/translation/bulk/ - Translate all courses missing Arabic content."""

    permission_classes = [IsAdminUser]

    def post(self, request):
        courses = Course.objects.filter(status="published").filter(
            models.Q(title_ar="") | models.Q(description_ar="")
        ).distinct()[:50]

        queued = 0
        for course in courses:
            translate_course_async(course.id, triggered_by="bulk")
            queued += 1

        return Response({"queued": queued})
