"""P08-S2 admin insights (read only).

- GET /api/v1/admin/ai-control/search-queries/?days=30&limit=50  (T11) top search texts, counts only
- GET /api/v1/admin/ai-control/course-health/  (T13) newest health report, courses with issues
Permission: ai_control.view_usage, same as the other AI Control reads.
"""
from rest_framework.response import Response
from rest_framework.views import APIView

from api.core.permission_classes import HasPermission

from . import course_health, search_log


def _int(value, default, low, high):
    try:
        return min(max(int(value), low), high)
    except (TypeError, ValueError):
        return default


class _ReadBase(APIView):
    def get_permissions(self):
        return [HasPermission.for_code("ai_control.view_usage")()]


class CourseHealthView(_ReadBase):
    """GET /api/v1/admin/ai-control/course-health/ (T13): newest report, courses with issues only."""

    def get(self, request):
        return Response({"enabled": course_health.enabled(), "results": course_health.latest()})


class SearchQueriesView(_ReadBase):
    def get(self, request):
        days = _int(request.query_params.get("days"), 30, 1, 90)
        limit = _int(request.query_params.get("limit"), 50, 1, 200)
        return Response({
            "enabled": search_log.enabled(),
            "days": days,
            "results": search_log.top(days, limit),
        })
