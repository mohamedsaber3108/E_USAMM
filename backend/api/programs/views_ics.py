"""P19-A5-T5: GET /programs/sessions/<id>/ics/ downloads the calendar file of a cohort session.

Order of answers: anonymous 401; a user who is not staff, not an instructor or assistant of
the cohort and not enrolled in it 403; flag off 404; no such session, an unpublished
session seen by a learner, or a session with no start time 404.
"""
from django.http import Http404, HttpResponse
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from .cohort_scope import STAFF_ROLES
from .flags import cohorts_enabled
from .ics import build_ics
from .models import CohortMember, ProgramEnrollment, ProgramSession


class SessionIcsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        s = ProgramSession.objects.filter(pk=pk, cohort__isnull=False).select_related("cohort").first()
        user = request.user
        staff = user.is_staff
        if s is not None and not staff:
            staff_role = CohortMember.objects.filter(cohort_id=s.cohort_id, user=user, role__in=STAFF_ROLES).exists()
            enrolled = ProgramEnrollment.objects.filter(
                user=user, cohort_id=s.cohort_id
            ).exclude(status=ProgramEnrollment.STATUS_DROPPED).exists()
            if not (staff_role or enrolled):
                raise PermissionDenied()
            staff = staff_role
        if not cohorts_enabled():
            raise Http404
        if s is None or s.starts_at is None or (not staff and not s.is_published):
            raise Http404
        lang = "ar" if (getattr(getattr(user, "profile", None), "language", "en") or "en").startswith("ar") else "en"
        resp = HttpResponse(build_ics(s, lang), content_type="text/calendar; charset=utf-8")
        resp["Content-Disposition"] = f'attachment; filename="session-{s.pk}.ics"'
        resp["Cache-Control"] = "no-store"
        return resp
