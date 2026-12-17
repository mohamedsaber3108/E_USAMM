"""C3: staff read API for one learner's communication timeline.

  GET  notifications/admin/users/<user_id>/timeline/   ?kind=mail_sent,inbox_message  ?offset=N

Staff only (anonymous 401, learner 403). The target must be an existing learner: an unknown id or
a staff account is 404. Entries hold subjects and source pointers, never bodies. Read only.
"""
from django.contrib.auth import get_user_model
from django.http import Http404
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView

from . import timeline
from .models_timeline import TimelineEntry

PAGE = 50


class LearnerTimelineView(APIView):
    permission_classes = [IsAdminUser]

    def get(self, request, user_id):
        learner = get_user_model().objects.filter(pk=user_id, is_staff=False).first()
        if learner is None:
            raise Http404()
        params = request.query_params
        kinds = [k for k in (params.get("kind") or "").split(",") if k in dict(TimelineEntry.KINDS)]
        try:
            offset = max(int(params.get("offset", 0)), 0)
        except ValueError:
            return Response({"code": "bad_offset", "detail": "offset must be a number.",
                             "detail_ar": "قيمة offset يجب أن تكون رقماً."}, status=400)
        qs = timeline.for_user(learner, kinds)
        return Response({"count": qs.count(), "offset": offset,
                         "results": [timeline.present(e) for e in qs[offset:offset + PAGE]]})
