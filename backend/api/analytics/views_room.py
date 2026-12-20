"""Live-class tracking feed (E4, P21-A6-T2): the room points and tracking rows of one learner.

GET /api/v1/analytics/room-feed/                 the signed-in learner's own feed
GET /api/v1/analytics/room-feed/?user=<id>       staff with code analytics.report.view (audited)

Order of checks: sign-in (401), then the named permission when ?user= is given (403), then the
ROOM_POINTS_ENABLED flag (404). A learner can never read another person's feed: ?user= with no
permission is 403. The answer holds ids, labels (EN and AR), times and numbers: no names, no emails,
no answer text. Paged: limit at most 50, offset at most 1000, newest first, read through the
(actor, timestamp) index.
"""
from django.contrib.auth import get_user_model
from django.db.models import Sum
from django.http import Http404
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from api.core.audit import record
from api.core.permission_catalogue import has_catalogue_permission
from api.decks.flags import room_feed_enabled
from api.decks.throttles import RoomFeedThrottle
from api.gamification.room_points import FEED_LABELS, FEED_OBJECT_TYPES

PERMISSION = "analytics.report.view"
MAX_LIMIT = 50
DEFAULT_LIMIT = 20
MAX_OFFSET = 1000


def _int(raw, default, low, high):
    """A whole number in [low, high], or None when the text is not one."""
    if raw is None:
        return default
    if not (isinstance(raw, str) and raw.isascii() and raw.isdigit() and len(raw) <= 9):
        return None
    value = int(raw)
    return value if low <= value <= high else None


class RoomFeedView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [RoomFeedThrottle]

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)  # sign-in first
        self.target = request.user
        raw = request.query_params.get("user")
        if raw is not None:
            if not has_catalogue_permission(request.user, PERMISSION):
                self.permission_denied(request)  # 403: the learner cannot name someone else
            if not (raw.isascii() and raw.isdigit() and len(raw) <= 9):
                self.target = None  # answered as 400 in get(), after the flag
            else:
                self.target = get_user_model().objects.filter(pk=int(raw)).first()
                if self.target is None:
                    self.target = False
        if not room_feed_enabled():
            raise Http404

    def get(self, request):
        if self.target is None:
            return Response({"code": "bad_user", "detail": "user must be a number"}, status=400)
        if self.target is False:
            raise Http404
        limit = _int(request.query_params.get("limit"), DEFAULT_LIMIT, 1, MAX_LIMIT)
        offset = _int(request.query_params.get("offset"), 0, 0, MAX_OFFSET)
        if limit is None or offset is None:
            return Response({"code": "bad_page", "detail": "limit 1-50 and offset 0-1000"}, status=400)

        from api.analytics.models import LearningEvent
        from api.gamification.models import RoomPoint

        target = self.target
        rows = list(
            LearningEvent.objects.filter(actor=target, object_type__in=FEED_OBJECT_TYPES)
            .order_by("-timestamp", "-id")
            .values_list("verb", "object_type", "object_id", "timestamp")[offset:offset + limit + 1]
        )
        more = len(rows) > limit
        items = [
            {"verb": v, "type": t, "object_id": oid, "at": ts.isoformat(), "label": FEED_LABELS[t]}
            for v, t, oid, ts in rows[:limit]
        ]
        total = RoomPoint.objects.filter(user=target).aggregate(total=Sum("points"))["total"] or 0
        if target.pk != request.user.pk:
            record(request.user, "analytics.room_feed.view", "User", str(target.pk), "room feed",
                   changes={}, request=request)
        return Response(
            {"points_total": total, "items": items, "next_offset": offset + limit if more else None},
            headers={"Cache-Control": "no-store"},
        )
