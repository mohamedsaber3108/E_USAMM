"""P19-A8: cohort session API (staff), QR check-in and survey (learners).

Everything answers 404 while PROGRAMS_COHORTS_ENABLED is off, but only after
the permission check: anonymous gets 401, a user with no role on the cohort
gets 403, and only staff or the cohort's instructors see the 404.

Staff (is_staff) manage sessions. Instructors and assistants of the cohort can
also run the session: checklist, QR code, attendance. Learners reach only the
check-in and survey routes, and only for a cohort they are enrolled in.
"""
from datetime import timedelta

from django.db import IntegrityError, transaction
from django.db.models import Avg, Count
from django.http import Http404
from django.utils import timezone
from rest_framework import serializers, status as http
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.settings import api_settings
from rest_framework.views import APIView

from api.core.audit import record

from . import checkin
from .cohort_scope import STAFF_ROLES
from .flags import cohorts_enabled
from .models import (
    Cohort,
    CohortMember,
    ProgramEnrollment,
    ProgramSession,
    SessionAttendance,
    SessionChecklistItem,
    SessionSurvey,
)
from .throttles import CheckinThrottle

EARLY = timedelta(minutes=15)  # check-in opens this long before the start
LATE = timedelta(minutes=30)  # and stays open this long after the end


def _bad(code, detail="", status=http.HTTP_400_BAD_REQUEST):
    return Response({"code": code, "detail": detail}, status=status)


class SessionSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProgramSession
        fields = [
            "id", "order", "title_en", "title_ar", "description_en", "description_ar", "starts_at",
            "duration_minutes", "mode", "location", "join_url", "recording_url", "prework_links",
            "materials", "is_published", "is_cancelled", "cohort", "program", "created_at", "updated_at",
        ]
        read_only_fields = ["id", "cohort", "program", "created_at", "updated_at"]
        extra_kwargs = {"duration_minutes": {"min_value": 1, "max_value": 1440}}

    def validate_order(self, value):
        if value > 100_000:
            raise serializers.ValidationError("Too large.")
        return value


def _is_staff_role(user, cohort):
    return bool(
        cohort is not None
        and CohortMember.objects.filter(cohort=cohort, user=user, role__in=STAFF_ROLES).exists()
    )


class CohortSessionBase(APIView):
    """Resolves the cohort from the URL and applies the permission order described above."""

    permission_classes = [IsAuthenticated]
    # HTTP methods only is_staff may use (the rest also open to the cohort's instructors).
    staff_only = ()

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        user = request.user
        cohort = Cohort.objects.filter(pk=kwargs.get("cohort_id")).first()
        method = request.method.lower()
        allowed = user.is_staff or (method not in self.staff_only and _is_staff_role(user, cohort))
        if not allowed:
            raise PermissionDenied()
        if cohort is None or not cohorts_enabled():
            raise Http404
        self.cohort = cohort

    def session(self, pk, lock=False):
        qs = ProgramSession.objects.filter(cohort=self.cohort)
        if lock:
            qs = qs.select_for_update()
        try:
            return qs.get(pk=pk)
        except ProgramSession.DoesNotExist:
            raise Http404


class SessionListCreateView(CohortSessionBase):
    """GET /programs/admin/cohorts/<cohort_id>/sessions/  |  POST creates a session in this cohort."""

    staff_only = ("post",)

    def get(self, request, cohort_id):
        rows = ProgramSession.objects.filter(cohort=self.cohort).order_by("order", "id")[:500]
        return Response({"results": SessionSerializer(rows, many=True).data})

    def post(self, request, cohort_id):
        ser = SessionSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        try:
            with transaction.atomic():
                s = ser.save(cohort=self.cohort, program=self.cohort.program)
                record(request.user, "create", "ProgramSession", object_id=s.pk, object_repr=str(s),
                       changes={"cohort": self.cohort.pk, "order": s.order, "is_published": s.is_published},
                       request=request)
        except IntegrityError:
            return _bad("order_taken", "Another session in this cohort has this order.", http.HTTP_409_CONFLICT)
        return Response(SessionSerializer(s).data, status=http.HTTP_201_CREATED)


class SessionDetailView(CohortSessionBase):
    """GET one | PATCH edit | DELETE (only while nobody has attendance or a survey)."""

    staff_only = ("patch", "delete")

    def get(self, request, cohort_id, pk):
        return Response(SessionSerializer(self.session(pk)).data)

    def patch(self, request, cohort_id, pk):
        s = self.session(pk)
        ser = SessionSerializer(s, data=request.data, partial=True)
        ser.is_valid(raise_exception=True)
        try:
            with transaction.atomic():
                s = ser.save()
                record(request.user, "update", "ProgramSession", object_id=s.pk, object_repr=str(s),
                       changes={k: ("changed" if k not in ("is_published", "order", "mode") else ser.validated_data[k])
                                for k in ser.validated_data}, request=request)
        except IntegrityError:
            return _bad("order_taken", "Another session in this cohort has this order.", http.HTTP_409_CONFLICT)
        return Response(SessionSerializer(s).data)

    def delete(self, request, cohort_id, pk):
        with transaction.atomic():
            s = self.session(pk, lock=True)
            if s.attendance.exists() or s.surveys.exists():
                return _bad("has_records", "This session has attendance or survey records.", http.HTTP_409_CONFLICT)
            record(request.user, "delete", "ProgramSession", object_id=s.pk, object_repr=str(s),
                   changes={"cohort": self.cohort.pk}, request=request)
            s.delete()
        return Response(status=http.HTTP_204_NO_CONTENT)


def _checklist(session):
    done = {c.key: c for c in session.checklist.all()}
    return [
        {
            "key": key,
            "done": bool(key in done and done[key].done),
            "done_at": done[key].done_at if key in done else None,
        }
        for key in SessionChecklistItem.KEYS
    ]


class SessionChecklistView(CohortSessionBase):
    """GET the three before-session checks | PATCH {"kit_reviewed": true, ...}."""

    def get(self, request, cohort_id, pk):
        return Response({"results": _checklist(self.session(pk))})

    def patch(self, request, cohort_id, pk):
        data = request.data
        if not isinstance(data, dict) or not data:
            return _bad("invalid_body")
        for key, value in data.items():
            if key not in SessionChecklistItem.KEYS or not isinstance(value, bool):
                return _bad("invalid_field", str(key)[:40])
        with transaction.atomic():
            s = self.session(pk, lock=True)
            for key, value in data.items():
                SessionChecklistItem.objects.update_or_create(
                    session=s, key=key,
                    defaults={"done": value, "done_by": request.user if value else None,
                              "done_at": timezone.now() if value else None},
                )
            record(request.user, "update", "ProgramSession", object_id=s.pk, object_repr=str(s),
                   changes={"checklist": dict(data)}, request=request)
        return Response({"results": _checklist(self.session(pk))})


class SessionQRView(CohortSessionBase):
    """GET the current check-in token to draw as a QR code. The page re-fetches before it runs out."""

    def get(self, request, cohort_id, pk):
        s = self.session(pk)
        resp = Response({
            "session_id": s.pk,
            "token": checkin.make_token(s.pk),
            "rotates_in": checkin.seconds_left(),
            "step_seconds": checkin.STEP,
        })
        resp["Cache-Control"] = "no-store"
        return resp


def _learner_ids(cohort):
    return ProgramEnrollment.objects.filter(cohort=cohort).exclude(
        status=ProgramEnrollment.STATUS_DROPPED
    ).values_list("user_id", flat=True)


class SessionAttendanceView(CohortSessionBase):
    """GET the roll | POST {"user": id, "status": "present|absent|excused"} marks one learner."""

    def get(self, request, cohort_id, pk):
        s = self.session(pk)
        marks = {a.user_id: a for a in s.attendance.select_related("user")}
        learners = ProgramEnrollment.objects.filter(cohort=self.cohort).exclude(
            status=ProgramEnrollment.STATUS_DROPPED).select_related("user")
        rows = []
        for e in learners:
            a = marks.get(e.user_id)
            rows.append({
                "user": e.user_id, "email": e.user.email,
                "status": a.status if a else None, "method": a.method if a else None,
                "checked_in_at": a.checked_in_at if a else None,
            })
        present = sum(1 for r in rows if r["status"] == SessionAttendance.STATUS_PRESENT)
        return Response({"count": len(rows), "present": present, "results": rows})

    def post(self, request, cohort_id, pk):
        data = request.data
        user_id = data.get("user") if isinstance(data, dict) else None
        st = data.get("status") if isinstance(data, dict) else None
        valid = {c[0] for c in SessionAttendance.STATUS_CHOICES}
        if isinstance(user_id, bool) or not isinstance(user_id, int) or st not in valid:
            return _bad("invalid_field", "user and status")
        with transaction.atomic():
            s = self.session(pk, lock=True)
            if not _learner_ids(self.cohort).filter(user_id=user_id).exists():
                return _bad("not_a_member", "", http.HTTP_404_NOT_FOUND)
            a, _ = SessionAttendance.objects.update_or_create(
                session=s, user_id=user_id,
                defaults={"status": st, "method": SessionAttendance.METHOD_MANUAL, "marked_by": request.user},
            )
            record(request.user, "update", "SessionAttendance", object_id=a.pk, object_repr=str(s),
                   changes={"user": user_id, "status": st}, request=request)
        return Response({"user": user_id, "status": a.status, "method": a.method})


class SessionSurveyResultsView(CohortSessionBase):
    """Averages and comments, without names."""

    def get(self, request, cohort_id, pk):
        s = self.session(pk)
        agg = s.surveys.aggregate(n=Count("id"), q1=Avg("q1"), q2=Avg("q2"), q3=Avg("q3"))
        comments = [c for c in s.surveys.exclude(comment="").values_list("comment", flat=True)]
        return Response({
            "count": agg["n"],
            "averages": {k: (round(agg[k], 2) if agg[k] is not None else None) for k in ("q1", "q2", "q3")},
            "comments": comments,
        })


# ---- learner side ---------------------------------------------------------------

class LearnerSessionBase(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [*api_settings.DEFAULT_THROTTLE_CLASSES, CheckinThrottle]

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        if not cohorts_enabled():
            raise Http404

    def member_session(self, request, pk):
        """The published cohort session, only for a learner with a live enrolment in that cohort."""
        s = ProgramSession.objects.filter(pk=pk, cohort__isnull=False, is_published=True).first()
        if s is None or not ProgramEnrollment.objects.filter(
            user=request.user, program_id=s.program_id, cohort_id=s.cohort_id
        ).exclude(status=ProgramEnrollment.STATUS_DROPPED).exists():
            # Same answer for "no such session" and "not yours", so ids reveal nothing.
            raise Http404
        return s


class SessionCheckinView(LearnerSessionBase):
    """POST {"token": "..."}: marks the learner present when the token is fresh."""

    def post(self, request, pk):
        s = self.member_session(request, pk)
        token = request.data.get("token") if isinstance(request.data, dict) else None
        if not checkin.check_token(s.pk, token):
            return _bad("invalid_token", "This code has expired. Scan the new one.")
        if s.starts_at:
            now = timezone.now()
            if not (s.starts_at - EARLY <= now <= s.starts_at + timedelta(minutes=s.duration_minutes) + LATE):
                return _bad("session_not_open", "Check-in is not open for this session.", http.HTTP_409_CONFLICT)
        try:
            with transaction.atomic():
                a, created = SessionAttendance.objects.get_or_create(
                    session=s, user=request.user, defaults={"status": SessionAttendance.STATUS_PRESENT}
                )
        except IntegrityError:
            a, created = SessionAttendance.objects.get(session=s, user=request.user), False
        if not created and a.status != SessionAttendance.STATUS_PRESENT:
            # Staff had marked absent or excused. A valid scan on the day corrects it.
            a.status, a.method, a.marked_by = SessionAttendance.STATUS_PRESENT, SessionAttendance.METHOD_QR, None
            a.save(update_fields=["status", "method", "marked_by"])
            created = True
        return Response({"status": a.status, "already_checked_in": not created},
                        status=http.HTTP_201_CREATED if created else http.HTTP_200_OK)


class SessionSurveyView(LearnerSessionBase):
    """POST {"q1": 1-5, "q2": 1-5, "q3": 1-5, "comment": ""}: one per learner, after check-in."""

    def post(self, request, pk):
        s = self.member_session(request, pk)
        data = request.data if isinstance(request.data, dict) else {}
        ratings = {}
        for k in ("q1", "q2", "q3"):
            v = data.get(k)
            if isinstance(v, bool) or not isinstance(v, int) or not 1 <= v <= 5:
                return _bad("invalid_field", k)
            ratings[k] = v
        comment = data.get("comment", "")
        if not isinstance(comment, str) or len(comment) > 1000:
            return _bad("invalid_field", "comment")
        if not SessionAttendance.objects.filter(
            session=s, user=request.user, status=SessionAttendance.STATUS_PRESENT
        ).exists():
            return _bad("not_attended", "Check in to the session first.", http.HTTP_403_FORBIDDEN)
        try:
            with transaction.atomic():
                SessionSurvey.objects.create(session=s, user=request.user, comment=comment.strip(), **ratings)
        except IntegrityError:
            return _bad("already_submitted", "", http.HTTP_409_CONFLICT)
        return Response({"ok": True}, status=http.HTTP_201_CREATED)
