"""P05 slice 2 routes, each behind its own kill switch (flags.py). Flag off: 404 for everyone.

POST sessions/<id>/rewind/        {tick}     (T10)
GET  sessions/<id>/attempts/                 (T10)
"""
from django.db import transaction
from django.http import Http404
from rest_framework import status
from rest_framework.response import Response

from . import flags
from .experience import rewind
from .models import SimulationSession
from .views_v2 import MAX_OPEN_SESSIONS, V2Base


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
