"""P19-A6: learner states and at-risk tasks (staff of the cohort), join-click redirect (learners).

Order of answers for staff routes: anonymous 401, a user with no role on the cohort 403, then
404 while PROGRAMS_COHORTS_ENABLED or PROGRAMS_LEARNER_STATE_ENABLED is off. Staff means
is_staff, or an instructor or assistant of that cohort. Nobody else ever sees a task.
"""
import logging

from django.db import transaction
from django.db.models import Count
from django.http import Http404, HttpResponseRedirect
from django.utils import timezone
from rest_framework import status as http
from rest_framework.response import Response

from api.core.audit import record

from . import learner_state as ls
from .flags import learner_state_enabled
from .models import (
    AtRiskTask,
    LearnerCohortState,
    ProgramSession,
    SessionJoinClick,
)
from .views_sessions import CohortSessionBase, LearnerSessionBase, _bad

from .sessions import safe_http_url

PAGE = 500
log = logging.getLogger(__name__)


class StateBase(CohortSessionBase):
    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)  # permission first, then the cohorts 404
        if not learner_state_enabled():
            raise Http404


def _state_row(row, clicks):
    return {
        "user": row.user_id,
        "email": row.user.email,
        "state": row.state,
        "label_en": ls.label(row.state, "en"),
        "label_ar": ls.label(row.state, "ar"),
        "reasons": row.reasons,
        "since": row.since,
        "updated_at": row.updated_at,
        "join_clicks": clicks.get(row.user_id, 0),
    }


class LearnerStatesView(StateBase):
    """GET /programs/admin/cohorts/<id>/learner-states/ | POST refreshes (recomputes) the whole cohort."""

    def get(self, request, cohort_id):
        qs = LearnerCohortState.objects.filter(cohort=self.cohort).select_related("user").order_by("user_id")
        rows = list(qs[:PAGE])
        clicks = dict(
            SessionJoinClick.objects.filter(session__cohort=self.cohort)
            .order_by().values_list("user_id").annotate(n=Count("id"))
        )
        counts = {k: 0 for k, _ in LearnerCohortState.STATE_CHOICES}
        # order_by() clears the user_id ordering, which would otherwise join the GROUP BY
        for st, n in qs.order_by().values_list("state").annotate(n=Count("id")):
            counts[st] = n
        return Response({"counts": counts, "count": sum(counts.values()),
                         "results": [_state_row(r, clicks) for r in rows]})

    def post(self, request, cohort_id):
        counts = ls.sync_cohort(self.cohort, actor=request.user, request=request)
        return Response({"counts": counts})


class AtRiskTaskSerializerMixin:
    @staticmethod
    def one(t, emails):
        return {
            "id": t.pk,
            "user": t.user_id,
            "email": emails.get(t.user_id, ""),
            "reason": t.reason,
            "reason_en": ls.reason_label(t.reason, "en"),
            "reason_ar": ls.reason_label(t.reason, "ar"),
            "status": t.status,
            "note": t.note,
            "created_at": t.created_at,
            "resolved_at": t.resolved_at,
        }


def _emails(tasks):
    from django.contrib.auth import get_user_model

    ids = {t.user_id for t in tasks}
    return dict(get_user_model().objects.filter(pk__in=ids).values_list("pk", "email"))


class AtRiskTasksView(AtRiskTaskSerializerMixin, StateBase):
    """GET /programs/admin/cohorts/<id>/at-risk-tasks/?status=open|done|dismissed|auto_closed|all"""

    def get(self, request, cohort_id):
        status = request.query_params.get("status", AtRiskTask.STATUS_OPEN)
        valid = {c[0] for c in AtRiskTask.STATUS_CHOICES}
        if status != "all" and status not in valid:
            return _bad("invalid_field", "status")
        qs = AtRiskTask.objects.filter(cohort=self.cohort)
        if status != "all":
            qs = qs.filter(status=status)
        tasks = list(qs.order_by("-created_at", "id")[:PAGE])
        emails = _emails(tasks)
        return Response({"count": len(tasks), "results": [self.one(t, emails) for t in tasks]})


class AtRiskTaskDetailView(AtRiskTaskSerializerMixin, StateBase):
    """PATCH {"status": "done"|"dismissed", "note": ""} closes one open task of this cohort."""

    def patch(self, request, cohort_id, pk):
        data = request.data if isinstance(request.data, dict) else {}
        st = data.get("status")
        note = data.get("note", "")
        if st not in (AtRiskTask.STATUS_DONE, AtRiskTask.STATUS_DISMISSED):
            return _bad("invalid_field", "status")
        if not isinstance(note, str) or len(note) > 500:
            return _bad("invalid_field", "note")
        with transaction.atomic():
            t = AtRiskTask.objects.select_for_update().filter(pk=pk, cohort=self.cohort).first()
            if t is None:
                raise Http404
            if t.status != AtRiskTask.STATUS_OPEN:
                return _bad("not_open", "", http.HTTP_409_CONFLICT)
            t.status, t.note, t.resolved_at, t.resolved_by = st, note.strip(), timezone.now(), request.user
            t.save(update_fields=["status", "note", "resolved_at", "resolved_by"])
            record(request.user, "update", "AtRiskTask", object_id=t.pk, object_repr=f"cohort {self.cohort.pk}",
                   changes={"user_id": t.user_id, "reason": t.reason, "status": st}, request=request)
        return Response(self.one(t, _emails([t])))


class SessionJoinView(LearnerSessionBase):
    """GET /programs/sessions/<id>/join/ : records one click, then redirects to the join link.

    Stores the session, the learner and the time. No IP address and no user agent.
    The direct join_url in the sessions list stays for one release.
    """

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        if not learner_state_enabled():
            raise Http404

    def get(self, request, pk):
        s = self.member_session(request, pk)
        if s.mode == ProgramSession.MODE_IN_PERSON or not s.join_url:
            raise Http404
        if s.is_cancelled:
            return _bad("session_cancelled", "", http.HTTP_409_CONFLICT)
        url = safe_http_url(s.join_url)  # re-check at redirect time, never send a javascript: link
        if not url:
            raise Http404
        try:
            with transaction.atomic():
                SessionJoinClick.objects.create(session=s, user=request.user)
        except Exception:  # tracking must never block joining; log the type only, no PII
            log.warning("join click not recorded for session %s", s.pk, exc_info=False)
        resp = HttpResponseRedirect(url)
        resp["Cache-Control"] = "no-store"
        resp["Referrer-Policy"] = "no-referrer"
        return resp
