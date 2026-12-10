"""Live classroom API (RQ-065). Everything is behind DECKS_ENABLED and LIVE_REALTIME_ENABLED (both off by default).

Order of checks: sign-in and role first (401/403), then the flag (404 when off).
Presenter routes: deck owner, program instructor or staff. Audience routes: signed in, joined with the code.
"""
from django.http import Http404
from rest_framework import status as http
from rest_framework.exceptions import ParseError
from rest_framework.permissions import BasePermission, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from api.core.audit import record

from . import live
from .flags import live_sessions_enabled
from .models import Deck, LiveSession
from .throttles import (
    LiveControlThrottle,
    LiveJoinIPThrottle,
    LiveJoinThrottle,
    LivePollThrottle,
    LiveRespondThrottle,
)
from .views import IsDeckPresenter

NO_STORE = {"Cache-Control": "no-store"}


def _data(request):
    """The JSON body as a mapping. A list, a string or a number is a 400, never a 500."""
    d = request.data
    if not hasattr(d, "get"):
        raise ParseError("The body must be a JSON object.")
    return d


def _fail(err):
    return Response({"code": err.code, "detail": err.detail}, status=err.status)


class LiveGatedView(APIView):
    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        if hasattr(self, request.method.lower()) and not live_sessions_enabled():
            raise Http404


class IsLivePresenter(BasePermission):
    """Signed in, and staff or the presenter of this session. A missing session is 403 for non-staff."""

    def has_permission(self, request, view):
        user = request.user
        if not (user and user.is_authenticated):
            return False
        if user.is_staff:
            return True
        return LiveSession.objects.filter(pk=view.kwargs.get("sid"), presenter_id=user.pk).exists()


class LiveStartView(LiveGatedView):
    permission_classes = [IsAuthenticated, IsDeckPresenter]
    throttle_classes = [LiveControlThrottle]

    def post(self, request, pk):
        try:
            deck = Deck.objects.get(pk=pk)
        except Deck.DoesNotExist:
            raise Http404
        try:
            s = live.start(deck, request.user)
        except live.LiveError as err:
            return _fail(err)
        record(request.user, "deck.live.start", "LiveSession", str(s.pk), str(s), changes={"deck": deck.pk}, request=request)
        return Response(live.state_for_presenter(s), status=http.HTTP_201_CREATED, headers=NO_STORE)


class LivePresenterView(LiveGatedView):
    permission_classes = [IsAuthenticated, IsLivePresenter]
    throttle_classes = [LiveControlThrottle]

    def get(self, request, sid):
        try:
            s = LiveSession.objects.select_related("deck").get(pk=sid)
        except LiveSession.DoesNotExist:
            raise Http404
        return Response(live.state_for_presenter(s), headers=NO_STORE)


class LiveControlView(LiveGatedView):
    permission_classes = [IsAuthenticated, IsLivePresenter]
    throttle_classes = [LiveControlThrottle]

    def post(self, request, sid):
        data = _data(request)
        action = data.get("action")
        try:
            s = live.control(sid, action, data.get("index"))
        except LiveSession.DoesNotExist:
            raise Http404
        except live.LiveError as err:
            return _fail(err)
        if action in ("end", "rotate_code"):  # the rest are routine and high volume
            record(request.user, f"deck.live.{action}", "LiveSession", str(s.pk), str(s), changes={}, request=request)
        return Response(live.state_for_presenter(s), headers=NO_STORE)


class LiveModerateView(LiveGatedView):
    permission_classes = [IsAuthenticated, IsLivePresenter]
    throttle_classes = [LiveControlThrottle]

    def post(self, request, sid, rid):
        action = _data(request).get("action")
        try:
            r = live.moderate(sid, rid, action, request.user)
        except LiveSession.DoesNotExist:
            raise Http404
        except live.LiveError as err:
            return _fail(err)
        record(request.user, f"deck.live.{action}", "LiveResponse", str(r.pk), str(r),
               changes={"session": sid}, request=request)
        return Response({"id": r.pk, "status": r.status}, headers=NO_STORE)


class LiveJoinView(LiveGatedView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [LiveJoinThrottle, LiveJoinIPThrottle]

    def post(self, request):
        try:
            s, p = live.join(request.user, _data(request).get("code"))
        except live.LiveError as err:
            return _fail(err)
        return Response({"session": s.pk, "number": p.number}, headers=NO_STORE)


class _AudienceView(LiveGatedView):
    permission_classes = [IsAuthenticated]

    def participant(self, request, sid):
        p = live.participant_for(sid, request.user)
        if p is None:
            raise Http404  # not joined: the same answer as a session that does not exist
        return p


class LivePollView(_AudienceView):
    """The 2 s fallback (T5). It works with no websocket package. `since` is the last version the phone has."""

    throttle_classes = [LivePollThrottle]

    def get(self, request, sid):
        p = self.participant(request, sid)
        raw = request.query_params.get("since")
        since = int(raw) if raw and live.SINCE_RE.match(raw) else None  # ASCII digits, at most 9: never a 500
        try:
            return Response(live.state_for_audience(p, since), headers=NO_STORE)
        except live.LiveError as err:  # no longer entitled: the page shows "class no longer available"
            return _fail(err)


class LiveRespondView(_AudienceView):
    throttle_classes = [LiveRespondThrottle]

    def post(self, request, sid):
        p = self.participant(request, sid)
        d = _data(request)
        card_pk = d.get("card")
        if not isinstance(card_pk, int) or isinstance(card_pk, bool):
            return Response({"code": "bad_card", "detail": "bad_card"}, status=http.HTTP_400_BAD_REQUEST)
        try:
            r = live.respond(p, d.get("kind"), card_pk, choice=d.get("choice"), text=d.get("text"))
        except live.LiveError as err:
            return _fail(err)
        return Response({"id": r.pk, "status": r.status}, status=http.HTTP_201_CREATED, headers=NO_STORE)
