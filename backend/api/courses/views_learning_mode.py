"""O19-3.2b follow-up: staff set a course's learning mode (browse or guided).

GET  /api/v1/admin/courses/<id>/learning-mode/  -> {"id", "slug", "learning_mode", "choices"}
PATCH the same URL with {"learning_mode": "browse" | "guided"}.

Read: staff (IsAdminUser). Write: a superuser, or staff with the Django model permission
courses.change_course, the same right the Django admin course form needs. The mode changes
which cards a learner can open, so plain staff may not change it. Every change writes an
AdminAuditLog row in the same transaction (fail closed). Any course status, drafts included.
"""

from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework.permissions import BasePermission, IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView

from api.core.audit import record

from .models import Course

CHOICES = [value for value, _label in Course._meta.get_field("learning_mode").choices]


def _body(course):
    return {"id": course.pk, "slug": course.slug, "learning_mode": course.learning_mode, "choices": CHOICES}


class CanChangeCourse(BasePermission):
    def has_permission(self, request, view):
        u = request.user
        return bool(u and u.is_authenticated and u.is_active and u.is_staff
                    and (u.is_superuser or u.has_perm("courses.change_course")))


class AdminCourseLearningModeView(APIView):
    def get_permissions(self):
        return [IsAdminUser()] if self.request.method == "GET" else [CanChangeCourse()]

    def get(self, request, pk):
        return Response(_body(get_object_or_404(Course, pk=pk)))

    def patch(self, request, pk):
        data = request.data if hasattr(request.data, "get") else {}
        mode = data.get("learning_mode")
        if mode not in CHOICES:
            get_object_or_404(Course, pk=pk)
            return Response({"error": f"learning_mode must be one of {CHOICES}", "code": "invalid_mode"}, status=400)
        with transaction.atomic():
            # Row lock: two changes at once record the right "from" value.
            course = get_object_or_404(Course.objects.select_for_update(), pk=pk)
            if mode != course.learning_mode:
                old = course.learning_mode
                course.learning_mode = mode
                course.save(update_fields=["learning_mode"])
                record(request.user, "update", "Course", object_id=course.pk, object_repr=course.title or "",
                       changes={"learning_mode": {"from": old, "to": mode}}, request=request)
        return Response(_body(course))


STATUSES = ("draft", "published")
LIST_LIMIT = 500


class AdminCourseListView(APIView):
    """GET /api/v1/admin/courses/?search=&status=  every course (drafts too), newest first, at most 500."""

    permission_classes = [IsAdminUser]

    def get(self, request):
        from django.db.models import Q

        qs = Course.objects.select_related("category").order_by("-created_at", "-id")
        status_q = request.query_params.get("status")
        if status_q:
            if status_q not in [v for v, _l in Course._meta.get_field("status").choices]:
                return Response({"error": "unknown status", "code": "invalid_status"}, status=400)
            qs = qs.filter(status=status_q)
        search = (request.query_params.get("search") or "").strip()[:100]
        if search:
            qs = qs.filter(Q(title__icontains=search) | Q(slug__icontains=search))
        total = qs.count()
        rows = [{
            "id": c.pk, "title": c.title, "slug": c.slug, "status": c.status,
            "is_published": c.status == "published", "difficulty": c.difficulty,
            "category": c.category.name if c.category_id else "", "total_cards": c.total_cards,
            "total_points": c.total_points, "created_at": c.created_at.isoformat(),
            "learning_mode": c.learning_mode,
        } for c in qs[:LIST_LIMIT]]
        return Response({"count": total, "limit": LIST_LIMIT, "results": rows})


class AdminCourseStatusView(APIView):
    """POST /api/v1/admin/courses/<id>/status/ {"status": "draft" | "published"}  (same write right as the mode)."""

    permission_classes = [CanChangeCourse]

    def post(self, request, pk):
        from django.utils import timezone

        data = request.data if hasattr(request.data, "get") else {}
        new = data.get("status")
        if new not in STATUSES:
            get_object_or_404(Course, pk=pk)
            return Response({"error": "status must be draft or published", "code": "invalid_status"}, status=400)
        with transaction.atomic():
            course = get_object_or_404(Course.objects.select_for_update(), pk=pk)
            if course.status == "archived":
                # Archived courses are restored in the Django admin on purpose, not with one click here.
                return Response({"error": "archived course: restore it in the Django admin",
                                 "code": "archived"}, status=409)
            if new == "published" and course.status != "published":
                from services.quality_assurance_service import PublishBlocked, ensure_publishable
                try:
                    ensure_publishable(course)
                except PublishBlocked as blocked:
                    return Response({"error": "quality gate blocked publishing", "code": "quality_gate_blocked",
                                     "quality_gate": blocked.payload()}, status=400)
            if new != course.status:
                old = course.status
                course.status = new
                fields = ["status"]
                if new == "published" and course.published_at is None:
                    course.published_at = timezone.now()
                    fields.append("published_at")
                course.save(update_fields=fields)
                record(request.user, "update", "Course", object_id=course.pk, object_repr=course.title or "",
                       changes={"status": {"from": old, "to": new}}, request=request)
        return Response({"id": course.pk, "slug": course.slug, "status": course.status,
                         "is_published": course.status == "published"})
