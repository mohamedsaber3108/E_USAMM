"""P25-A2-T4 to T6: stakeholder runs (panel, rounds, debrief). Sits under sim/v2/stakeholders/.

GET  scenarios/                  list of stakeholder scenarios
POST runs/                       start a run {scenario, seed?}; round 1 (practice) opens
GET  runs/<id>/                  public view: rounds, report cards, the open round's panel
POST runs/<id>/turns/            {turn_id, stakeholder, approach, message?} (idempotent by turn_id)
POST runs/<id>/rounds/close/     close the open round, write its report card, open the next
GET  runs/<id>/debrief/          after the last scored round

Every route is 404 unless SIM_ENGINE_V2_ENABLED and SIM_V3_KINDS_ENABLED are exactly True
(the first check is the v2 one). Owner only; another user's run is a 404. Learners get
public_state only (see experience/stakeholder_run.py).
"""
import re
import secrets

from django.db import transaction
from django.http import Http404
from django.utils import timezone
from rest_framework import status
from rest_framework.response import Response

from .engine.actions.levers import ActionError
from .experience import stakeholder_run as sr
from .experience.briefing import pick_language
from .flags import v3_kinds_enabled
from .models import SimulationSession, SimulationTemplate
from .models_rounds import SimulationRound
from .views_v2 import MAX_SEED, V2Base, _body

SLUG_PREFIX = 'v3-stakeholder-'
_TURN_ID = re.compile(r'^[A-Za-z0-9_-]{1,64}$')


class StakeholderBase(V2Base):
    def initial(self, request, *args, **kwargs):
        if not v3_kinds_enabled():
            raise Http404  # switch off: the route does not exist, for everyone
        super().initial(request, *args, **kwargs)

    def run_for(self, request, pk, lock=False):
        qs = SimulationSession.objects.filter(
            user=request.user, engine_version=2, template__slug__startswith=SLUG_PREFIX)
        if lock:
            qs = qs.select_for_update(of=('self',))
        try:
            return qs.get(pk=pk)
        except SimulationSession.DoesNotExist:
            raise Http404 from None

    def run_view(self, session, lang, **extra):
        data = sr.load_scenario(session.environment_state['scenario'])
        rounds = list(session.rounds.all())
        open_round = next((r for r in rounds if r.status == 'open'), None)
        current = None
        if open_round is not None:
            world, _ = sr.replay(data, open_round)
            current = {'number': open_round.number, 'kind': open_round.kind,
                       'state': sr.public_state(world, data, lang),
                       'log': [sr.public_entry(a) for a in open_round.actions]}
        pres = data['presentation'][lang]
        out = {
            'session_id': session.pk, 'scenario': session.environment_state['scenario'],
            'title': pres['title'], 'intro': pres['intro'], 'status': session.status,
            'plan': data['rounds'],
            'rounds': [{'number': r.number, 'kind': r.kind, 'status': r.status, 'score': r.score,
                        'report_card': r.report_card or None} for r in rounds],
            'current': current,
        }
        out.update(extra)
        return Response(out)


class ScenariosView(StakeholderBase):
    def get(self, request):
        return Response({'scenarios': sr.scenario_list(pick_language(request))})


class RunCreateView(StakeholderBase):
    def post(self, request):
        body = _body(request)
        scenario = body.get('scenario')
        data = sr.load_scenario(scenario)
        seed = body.get('seed')
        if seed is None:
            seed = secrets.randbelow(2 ** 31)
        elif isinstance(seed, bool) or not isinstance(seed, int) or not 0 <= seed <= MAX_SEED:
            raise ActionError(f'seed must be a whole number from 0 to {MAX_SEED}')
        slug = SLUG_PREFIX + scenario.replace('_', '-')
        with transaction.atomic():
            if SimulationSession.objects.filter(
                    user=request.user, engine_version=2, status='in_progress',
                    template__slug__startswith=SLUG_PREFIX).count() >= sr.MAX_OPEN_RUNS:
                return Response({'detail': 'too many open runs'}, status=status.HTTP_409_CONFLICT)
            template, _ = SimulationTemplate.objects.get_or_create(
                slug=slug, defaults={'title': data['presentation']['en']['title'],
                                     'description': 'Stakeholder run (v3)', 'engine_version': 2,
                                     'is_active': False})
            if template.engine_version != 2:
                raise ActionError('scenario template is not an engine v2 template')
            session = SimulationSession.objects.create(
                user=request.user, template=template, engine_version=2, seed=seed,
                environment_state={'scenario': scenario})
            SimulationRound.objects.create(
                session=session, number=1, kind=sr.kind_of_round(data, 1), seed=sr.seed_for(seed, 1))
        resp = self.run_view(session, pick_language(request))
        resp.status_code = status.HTTP_201_CREATED
        return resp


class RunStateView(StakeholderBase):
    def get(self, request, pk):
        return self.run_view(self.run_for(request, pk), pick_language(request))


class TurnView(StakeholderBase):
    def post(self, request, pk):
        body = _body(request)
        turn_id = body.get('turn_id')
        if not isinstance(turn_id, str) or not _TURN_ID.match(turn_id):
            raise ActionError('turn_id must be 1 to 64 letters, digits, - or _')
        sid, approach = body.get('stakeholder'), body.get('approach')
        if not isinstance(sid, str) or not isinstance(approach, str):
            raise ActionError('stakeholder and approach are required')
        message = sr.clean_message(body.get('message'))
        lang = pick_language(request)
        with transaction.atomic():
            session = self.run_for(request, pk, lock=True)
            data = sr.load_scenario(session.environment_state['scenario'])
            rnd = session.rounds.filter(status='open').first()
            if session.status != 'in_progress' or rnd is None:
                return Response({'detail': 'the run is finished'}, status=status.HTTP_409_CONFLICT)
            entry, replayed = sr.take_turn(data, lang, rnd, turn_id, sid, approach, message, request.user.pk)
            if not replayed:
                rnd.save(update_fields=['actions'])
                session.decisions_made = session.decisions_made + 1
                session.save(update_fields=['decisions_made', 'last_activity_at'])
        resp = self.run_view(session, lang, turn=sr.public_entry(entry), replayed=replayed)
        resp.status_code = status.HTTP_200_OK if replayed else status.HTTP_201_CREATED
        return resp


class RoundCloseView(StakeholderBase):
    def post(self, request, pk):
        lang = pick_language(request)
        with transaction.atomic():
            session = self.run_for(request, pk, lock=True)
            data = sr.load_scenario(session.environment_state['scenario'])
            rnd = session.rounds.filter(status='open').first()
            if rnd is None:
                return self.run_view(session, lang, replayed=True)
            world, steps = sr.replay(data, rnd)
            if rnd.kind == 'scored' and not world.done:
                return Response({'detail': 'a scored round must be played to the end'},
                                status=status.HTTP_409_CONFLICT)
            rnd.report_card = sr.report_card(data, lang, rnd, world, steps)
            rnd.score = rnd.report_card['score']
            rnd.status = 'closed'
            rnd.closed_at = timezone.now()
            rnd.save(update_fields=['report_card', 'score', 'status', 'closed_at'])
            if rnd.number < sr.total_rounds(data):
                SimulationRound.objects.create(
                    session=session, number=rnd.number + 1, kind=sr.kind_of_round(data, rnd.number + 1),
                    seed=sr.seed_for(session.seed, rnd.number + 1))
            else:
                best = max(r.score or 0 for r in session.rounds.filter(kind='scored'))
                session.status = 'completed'
                session.completed_at = timezone.now()
                session.current_score = int(round(best))
                session.save(update_fields=['status', 'completed_at', 'current_score', 'last_activity_at'])
        return self.run_view(session, lang, replayed=False)


class RunDebriefView(StakeholderBase):
    def get(self, request, pk):
        session = self.run_for(request, pk)
        if session.status != 'completed':
            return Response({'detail': 'the run is not finished'}, status=status.HTTP_409_CONFLICT)
        data = sr.load_scenario(session.environment_state['scenario'])
        return Response(sr.build_debrief(session, data, pick_language(request), list(session.rounds.all())))
