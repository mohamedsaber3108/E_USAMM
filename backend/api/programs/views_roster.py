"""P19-A4 staff roster API, under /api/v1/programs/admin/cohorts/<id>/.

roster/                         GET   members; ?status=active|completed|dropped, ?role=learner|instructor|assistant
roster/import/                  POST  save a file or pasted text as an import batch for this cohort
                                      (then commit and undo through /api/v1/admin/import/batches/<id>/, action "enrol")
roster/<user_id>/               DELETE remove one member (learner: enrolment kept as dropped)
roster/<user_id>/move/          POST  {"to_cohort": id} move one learner to another cohort of the program

Order of answers: anonymous 401, non-staff 403, staff with PROGRAMS_COHORTS_ENABLED off 404.
Every change writes one audit row in the same transaction.
"""
from django.http import Http404
from rest_framework import status as http
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView

from api.people import service as people_service
from api.people.views import batch_data, enabled as people_import_enabled, read_input
from services import people_import

from . import roster
from .flags import cohorts_enabled
from .models import Cohort, CohortMember, ProgramEnrollment

PAGE = 200
ROLES = {c[0] for c in CohortMember.ROLE_CHOICES}
STATUSES = {c[0] for c in ProgramEnrollment.STATUS_CHOICES}


class CohortStaffView(APIView):
    permission_classes = [IsAdminUser]

    def check_permissions(self, request):
        super().check_permissions(request)
        if not cohorts_enabled():
            raise Http404

    def handle_exception(self, exc):
        if isinstance(exc, roster.RosterRefused):
            return Response({"code": exc.code, "detail": exc.detail}, status=exc.status)
        return super().handle_exception(exc)


def _cohort(pk):
    cohort = Cohort.objects.filter(pk=pk).first()
    if cohort is None:
        raise Http404
    return cohort


def _int(value):
    if isinstance(value, bool) or not isinstance(value, int):
        raise roster.RosterRefused("invalid_field", "to_cohort")
    return value


class CohortRosterView(CohortStaffView):
    def get(self, request, pk):
        cohort = _cohort(pk)
        status, role = request.query_params.get("status") or None, request.query_params.get("role") or None
        if (status and status not in STATUSES) or (role and role not in ROLES):
            return Response({"code": "invalid_filter"}, status=http.HTTP_400_BAD_REQUEST)
        try:
            offset = max(int(request.query_params.get("offset", 0)), 0)
        except ValueError:
            offset = 0
        rows = roster.roster_rows(cohort, status=status, role=role)
        return Response({
            "cohort_id": cohort.pk, "count": len(rows), "capacity": cohort.capacity,
            "seats_taken": roster.seats_taken(cohort), "results": rows[offset:offset + PAGE],
        })


class CohortRosterImportView(CohortStaffView):
    parser_classes = [JSONParser, MultiPartParser, FormParser]

    def check_permissions(self, request):
        super().check_permissions(request)
        if not people_import_enabled():
            raise Http404

    def post(self, request, pk):
        cohort = _cohort(pk)
        try:
            kind, data, sheet = read_input(request)
            batch, meta = people_service.create_batch(
                request.user, kind=kind, data=data, sheet=sheet,
                adapter=roster.ADAPTER_NAME, target={"cohort_id": cohort.pk},
            )
        except people_import.ImportError_ as exc:
            return Response({"detail": str(exc)}, status=http.HTTP_400_BAD_REQUEST)
        out = batch_data(batch, rows=True)
        out["meta"] = meta
        out["preview"] = roster.get_adapter_preview(batch)
        return Response(out, status=http.HTTP_201_CREATED)


class CohortRosterMemberView(CohortStaffView):
    def delete(self, request, pk, user_id):
        role = request.query_params.get("role") or CohortMember.ROLE_LEARNER
        if role not in ROLES:
            return Response({"code": "invalid_filter"}, status=http.HTTP_400_BAD_REQUEST)
        roster.remove_member(request.user, pk, user_id, role=role, request=request)
        return Response(status=http.HTTP_204_NO_CONTENT)


class CohortRosterMoveView(CohortStaffView):
    def post(self, request, pk, user_id):
        body = request.data if isinstance(request.data, dict) else {}
        roster.move_member(request.user, pk, user_id, _int(body.get("to_cohort")), request=request)
        return Response({"moved": True, "to_cohort": body["to_cohort"]})
