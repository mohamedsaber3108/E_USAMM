"""P19-A7-T4..T7: AI grading suggestion, assessment gate, disputes, integrity flags.

Answer order on every route: 401 anonymous, 403 no role, then 404 while the feature flag is off.
Staff routes: /programs/admin/cohorts/<id>/... (cohort staff and instructors; is_staff for flag edits).
Learner routes: /programs/<slug>/cohorts/<id>/assignments/<pk>/... A learner never receives a
suggestion, an integrity flag or another learner's data.
"""
from decimal import Decimal, InvalidOperation

from django.db import IntegrityError, transaction
from django.http import Http404
from django.utils import timezone
from rest_framework import status as http
from rest_framework.response import Response

from api.core.audit import record

from . import assessment
from . import assignments as logic
from . import flags
from .models import Grade, ProgramEnrollment, Submission
from .models_assessment import GradeDispute, GradeSuggestion, IntegrityFlag
from .models_assignment import Assignment
from .views_assignments import AssignmentsBase, LearnerAssignmentBase, SubmissionBase, _bad, _coded

REASON_MAX = 2000
NOTE_MAX = 2000


_msg = _coded


class FlaggedStaff(SubmissionBase):
    flag = staticmethod(lambda: False)

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        if not self.flag():
            raise Http404


# ---------------------------------------------------------------- T4 AI suggestion

def suggestion_data(g):
    return {"id": g.pk, "submission": g.submission_id, "rubric_scores": g.rubric_scores, "feedback": g.feedback,
            "evidence": g.evidence, "created_at": g.created_at, "draft": True}


class AiSuggestionView(FlaggedStaff):
    flag = staticmethod(flags.ai_grading_enabled)

    def get(self, request, cohort_id, pk):
        s = self.sub(pk)
        g = GradeSuggestion.objects.filter(submission=s).first()
        return Response({"suggestion": suggestion_data(g) if g else None})

    def post(self, request, cohort_id, pk):
        s = self.sub(pk)
        if not getattr(s.assignment, "rubric", None):
            return _bad("rubric_required", "Add a rubric first.")
        if not s.text.strip():
            return _bad("no_text", "Only the text of a submission can be suggested on.")
        role = "staff" if request.user.is_staff else "instructor"
        try:
            g = assessment.suggest(s, request.user, role)
        except assessment.SuggestionError as exc:
            code = exc.code
            return _msg(code, {"ai_budget_reached": http.HTTP_429_TOO_MANY_REQUESTS,
                               "ai_invalid": http.HTTP_502_BAD_GATEWAY}.get(code, http.HTTP_503_SERVICE_UNAVAILABLE))
        return Response(suggestion_data(g), status=http.HTTP_201_CREATED)


# ---------------------------------------------------------------- T5 gate

class GateSummaryView(AssignmentsBase):
    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        if not flags.assessment_gate_enabled():
            raise Http404

    def get(self, request, cohort_id):
        return Response({"results": assessment.gate_summary(self.cohort)})


class LearnerGateView(LearnerAssignmentBase):
    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        if not flags.assessment_gate_enabled():
            raise Http404

    def get(self, request, slug, cohort_id, pk):
        a = self.assignment(pk)
        open_, reason = assessment.gate_open(request.user, a)
        en, ar = assessment.MESSAGES[reason] if reason else ("", "")
        return Response({"assignment": a.pk, "kind": a.kind, "open": open_, "reason": reason,
                         "detail": en, "detail_en": en, "detail_ar": ar})


# ---------------------------------------------------------------- T6 disputes

def learner_dispute(d):
    return {"id": d.pk, "submission": d.submission_id, "reason": d.reason, "status": d.status,
            "created_at": d.created_at, "resolution_note": d.resolution_note if d.status != d.STATUS_OPEN else "",
            "resolved_at": d.resolved_at}


def staff_dispute(d):
    out = learner_dispute(d)
    out.update(user=d.user_id, user_email=d.user.email, resolution_note=d.resolution_note, resolved_by=d.resolved_by_id,
               old_points=d.old_points, new_points=d.new_points, grade_points=getattr(getattr(d.submission, "grade", None), "points", None))
    return out


class LearnerDisputeView(LearnerAssignmentBase):
    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        if not flags.disputes_enabled():
            raise Http404

    def _own(self, pk, sid):
        a = self.assignment(pk)
        s = Submission.objects.filter(pk=sid, assignment=a, user=self.request.user).select_related("grade").first()
        if s is None:
            raise Http404  # someone else's submission looks like a missing one
        return s

    def get(self, request, slug, cohort_id, pk, sid):
        d = GradeDispute.objects.filter(submission=self._own(pk, sid)).first()
        if d is None:
            raise Http404
        return Response(learner_dispute(d))

    def post(self, request, slug, cohort_id, pk, sid):
        s = self._own(pk, sid)
        if not ProgramEnrollment.objects.filter(
            user=request.user, cohort=self.cohort, status=ProgramEnrollment.STATUS_ACTIVE
        ).exists():
            return _coded("not_active", http.HTTP_403_FORBIDDEN)
        reason = request.data.get("reason")
        if not isinstance(reason, str) or not reason.strip() or len(reason.strip()) > REASON_MAX:
            return _coded("reason_invalid", http.HTTP_400_BAD_REQUEST)
        grade = getattr(s, "grade", None)
        ok, code = assessment.can_dispute(grade)
        if not ok:
            return _coded(code, http.HTTP_409_CONFLICT, dispute_window_ends_at=assessment.dispute_window_end(grade))
        try:
            with transaction.atomic():
                d = GradeDispute.objects.create(submission=s, user=request.user, reason=reason.strip())
                record(request.user, "create", "GradeDispute", object_id=d.pk, object_repr=str(d.pk),
                       changes={"submission": s.pk, "grade": s.grade.pk}, request=request)
        except IntegrityError:
            return _coded("already_disputed", http.HTTP_409_CONFLICT)
        return Response(learner_dispute(d), status=http.HTTP_201_CREATED)


class DisputeListView(AssignmentsBase):
    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        if not flags.disputes_enabled():
            raise Http404

    def get(self, request, cohort_id):
        rows = (GradeDispute.objects.filter(submission__assignment__cohort=self.cohort)
                .select_related("user", "submission__grade", "resolved_by").order_by("status", "created_at", "id")[:200])
        return Response({"results": [staff_dispute(d) for d in rows]})


class DisputeResolveView(AssignmentsBase):
    """POST {outcome: upheld|adjusted, note, points (adjusted only)}. Every change is audited with old and new points."""

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        if not flags.disputes_enabled():
            raise Http404

    def post(self, request, cohort_id, pk):
        data = request.data
        outcome, note = data.get("outcome"), data.get("note")
        if outcome not in (GradeDispute.STATUS_UPHELD, GradeDispute.STATUS_ADJUSTED):
            return _bad("outcome_invalid")
        if not isinstance(note, str) or not note.strip() or len(note.strip()) > NOTE_MAX:
            return _bad("note_invalid")
        with transaction.atomic():
            d = (GradeDispute.objects.select_for_update(of=("self",))
                 .filter(pk=pk, submission__assignment__cohort=self.cohort).select_related("submission__assignment", "user").first())
            if d is None:
                raise Http404
            if d.status != GradeDispute.STATUS_OPEN:
                return _bad("already_resolved", "", http.HTTP_409_CONFLICT)
            grade = Grade.objects.select_for_update().get(submission=d.submission)
            old = grade.points
            changes = {"dispute": d.pk, "outcome": outcome, "old_points": str(old)}
            if outcome == GradeDispute.STATUS_ADJUSTED:
                try:
                    new = Decimal(str(data.get("points")))
                except (InvalidOperation, ValueError, TypeError):
                    return _bad("points_invalid")
                if not new.is_finite() or new < 0 or new > d.submission.assignment.max_points:
                    return _bad("points_out_of_range")
                grade.points = new
                grade.final_points = logic.final_points(d.submission.assignment, new, d.submission.is_late)
                grade.save(update_fields=["points", "final_points", "updated_at"])
                d.new_points = new
                changes.update(new_points=str(new), final_points=str(grade.final_points))
            d.status, d.resolved_by, d.resolved_at = outcome, request.user, timezone.now()
            d.resolution_note, d.old_points = note.strip(), old
            d.save()
            record(request.user, "update", "GradeDispute", object_id=d.pk, object_repr=str(d.pk),
                   changes=changes, request=request)
            if outcome == GradeDispute.STATUS_ADJUSTED:
                assessment.after_grade_change(d.submission)
        d = GradeDispute.objects.select_related("user", "submission__grade", "resolved_by").get(pk=d.pk)
        return Response(staff_dispute(d))


# ---------------------------------------------------------------- T7 integrity (staff only, advisory)

def flag_data(f):
    return {"id": f.pk, "kind": f.kind, "score": f.score, "status": f.status, "submission": f.submission_id,
            "other_submission": f.other_submission_id, "assignment": f.submission.assignment_id,
            "user": f.submission.user_id, "other_user": f.other_submission.user_id if f.other_submission_id else None,
            "ai_use_declaration": f.submission.ai_use_declaration, "created_at": f.created_at,
            "advisory": True}


class IntegrityBase(AssignmentsBase):
    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        if not flags.integrity_enabled():
            raise Http404


class IntegrityScanView(IntegrityBase):
    def post(self, request, cohort_id):
        aid = request.data.get("assignment")
        if isinstance(aid, bool) or not isinstance(aid, int):
            return _bad("invalid_assignment")
        a = Assignment.objects.filter(pk=aid, cohort=self.cohort).first()
        if a is None:
            raise Http404
        return Response({"flags_created": assessment.scan_similarity(a)})


class IntegrityFlagsView(IntegrityBase):
    def get(self, request, cohort_id):
        rows = (IntegrityFlag.objects.filter(submission__assignment__cohort=self.cohort)
                .select_related("submission", "other_submission").order_by("-score", "id")[:200])
        return Response({"results": [flag_data(f) for f in rows]})


class IntegrityFlagDetailView(IntegrityBase):
    """PATCH {status: dismissed|noted}. Records the review. Nothing else changes."""

    def patch(self, request, cohort_id, pk):
        st = request.data.get("status")
        if st not in (IntegrityFlag.STATUS_DISMISSED, IntegrityFlag.STATUS_NOTED):
            return _bad("status_invalid")
        f = (IntegrityFlag.objects.filter(pk=pk, submission__assignment__cohort=self.cohort)
             .select_related("submission", "other_submission").first())
        if f is None:
            raise Http404
        with transaction.atomic():
            f.status, f.reviewed_by = st, request.user
            f.save(update_fields=["status", "reviewed_by"])
            record(request.user, "update", "IntegrityFlag", object_id=f.pk, object_repr=str(f.pk),
                   changes={"status": st}, request=request)
        return Response(flag_data(f))
