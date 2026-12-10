"""P20-A1: heartbeat (learner) and online-now (staff). Both answer 404 while
OPS_LIVE_TRACKING_ENABLED is off."""

from django.http import Http404
from rest_framework.permissions import IsAdminUser, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import UserRateThrottle
from rest_framework.views import APIView

from services import presence


class HeartbeatThrottle(UserRateThrottle):
    """Per-user limit. The app beats once a minute, so 6/min leaves room."""

    scope = "presence_heartbeat"
    fallback_rate = "6/min"

    def get_rate(self):
        return self.THROTTLE_RATES.get(self.scope) or self.fallback_rate


class _FlagGated(APIView):
    def initial(self, request, *args, **kwargs):
        # Anonymous callers get 401/403 first; the flag-off 404 is for signed-in users.
        self.perform_authentication(request)
        if not request.user or not request.user.is_authenticated:
            self.permission_denied(request)
        if not presence.is_enabled():
            raise Http404
        super().initial(request, *args, **kwargs)


class HeartbeatView(_FlagGated):
    """POST with no body. 204 whether or not the beat changed anything."""

    permission_classes = [IsAuthenticated]
    throttle_classes = [HeartbeatThrottle]

    def post(self, request):
        presence.record_heartbeat(request.user)
        return Response(status=204)


def _initials(user):
    letters = [(getattr(user, n, "") or "").strip()[:1] for n in ("first_name", "last_name")]
    return "".join(letters).upper()


class OnlineNowView(_FlagGated):
    """Staff only. ?limit= caps the list (default 100, max 500). Super admins also get
    "email" per row and may filter with ?q= (email text); for other staff both are ignored."""

    permission_classes = [IsAdminUser]

    def get(self, request):
        rows = presence.online_now().order_by("-last_seen")
        # Email text (shown and searchable) is for super admins only. Other staff get initials.
        is_super = bool(request.user.is_superuser)
        q = (request.query_params.get("q") or "").strip() if is_super else ""
        if q:
            rows = rows.filter(user__email__icontains=q)
        try:
            limit = max(1, min(int(request.query_params.get("limit", 100)), 500))
        except ValueError:
            limit = 100
        seen, results = set(), []
        for row in rows:
            if row.user_id in seen:
                continue
            seen.add(row.user_id)
            item = {
                "user_id": row.user_id,
                "initials": _initials(row.user),
                "last_seen": row.last_seen,
                "minutes_today": row.minutes,
                "sessions_today": row.sessions,
            }
            if is_super:
                item["email"] = row.user.email
            results.append(item)
        return Response({"count": len(results), "results": results[:limit]})
