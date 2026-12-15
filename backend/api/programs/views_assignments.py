"""P19-A7-T1..T3: assignments, submissions and the grader queue.

Answer order on every route: 401 anonymous, 403 no role on the cohort, then 404 while
PROGRAMS_ASSIGNMENTS_ENABLED is off (so only staff, instructors and members ever see the 404).

Staff API: /programs/admin/cohorts/<id>/assignments/..., .../grading-queue/, .../submissions/<id>/...
(is_staff writes assignments; instructors and assistants of the cohort grade).
Learner API: /programs/<slug>/cohorts/<id>/assignments/...  A learner sees only their own
submissions, and a grade only after staff released it.
"""
import logging
from decimal import Decimal, InvalidOperation

from django.db import IntegrityError, transaction
from django.http import FileResponse, Http404
from django.utils import timezone
from rest_framework import serializers, status as http
from rest_framework.exceptions import PermissionDenied
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from api.core.audit import record

from . import assessment
from . import assignments as logic
from . import flags
from .flags import assignments_enabled
from .materials import is_learner_member
from .models import Cohort, Grade, ProgramEnrollment, Rubric, Submission
from .models_assignment import SUBMISSION_TYPES, Assignment
from .sessions import safe_http_url, validate_http_url
from .views_sessions import CohortSessionBase

logger = logging.getLogger(__name__)


def _bad(code, detail="", status=http.HTTP_400_BAD_REQUEST):
    return Response({"code": code, "detail": detail or code}, status=status)


def _coded(code, status, text=None, **extra):
    """Error with EN and AR text, same shape as the other programs errors (code, detail, detail_en, detail_ar)."""
    en, ar = assessment.MESSAGES[text or code]
    return Response({"code": code, "detail": en, "detail_en": en, "detail_ar": ar, **extra}, status=status)


def _lang_ar(request):
    return (request.query_params.get("lang") or request.headers.get("Accept-Language", "")).lower().startswith("ar")


# ---------------------------------------------------------------- staff

class AssignmentSerializer(serializers.ModelSerializer):
    rubric = serializers.JSONField(required=False, write_only=True)

    class Meta:
        model = Assignment
        fields = [
            "id", "session", "title_en", "title_ar", "instructions_en", "instructions_ar", "submission_types",
            "visibility", "release_at", "due_at", "late_policy", "late_penalty_percent", "max_attempts",
            "max_points", "cohort", "program", "created_at", "updated_at", "rubric", "kind", "pass_percent",
        ]
        read_only_fields = ["id", "cohort", "program", "created_at", "updated_at"]
        extra_kwargs = {
            "max_points": {"max_value": 1000},
            "late_penalty_percent": {"max_value": 100},
            "pass_percent": {"max_value": 100},
            "max_attempts": {"min_value": 1, "max_value": 10},
        }

    def validate(self, attrs):
        cohort = self.context["cohort"]
        probe = Assignment(program=cohort.program, cohort=cohort)
        for name in ("session", "visibility", "release_at", "late_policy", "late_penalty_percent",
                     "max_attempts", "submission_types", "pass_percent"):
            default = getattr(self.instance, name) if self.instance else getattr(probe, name)
            setattr(probe, name, attrs.get(name, default))
        if probe.session_id and (probe.session.cohort_id != cohort.pk):
            raise serializers.ValidationError({"session": "The session belongs to another cohort."})
        from django.core.exceptions import ValidationError as DjangoValidationError

        try:
            probe.clean()
        except DjangoValidationError as exc:
            raise serializers.ValidationError(exc.message_dict if hasattr(exc, "error_dict") else exc.messages)
        if "rubric" in attrs and logic.validate_criteria(attrs["rubric"]):
            raise serializers.ValidationError({"rubric": "Invalid rubric."})
        return attrs


def assignment_data(a):
    data = AssignmentSerializer(a, context={"cohort": a.cohort}).data
    rubric = getattr(a, "rubric", None)
    data["rubric"] = rubric.criteria if rubric else None
    return data


class AssignmentsBase(CohortSessionBase):
    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        if not assignments_enabled():
            raise Http404


class AssignmentListCreateView(AssignmentsBase):
    staff_only = ("post",)

    def get(self, request, cohort_id):
        rows = Assignment.objects.filter(cohort=self.cohort).select_related("rubric").order_by("due_at", "id")[:500]
        return Response({"results": [assignment_data(a) for a in rows]})

    def post(self, request, cohort_id):
        ser = AssignmentSerializer(data=request.data, context={"cohort": self.cohort})
        ser.is_valid(raise_exception=True)
        rubric = ser.validated_data.pop("rubric", None)
        with transaction.atomic():
            a = ser.save(cohort=self.cohort, program=self.cohort.program)
            if rubric is not None:
                Rubric.objects.create(assignment=a, criteria=rubric)
            record(request.user, "create", "Assignment", object_id=a.pk, object_repr=str(a),
                   changes={"cohort": self.cohort.pk, "visibility": a.visibility}, request=request)
        a = Assignment.objects.select_related("rubric").get(pk=a.pk)
        return Response(assignment_data(a), status=http.HTTP_201_CREATED)


class AssignmentDetailView(AssignmentsBase):
    staff_only = ("patch",)

    def _row(self, pk):
        try:
            return Assignment.objects.select_related("rubric").get(pk=pk, cohort=self.cohort)
        except Assignment.DoesNotExist:
            raise Http404

    def get(self, request, cohort_id, pk):
        return Response(assignment_data(self._row(pk)))

    def patch(self, request, cohort_id, pk):
        a = self._row(pk)
        ser = AssignmentSerializer(a, data=request.data, partial=True, context={"cohort": self.cohort})
        ser.is_valid(raise_exception=True)
        rubric = ser.validated_data.pop("rubric", None)
        with transaction.atomic():
            a = ser.save()
            if rubric is not None:
                if Grade.objects.filter(submission__assignment=a).exists():
                    return _bad("rubric_locked", "Grades exist. The rubric cannot change.", http.HTTP_409_CONFLICT)
                Rubric.objects.update_or_create(assignment=a, defaults={"criteria": rubric})
            record(request.user, "update", "Assignment", object_id=a.pk, object_repr=str(a),
                   changes={k: ("changed" if k != "visibility" else ser.validated_data[k]) for k in ser.validated_data},
                   request=request)
        return Response(assignment_data(Assignment.objects.select_related("rubric").get(pk=a.pk)))


def staff_submission(s, grade=None):
    g = grade if grade is not None else getattr(s, "grade", None)
    return {
        "id": s.pk, "assignment": s.assignment_id, "user": s.user_id, "user_email": s.user.email,
        "attempt": s.attempt, "text": s.text, "link_url": safe_http_url(s.link_url),
        "has_file": bool(s.file), "original_name": s.original_name, "file_size": s.file_size,
        "is_late": s.is_late, "submitted_at": s.submitted_at,
        "claimed_by": s.claimed_by_id, "claimed_at": s.claimed_at, "ai_use_declaration": s.ai_use_declaration,
        "grade": None if g is None else {
            "points": g.points, "final_points": g.final_points, "rubric_scores": g.rubric_scores,
            "feedback": g.feedback, "status": g.status, "released_at": g.released_at,
        },
    }


class GradingQueueView(AssignmentsBase):
    """GET the cohort's queue: latest attempt per learner, not released, oldest first."""

    def get(self, request, cohort_id):
        aid = request.query_params.get("assignment")
        if aid is not None and not aid.isdigit():
            return _bad("invalid_assignment")
        rows = logic.queue_for_cohort(self.cohort, int(aid) if aid else None).select_related("grade")[:200]
        return Response({"results": [staff_submission(s) for s in rows]})


class SubmissionBase(AssignmentsBase):
    def sub(self, pk, lock=False):
        qs = Submission.objects.filter(pk=pk, assignment__cohort=self.cohort).select_related(
            "assignment", "user", "claimed_by")
        if lock:
            qs = qs.select_for_update(of=("self",))
        try:
            return qs.get()
        except Submission.DoesNotExist:
            raise Http404


class SubmissionClaimView(SubmissionBase):
    """POST claim. The same grader claiming again succeeds. Another grader gets 409 until the claim ages out."""

    def post(self, request, cohort_id, pk):
        self.sub(pk)
        if not logic.claim(pk, self.cohort, request.user):
            return _bad("claimed_or_released", "Held by another grader, or already released.", http.HTTP_409_CONFLICT)
        return Response(staff_submission(self.sub(pk)))


class SubmissionGradeView(SubmissionBase):
    """POST a grade (draft). release=true releases it to the learner. Only the claim holder grades."""

    def post(self, request, cohort_id, pk):
        data = request.data if hasattr(request.data, "get") else {}
        with transaction.atomic():
            s = self.sub(pk, lock=True)
            a = s.assignment
            newest = Submission.objects.filter(assignment=a, user=s.user).order_by("-attempt").values_list("pk", flat=True).first()
            if newest != s.pk:
                return _bad("superseded", "The learner submitted again.", http.HTTP_409_CONFLICT)
            existing = Grade.objects.filter(submission=s).first()
            if existing and existing.status == Grade.STATUS_RELEASED:
                return _bad("already_released", "", http.HTTP_409_CONFLICT)
            if not logic.claim(pk, self.cohort, request.user):
                return _bad("claimed_or_released", "Held by another grader.", http.HTTP_409_CONFLICT)
            rubric = getattr(a, "rubric", None)
            if rubric is not None:
                total, err = logic.score_from_rubric(rubric, data.get("rubric_scores"))
                if err:
                    return _bad(err)
                scores = {str(k): v for k, v in data["rubric_scores"].items()}
            else:
                try:
                    total = Decimal(str(data.get("points")))
                except (InvalidOperation, ValueError, TypeError):
                    return _bad("points_invalid")
                if not total.is_finite():
                    return _bad("points_invalid")
                scores = {}
            if total < 0 or total > a.max_points:
                return _bad("points_out_of_range")
            feedback = data.get("feedback", "")
            if not isinstance(feedback, str) or len(feedback) > 5000:
                return _bad("feedback_invalid")
            release = data.get("release") in (True, "true", "True", "1", 1)
            fields = dict(
                graded_by=request.user, points=total, final_points=logic.final_points(a, total, s.is_late),
                rubric_scores=scores, feedback=feedback,
            )
            if release:
                fields.update(status=Grade.STATUS_RELEASED, released_at=timezone.now(), released_by=request.user)
            g, _ = Grade.objects.update_or_create(submission=s, defaults=fields)
            record(request.user, "update", "Grade", object_id=g.pk, object_repr=str(g),
                   changes={"submission": s.pk, "status": g.status}, request=request)
            if release:
                assessment.after_grade_change(s)
        if release:
            try:
                with transaction.atomic():
                    assessment.queue_feedback_mail(g, request.user)
            except Exception:  # mail trouble never undoes a released grade
                logger.warning("feedback mail not stored (grade_id=%s)", g.pk, exc_info=False)
        s = self.sub(pk)
        return Response(staff_submission(s, g))


class SubmissionFileView(SubmissionBase):
    def get(self, request, cohort_id, pk):
        return file_response(self.sub(pk))


def file_response(s):
    if not s.file:
        raise Http404
    try:
        fh = s.file.open("rb")
    except (FileNotFoundError, OSError):
        raise Http404
    resp = FileResponse(fh, as_attachment=True, filename=s.original_name or "file", content_type=logic.download_type(s))
    resp["X-Content-Type-Options"] = "nosniff"
    resp["Cache-Control"] = "private, no-store"
    return resp


# ---------------------------------------------------------------- learner

class LearnerAssignmentBase(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [JSONParser, MultiPartParser, FormParser]

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        cohort = Cohort.objects.select_related("program").filter(
            pk=kwargs.get("cohort_id"), program__slug=kwargs.get("slug")).first()
        # A missing cohort answers like "not yours".
        allowed = cohort is not None and (request.user.is_staff or is_learner_member(request.user, cohort))
        if not allowed:
            raise PermissionDenied()
        if not assignments_enabled():
            raise Http404
        self.cohort = cohort

    def assignment(self, pk):
        try:
            a = Assignment.objects.select_related("rubric", "session").get(pk=pk, cohort=self.cohort)
        except Assignment.DoesNotExist:
            raise Http404
        if not a.is_released():
            raise Http404
        return a


def learner_grade(g):
    if g is None or g.status != Grade.STATUS_RELEASED:
        return None
    out = {"points": g.points, "final_points": g.final_points, "rubric_scores": g.rubric_scores,
           "feedback": g.feedback, "released_at": g.released_at}
    if flags.disputes_enabled():
        out["dispute_window_ends_at"] = assessment.dispute_window_end(g)
    return out


def learner_submission(s):
    g = getattr(s, "grade", None)
    return {"id": s.pk, "attempt": s.attempt, "text": s.text, "link_url": safe_http_url(s.link_url),
            "has_file": bool(s.file), "original_name": s.original_name, "is_late": s.is_late,
            "submitted_at": s.submitted_at, "grade": learner_grade(g)}


def learner_assignment(a, ar, mine=None):
    rubric = getattr(a, "rubric", None)
    out = {
        "id": a.pk,
        "title": a.title_ar if ar and a.title_ar else a.title_en,
        "instructions": a.instructions_ar if ar and a.instructions_ar else a.instructions_en,
        "submission_types": a.submission_types, "due_at": a.due_at, "late_policy": a.late_policy,
        "late_penalty_percent": a.late_penalty_percent, "max_attempts": a.max_attempts, "max_points": a.max_points,
        "kind": a.kind, "rubric": rubric.criteria if rubric else None,
    }
    if mine is not None:
        out["submissions"] = [learner_submission(s) for s in mine]
    return out


class LearnerAssignmentListView(LearnerAssignmentBase):
    def get(self, request, slug, cohort_id):
        ar = _lang_ar(request)
        rows = [a for a in Assignment.objects.filter(cohort=self.cohort).select_related("rubric", "session")
                .order_by("due_at", "id")[:200] if a.is_released()]
        return Response({"results": [learner_assignment(a, ar) for a in rows]})


class LearnerAssignmentDetailView(LearnerAssignmentBase):
    def get(self, request, slug, cohort_id, pk):
        a = self.assignment(pk)
        mine = Submission.objects.filter(assignment=a, user=request.user).select_related("grade").order_by("attempt")
        return Response(learner_assignment(a, _lang_ar(request), mine))


class LearnerSubmitView(LearnerAssignmentBase):
    def post(self, request, slug, cohort_id, pk):
        a = self.assignment(pk)
        # Only a learner with an active enrolment in this very cohort submits (not staff, not dropped or completed).
        if not ProgramEnrollment.objects.filter(
            user=request.user, cohort=self.cohort, status=ProgramEnrollment.STATUS_ACTIVE
        ).exists():
            raise PermissionDenied()
        if self.cohort.status in (Cohort.STATUS_DRAFT, Cohort.STATUS_ARCHIVED):
            return _bad("cohort_closed", "", http.HTTP_409_CONFLICT)
        # P19-A7-T5: the gate reads database state only, never a request value.
        open_, reason = assessment.gate_open(request.user, a)
        if not open_:
            return _coded("assessment_locked", http.HTTP_403_FORBIDDEN, text=reason, reason=reason)
        data = request.data
        declaration = data.get("ai_use_declaration") or ""
        if not isinstance(declaration, str) or len(declaration.strip()) > 300:
            return _bad("invalid_input")
        text = data.get("text") or ""
        link = data.get("link_url") or ""
        upload = request.FILES.get("file")
        if not isinstance(text, str) or not isinstance(link, str):
            return _bad("invalid_input")
        text, link = text.strip(), link.strip()
        given = [k for k, v in (("text", text), ("link", link), ("file", upload)) if v]
        if not given:
            return _bad("empty_submission")
        if any(k not in a.submission_types for k in given):
            return _bad("type_not_allowed")
        if len(text) > logic.MAX_TEXT:
            return _bad("text_too_long")
        if link:
            from django.core.exceptions import ValidationError

            try:
                validate_http_url(link)
            except ValidationError:
                return _bad("link_invalid")
            if len(link) > 500:
                return _bad("link_invalid")
        if upload:
            try:
                logic.check_upload(upload)
            except logic.UploadError as exc:
                return _bad(exc.code, status=http.HTTP_413_REQUEST_ENTITY_TOO_LARGE if exc.code == "file_too_large" else http.HTTP_400_BAD_REQUEST)
        try:
            with transaction.atomic():
                # Lock the assignment row so two quick posts cannot both take the last attempt.
                locked = Assignment.objects.select_for_update().get(pk=a.pk)
                now = timezone.now()
                late = locked.is_late(now)
                if late and locked.late_policy == Assignment.LATE_REJECT:
                    return _bad("deadline_passed", "", http.HTTP_409_CONFLICT)
                used = Submission.objects.filter(assignment=locked, user=request.user).count()
                if used >= locked.max_attempts:
                    return _bad("max_attempts", "", http.HTTP_409_CONFLICT)
                s = Submission(assignment=locked, user=request.user, attempt=used + 1, text=text, link_url=link,
                               is_late=late, submitted_at=now, ai_use_declaration=declaration.strip())
                if upload:
                    s.original_name = logic.safe_name(upload.name)
                    s.file_size = upload.size
                    s.file.save(upload.name, upload, save=False)
                s.save()
                record(request.user, "create", "Submission", object_id=s.pk, object_repr=str(s),
                       changes={"assignment": locked.pk, "attempt": s.attempt, "late": late}, request=request)
        except IntegrityError:
            return _bad("max_attempts", "", http.HTTP_409_CONFLICT)
        return Response(learner_submission(s), status=http.HTTP_201_CREATED)


class LearnerSubmissionFileView(LearnerAssignmentBase):
    """A learner downloads only their own file. Anyone else's id answers 404."""

    def get(self, request, slug, cohort_id, pk, sid):
        a = self.assignment(pk)
        s = Submission.objects.filter(pk=sid, assignment=a, user=request.user).first()
        if s is None:
            raise Http404
        return file_response(s)
