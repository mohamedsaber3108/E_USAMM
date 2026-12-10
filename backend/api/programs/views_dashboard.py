"""P19-A6-T4: cohort dashboard, CSV export and the instructor's own cohort list.

Order of answers: anonymous 401, a user with no staff role on the cohort 403 (for the instructor
list: not staff and not an instructor or assistant anywhere), then 404 while
PROGRAMS_DASHBOARD_ENABLED (or the cohorts flag) is off. Instructors only ever see their cohorts.
"""
from django.http import Http404, HttpResponse
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from . import dashboard
from .cohort_scope import STAFF_ROLES
from .flags import dashboard_enabled
from .models import CohortMember
from .views_sessions import CohortSessionBase


class DashboardBase(CohortSessionBase):
    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)  # permission first, then the cohorts 404
        if not dashboard_enabled():
            raise Http404


class CohortDashboardView(DashboardBase):
    """GET /programs/admin/cohorts/<id>/dashboard/"""

    def get(self, request, cohort_id):
        return Response(dashboard.cohort_dashboard(self.cohort))


class CohortDashboardExportView(DashboardBase):
    """GET /programs/admin/cohorts/<id>/dashboard/export/ : CSV, one row per learner, user ids only."""

    def get(self, request, cohort_id):
        text, truncated = dashboard.export_csv(self.cohort)
        resp = HttpResponse(text, content_type="text/csv; charset=utf-8")
        if truncated:
            resp["X-Export-Truncated"] = "1"
        resp["Content-Disposition"] = f'attachment; filename="cohort-{self.cohort.pk}-dashboard.csv"'
        resp["Cache-Control"] = "no-store"
        return resp


class InstructorCohortsView(APIView):
    """GET /programs/admin/instructor/cohorts/ : the cohorts the caller teaches (all of them for staff)."""

    permission_classes = [IsAuthenticated]

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        user = request.user
        if not user.is_staff and not CohortMember.objects.filter(user=user, role__in=STAFF_ROLES).exists():
            from rest_framework.exceptions import PermissionDenied

            raise PermissionDenied()
        if not dashboard_enabled():
            raise Http404

    def get(self, request):
        rows = dashboard.instructor_cohorts(request.user)
        return Response({"count": len(rows), "results": rows})
