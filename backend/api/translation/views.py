"""
Translation Pipeline API Views.
"""

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAdminUser, IsAuthenticated
from rest_framework import viewsets, status, filters, serializers
from django_filters.rest_framework import DjangoFilterBackend
from api.core.permissions import IsInGroup
from django.db import models

from api.courses.models import Course
from .models import TranslationJob, TranslationGlossary
from .engine import translate_course_async, translate_course


class TranslationGlossarySerializer(serializers.ModelSerializer):
    domain_name = serializers.CharField(source="domain.name", read_only=True, default=None)

    class Meta:
        model = TranslationGlossary
        fields = [
            "id", "term_en", "term_ar", "context", "notes",
            "term_alternates_ar", "abbreviation_en", "abbreviation_ar",
            "definition", "domain", "domain_name", "authority_tier",
            "confidence", "version", "last_reviewed", "render_mode",
            "source_uri", "source_license",
        ]


class AdminTranslationGlossaryViewSet(viewsets.ModelViewSet):
    """Admin CRUD for translation glossary terms."""

    permission_classes = [IsInGroup('Content Manager')]
    serializer_class = TranslationGlossarySerializer
    filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    filterset_fields = ["domain", "authority_tier", "context"]
    search_fields = ["term_en", "term_ar"]

    def get_queryset(self):
        if getattr(self, 'swagger_fake_view', False):
            return TranslationGlossary.objects.none()
        return TranslationGlossary.objects.select_related('domain').order_by('term_en')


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
