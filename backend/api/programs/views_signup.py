"""P19-A4-T1/T5: cohort signup API (learner) and signup decisions (staff).

Answers 404 while PROGRAMS_COHORTS_ENABLED (and PROGRAMS_ENABLED) is off, after
the auth check, so anonymous callers still get 401. A learner only ever sees
their own signup. Staff decisions write an AdminAuditLog row in the same
transaction (fail closed). Payments are not touched.
"""
from django.db import transaction
from django.http import Http404
from django.shortcuts import get_object_or_404
from rest_framework import status as http
from rest_framework.permissions import IsAdminUser, IsAuthenticated
from rest_framework.response import Response
from rest_framework.settings import api_settings
from rest_framework.views import APIView

from api.core.audit import record
from api.core.throttles import ProgramEnrollThrottle

from . import signup
from .flags import cohorts_enabled, programs_enabled
from .models import Cohort, CohortSignup, Program

S = CohortSignup
MAX_LIST = 500


class CohortGatedView(APIView):
    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        if hasattr(self, request.method.lower()) and not (programs_enabled() and cohorts_enabled()):
            raise Http404


def _error(exc):
    return Response({"code": exc.code, "detail": exc.detail}, status=exc.http)


def _mine(s):
    body = {"cohort": s.cohort_id, "status": s.status, "signup_mode": s.cohort.signup_mode}
    if s.status == S.STATUS_WAITLISTED:
        body["waitlist_position"] = (
            S.objects.filter(cohort=s.cohort, status=S.STATUS_WAITLISTED, queued_at__lt=s.queued_at).count()
            + S.objects.filter(
                cohort=s.cohort, status=S.STATUS_WAITLISTED, queued_at=s.queued_at, id__lt=s.id
            ).count()
            + 1
        )
    if s.status == S.STATUS_PAYMENT_INTENT:
        body["payment_required"] = True
    return body


def _cohort_of(slug, cohort_id):
    program = get_object_or_404(Program, slug=slug, status=Program.STATUS_PUBLISHED)
    return get_object_or_404(Cohort, pk=cohort_id, program=program)


class CohortSignupView(CohortGatedView):
    """GET own signup | POST sign up | DELETE withdraw (a freed seat goes to the waitlist)."""

    permission_classes = [IsAuthenticated]
    throttle_classes = [*api_settings.DEFAULT_THROTTLE_CLASSES, ProgramEnrollThrottle]

    def get(self, request, slug, cohort_id):
        cohort = _cohort_of(slug, cohort_id)
        row = S.objects.filter(cohort=cohort, user=request.user).select_related("cohort").first()
        if row is None:
            return Response({"cohort": cohort.pk, "status": None, "signup_mode": cohort.signup_mode})
        return Response(_mine(row))

    def post(self, request, slug, cohort_id):
        cohort = _cohort_of(slug, cohort_id)
        confirm = request.data.get("confirm_18") if isinstance(request.data, dict) else None
        try:
            row = signup.request_signup(request.user, cohort.pk, confirm)
        except signup.SignupError as exc:
            return _error(exc)
        signup.refresh(row)
        row = S.objects.select_related("cohort").get(pk=row.pk)
        code = http.HTTP_201_CREATED if row.status == S.STATUS_ENROLLED else http.HTTP_202_ACCEPTED
        return Response(_mine(row), status=code)

    def delete(self, request, slug, cohort_id):
        cohort = _cohort_of(slug, cohort_id)
        try:
            row = signup.withdraw(request.user, cohort.pk)
        except signup.SignupError as exc:
            return _error(exc)
        return Response(_mine(S.objects.select_related("cohort").get(pk=row.pk)))


class StaffView(CohortGatedView):
    permission_classes = [IsAdminUser]


def _staff_row(s):
    return {
        "id": s.pk, "user_id": s.user_id, "email": s.user.email, "status": s.status,
        "queued_at": s.queued_at.isoformat(), "decided_by": s.decided_by_id,
        "decided_at": s.decided_at.isoformat() if s.decided_at else None,
    }


class AdminCohortSignupsView(StaffView):
    """GET /programs/admin/cohorts/<id>/signups/?status=pending"""

    def get(self, request, cohort_id):
        cohort = get_object_or_404(Cohort, pk=cohort_id)
        qs = cohort.signups.select_related("user")
        wanted = request.query_params.get("status")
        if wanted:
            qs = qs.filter(status=wanted)
        rows = [_staff_row(s) for s in qs[:MAX_LIST]]
        return Response({"count": len(rows), "results": rows})


class AdminSignupDecisionView(StaffView):
    """POST /programs/admin/signups/<id>/approve/ or /reject/ (no self-approval)."""

    approve = True

    def post(self, request, pk):
        try:
            with transaction.atomic():
                row, previous = signup.decide(pk, request.user, self.approve)
                record(
                    request.user, "approve" if self.approve else "reject", "CohortSignup",
                    object_id=row.pk, object_repr=f"cohort {row.cohort_id} user {row.user_id}",
                    changes={"from": previous, "to": row.status, "cohort": row.cohort_id, "user": row.user_id},
                    request=request,
                )
        except signup.SignupError as exc:
            return _error(exc)
        signup.refresh(row)
        row = S.objects.select_related("user").get(pk=row.pk)
        return Response(_staff_row(row))


class AdminSignupApproveView(AdminSignupDecisionView):
    approve = True


class AdminSignupRejectView(AdminSignupDecisionView):
    approve = False


class AdminCohortPromoteView(StaffView):
    """POST /programs/admin/cohorts/<id>/promote/: fill free seats from the waitlist (after a capacity change)."""

    def post(self, request, cohort_id):
        get_object_or_404(Cohort, pk=cohort_id)
        with transaction.atomic():
            cohort = signup.lock_cohort(cohort_id)
            moved = signup.promote_waitlist(cohort)
            record(
                request.user, "promote_waitlist", "Cohort", object_id=cohort.pk, object_repr=cohort.name,
                changes={"promoted": [m.user_id for m in moved]}, request=request,
            )
        for m in moved:
            signup.refresh(m)
        return Response({"promoted": len(moved)})
