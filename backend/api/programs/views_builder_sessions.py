"""B1b staff API: per-session decks, the quality fix queue, and cohort version pinning.

POST/GET admin/program-builder/outlines/<id>/sessions/  start the session jobs (queue, no AI here) / list them
GET      admin/program-builder/fix-queue/               sessions that failed the Quality Bar, with their issues
POST     admin/program-builder/cohorts/<id>/pin/        {"version_id"} pin, or offer when the cohort already runs

Same access order as B1a: anonymous 401, non-staff 403, no programs.builder.run 403, flag off 404.
Everything the AI makes is a draft. Nothing here publishes. Errors carry code, detail and detail_ar.
"""
from django.http import Http404
from rest_framework import status as http
from rest_framework.response import Response
from rest_framework.settings import api_settings

from . import builder, builder_sessions
from .models import Cohort, ProgramVersionOffer
from .models_builder import BuilderOutline, BuilderSessionJob
from .throttles import BuilderSessionsThrottle
from .versions import VersionRefused
from .views_builder import BuilderStaffView
from .views_versions import AR as VERSION_AR


PIN_TEXT = {
    "pinned": ("The cohort is pinned to the version.", "تم تثبيت الدفعة على النسخة."),
    "offered": ("The cohort already has a version or is running. A super admin must approve the offer.",
                "للدفعة نسخة بالفعل أو هي جارية. يجب أن يوافق المشرف الأعلى على العرض."),
}


class SessionStaffView(BuilderStaffView):
    def handle_exception(self, exc):
        if isinstance(exc, builder.BuilderRefused) and exc.code in builder_sessions.MESSAGES:
            en, ar = builder_sessions.MESSAGES[exc.code]
            return Response({"code": exc.code, "detail": en, "detail_ar": ar}, status=exc.status)
        if isinstance(exc, VersionRefused):
            return Response({"code": exc.code, "detail": exc.detail, "detail_ar": VERSION_AR.get(exc.code, "")},
                            status=exc.status)
        return super().handle_exception(exc)


def _session(s):
    return {
        "id": s.pk, "outline_id": s.outline_id, "session_order": s.session_order, "status": s.status,
        "error": s.issues[0] if s.status == BuilderSessionJob.STATUS_FAILED and s.issues else None,
        "issues": s.issues, "cards": s.result.get("cards", []), "attempts": s.result.get("attempts", 0),
        "updated_at": s.updated_at.isoformat(),
    }


class OutlineSessionsView(SessionStaffView):
    throttle_classes = [*api_settings.DEFAULT_THROTTLE_CLASSES, BuilderSessionsThrottle]

    def get_throttles(self):  # the throttle counts the start request only; reading is free
        return super().get_throttles() if self.request.method == "POST" else []

    def post(self, request, pk):
        queued = builder_sessions.start_sessions(pk, request.user, request)
        return Response({"queued": len(queued)}, status=http.HTTP_202_ACCEPTED)

    def get(self, request, pk):
        if not BuilderOutline.objects.filter(pk=pk).exists():
            raise Http404
        rows = [_session(s) for s in BuilderSessionJob.objects.filter(outline_id=pk)]
        return Response({"count": len(rows), "results": rows})


class FixQueueView(SessionStaffView):
    def get(self, request):
        rows = (BuilderSessionJob.objects
                .filter(status__in=[BuilderSessionJob.STATUS_NEEDS_FIX, BuilderSessionJob.STATUS_FAILED])
                .select_related("outline__job")
                .order_by("outline__job__program_id", "created_at", "pk")[:100])  # per program, oldest first
        return Response({"results": [{**_session(s), "program_id": s.outline.job.program_id} for s in rows]})


class CohortPinView(SessionStaffView):
    def post(self, request, pk):
        data = request.data if isinstance(request.data, dict) else {}
        vid = data.get("version_id")
        if isinstance(vid, bool) or not isinstance(vid, int):
            raise VersionRefused("invalid_field", "version_id")
        result, row = builder_sessions.pin_cohort(pk, vid, request.user, request)
        en, ar = PIN_TEXT[result]
        body = {"result": result, "policy": builder_sessions.UPDATE_POLICY, "message": en, "message_ar": ar}
        if isinstance(row, ProgramVersionOffer):
            body["offer_id"] = row.pk
        elif isinstance(row, Cohort):
            body["cohort_id"] = row.pk
        return Response(body, status=http.HTTP_201_CREATED if result == "offered" else http.HTTP_200_OK)
