"""P25-F: play the kinds decision_tree, negotiation and resource_allocation. Sits under sim/v2/kinds/.

GET  scenarios/                  the playable scenarios
POST runs/                       start a run {scenario, seed?}
GET  runs/<id>/                  public state of the run
POST runs/<id>/actions/          {action_id, action} (idempotent by action_id); the last valid action finishes the run
GET  runs/<id>/debrief/          after the run is over: your result, the best play, tips

Every route is 404 unless SIM_ENGINE_V2_ENABLED and SIM_V3_KINDS_ENABLED are exactly True
(the first check is the v2 one). Owner only; another user's run is a 404. Learners get
public state only (see experience/kind_run.py).
"""
import secrets

from django.db import transaction
from django.http import Http404
from django.utils import timezone
from rest_framework import status
from rest_framework.response import Response

from .engine.actions.levers import ActionError
from .experience import kind_run as kr
from .experience.briefing import pick_language
from .flags import v3_kinds_enabled
from .models import SimulationSession, SimulationTemplate
from .views_v2 import MAX_SEED, V2Base, _body


class KindBase(V2Base):
    def initial(self, request, *args, **kwargs):
        if not v3_kinds_enabled():
            raise Http404  # switch off: the route does not exist, for everyone
        super().initial(request, *args, **kwargs)

    def run_for(self, request, pk, lock=False):
        qs = SimulationSession.objects.filter(
            user=request.user, engine_version=2, template__slug__startswith=kr.SLUG_PREFIX)
        if lock:
            qs = qs.select_for_update(of=('self',))
        try:
            return qs.get(pk=pk)
        except SimulationSession.DoesNotExist:
            raise Http404 from None


class ScenariosView(KindBase):
    def get(self, request):
        return Response({'scenarios': kr.scenario_list(pick_language(request))})


class RunCreateView(KindBase):
    def post(self, request):
        body = _body(request)
        scenario = body.get('scenario')
        data = kr.load_scenario(scenario)
        seed = body.get('seed')
        if seed is None:
            seed = secrets.randbelow(2 ** 31)
        elif isinstance(seed, bool) or not isinstance(seed, int) or not 0 <= seed <= MAX_SEED:
            raise ActionError(f'seed must be a whole number from 0 to {MAX_SEED}')
        lang = pick_language(request)
        with transaction.atomic():
            if SimulationSession.objects.filter(
                    user=request.user, engine_version=2, status='in_progress',
                    template__slug__startswith=kr.SLUG_PREFIX).count() >= kr.MAX_OPEN_RUNS:
                return Response({'detail': 'too many open runs'}, status=status.HTTP_409_CONFLICT)
            template, _ = SimulationTemplate.objects.get_or_create(
                slug=kr.SLUG_PREFIX + scenario.replace('_', '-'),
                defaults={'title': data['presentation']['en']['title'],
                          'description': 'Kind run (v3)', 'engine_version': 2, 'is_active': False})
            if template.engine_version != 2:
                raise ActionError('scenario template is not an engine v2 template')
            session = SimulationSession.objects.create(
                user=request.user, template=template, engine_version=2, seed=seed,
                environment_state={'scenario': scenario, 'actions': []})
            world = kr.replay(data, session)
        return Response(kr.run_view(session, data, lang, world), status=status.HTTP_201_CREATED)


class RunStateView(KindBase):
    def get(self, request, pk):
        session = self.run_for(request, pk)
        data = kr.load_scenario(session.environment_state['scenario'])
        return Response(kr.run_view(session, data, pick_language(request), kr.replay(data, session)))


class ActionView(KindBase):
    def post(self, request, pk):
        body = _body(request)
        lang = pick_language(request)
        with transaction.atomic():
            session = self.run_for(request, pk, lock=True)
            data = kr.load_scenario(session.environment_state['scenario'])
            if session.status != 'in_progress' and not any(
                    e['id'] == body.get('action_id') for e in kr.actions_of(session)):
                return Response({'detail': 'the run is finished'}, status=status.HTTP_409_CONFLICT)
            world, replayed = kr.act(data, session, body.get('action_id'), body.get('action'))
            if not replayed:
                session.decisions_made = len(kr.actions_of(session))
                fields = ['environment_state', 'decisions_made', 'last_activity_at']
                if world.done:
                    session.status = 'completed'
                    session.completed_at = timezone.now()
                    session.current_score = int(round(world.score()))
                    fields += ['status', 'completed_at', 'current_score']
                session.save(update_fields=fields)
        resp = Response(kr.run_view(session, data, lang, world))
        resp.data['replayed'] = replayed
        resp.status_code = status.HTTP_200_OK if replayed else status.HTTP_201_CREATED
        return resp


class RunDebriefView(KindBase):
    def get(self, request, pk):
        session = self.run_for(request, pk)
        if session.status != 'completed':
            return Response({'detail': 'the run is not finished'}, status=status.HTTP_409_CONFLICT)
        data = kr.load_scenario(session.environment_state['scenario'])
        return Response(kr.build_debrief(session, data, pick_language(request)))
