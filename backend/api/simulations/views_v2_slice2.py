"""P05 slice 2 routes, each behind its own kill switch (flags.py). Flag off: 404 for everyone.

POST sessions/<id>/rewind/        {tick}     (T10)
GET  sessions/<id>/attempts/                 (T10)
GET  sessions/<id>/debrief/chat/             (T13) saved messages
POST sessions/<id>/debrief/chat/  {message}  (T13)
GET  daily/                                  (T14)
GET  leaderboard/?scenario&seed&difficulty   (T14)
"""
from django.db import transaction
from django.http import Http404
from rest_framework import status
from rest_framework.response import Response

from rest_framework.throttling import SimpleRateThrottle

from . import flags
from .engine.actions.levers import ActionError
from .experience import daily, debrief, debrief_chat, ranking, rewind
from .experience.briefing import pick_language
from .models import SimulationAssessment, SimulationSession
from .views_v2 import MAX_OPEN_SESSIONS, SimV2Throttle, V2Base, _scenario_of, load_spec


class Gated(V2Base):
    flag = staticmethod(lambda: False)

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        if not self.flag():
            raise Http404


class RewindView(Gated):
    flag = staticmethod(flags.rewind_enabled)

    def post(self, request, pk):
        raw = request.data.get('tick') if isinstance(request.data, dict) else None
        with transaction.atomic():
            source = self.session_for(request, pk, lock=True)
            current = (source.environment_state or {}).get('tick', 0)
            tick = rewind.parse_tick(raw, current)
            if source.branches.count() >= rewind.MAX_BRANCHES:
                return Response({'detail': 'too many branches for this session'},
                                status=status.HTTP_409_CONFLICT)
            open_count = SimulationSession.objects.filter(
                user=request.user, engine_version=2, status='in_progress').count()
            if open_count >= MAX_OPEN_SESSIONS:
                return Response({'detail': 'too many open sessions'}, status=status.HTTP_409_CONFLICT)
            branch = rewind.make_branch(source, tick)
            _, world, _ = self.world_of(branch)
        resp = self.view_of(branch, world, parent_session=source.pk, branch_point_tick=tick,
                            seed=branch.seed)
        resp.status_code = status.HTTP_201_CREATED
        return resp


class AttemptsView(Gated):
    flag = staticmethod(flags.rewind_enabled)

    def get(self, request, pk):
        return Response(rewind.attempts_of(self.session_for(request, pk)))


class DailyView(Gated):
    """GET daily/: today's scenario, seed and difficulty, and the caller's best score on it (T14)."""
    flag = staticmethod(flags.daily_enabled)

    def get(self, request):
        return Response(daily.public(daily.today_challenge(), request.user))


class LeaderboardView(Gated):
    """GET leaderboard/?scenario&seed&difficulty: top 10 and 5 neighbours each side of the caller (T14)."""
    flag = staticmethod(flags.daily_enabled)

    def get(self, request):
        q = request.query_params
        scenario, difficulty = q.get('scenario', ''), q.get('difficulty', ranking.DEFAULT_DIFFICULTY)
        seed = q.get('seed', '')
        if scenario not in ranking.known_scenarios() or difficulty not in ranking.DIFFICULTIES:
            raise ActionError('unknown scenario or difficulty')
        if not seed.isdigit() or len(seed) > 18:
            raise ActionError('seed must be a whole number')
        return Response(ranking.board(request, scenario, int(seed), difficulty))


class ChatThrottle(SimpleRateThrottle):
    """Per-user limit on chat questions (POST only). Rate: settings.SIM_V2_CHAT_THROTTLE_RATE."""
    scope = 'sim_v2_chat'

    def get_rate(self):
        from django.conf import settings
        return getattr(settings, 'SIM_V2_CHAT_THROTTLE_RATE', '10/min')

    def allow_request(self, request, view):
        if request.method != 'POST':
            return True
        return super().allow_request(request, view)

    def get_cache_key(self, request, view):
        return self.cache_format % {'scope': self.scope, 'ident': request.user.pk}


class DebriefChatView(Gated):
    flag = staticmethod(flags.debrief_chat_enabled)
    throttle_classes = [SimV2Throttle, ChatThrottle]

    def get(self, request, pk):
        session = self.session_for(request, pk)
        return Response({'session_id': session.pk, 'messages': debrief_chat.history(session),
                         'max_messages': debrief_chat.MAX_USER_MESSAGES})

    def post(self, request, pk):
        body = request.data if isinstance(request.data, dict) else {}
        text = debrief_chat.clean_message(body.get('message'))
        lang = pick_language(request)
        with transaction.atomic():
            session = self.session_for(request, pk, lock=True)
            if session.status != 'completed':
                return Response({'detail': 'the session is not finished'}, status=status.HTTP_409_CONFLICT)
            assessment = SimulationAssessment.objects.filter(session=session).first()
            if assessment is None:
                return Response({'detail': 'no assessment for this session'}, status=status.HTTP_409_CONFLICT)
            if debrief_chat.user_count(session) >= debrief_chat.MAX_USER_MESSAGES:
                return Response({'detail': 'chat limit reached for this session'},
                                status=status.HTTP_429_TOO_MANY_REQUESTS)
            context = debrief.build_debrief(session, load_spec(_scenario_of(session)), assessment)
            reply = debrief_chat.answer(session, context, text, lang, request.user.pk)
        return Response(reply, status=status.HTTP_201_CREATED)
