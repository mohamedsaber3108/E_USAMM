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
