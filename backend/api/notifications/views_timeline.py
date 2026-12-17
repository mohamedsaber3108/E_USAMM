"""C3: staff read API for one learner's communication timeline.

  GET  notifications/admin/users/<user_id>/timeline/   ?kind=mail_sent,inbox_message  ?offset=N

Order of checks: sign-in and staff first (anonymous 401, learner 403), then TIMELINE_ENABLED
(exactly True, otherwise 404 for staff, like the inbox). The target must be an existing learner:
an unknown id or a staff account is 404. An unknown ?kind= value is 400. Each read is written to
the audit log (who read whose timeline, no entry content). Entries hold subjects and source
pointers, never bodies. Read only.
"""
from django.conf import settings
from django.contrib.auth import get_user_model
from django.http import Http404
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView

from api.core import audit

from . import timeline
from .models_timeline import TimelineEntry

PAGE = 50


def _bad(code, en, ar):
    return Response({"code": code, "detail": en, "detail_ar": ar}, status=400)


class LearnerTimelineView(APIView):
    permission_classes = [IsAdminUser]

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        if getattr(settings, "TIMELINE_ENABLED", False) is not True:
            raise Http404()

    def get(self, request, user_id):
        learner = get_user_model().objects.filter(pk=user_id, is_staff=False).first()
        if learner is None:
            raise Http404()
        params = request.query_params
        kinds = [k for k in (params.get("kind") or "").split(",") if k]
        if any(k not in dict(TimelineEntry.KINDS) for k in kinds):
            return _bad("bad_kind", "Unknown kind.", "نوع غير معروف.")
        try:
            offset = max(int(params.get("offset", 0)), 0)
        except ValueError:
            return _bad("bad_offset", "offset must be a number.", "قيمة offset يجب أن تكون رقماً.")
        qs = timeline.for_user(learner, kinds)
        results = [timeline.present(e) for e in qs[offset:offset + PAGE]]
        audit.record(
            request.user, "view", "TimelineEntry", object_id=learner.pk,
            object_repr=f"timeline of user {learner.pk}",
            changes={"op": "timeline_read", "kinds": kinds, "offset": offset, "returned": len(results)},
            request=request, reason="timeline read",
        )
        return Response({"count": qs.count(), "offset": offset, "limit": PAGE, "results": results})
