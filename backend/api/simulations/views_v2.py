"""Runtime API for engine v2 (P04 T5). Every route answers 404 unless SIM_ENGINE_V2_ENABLED.

POST sessions/            start a session {scenario, seed?}
GET  sessions/<id>/       state
POST sessions/<id>/actions/  {action_id, action, value}  (idempotent by action_id)
POST sessions/<id>/advance/  {ticks?}
POST sessions/<id>/finish/   (idempotent)

Access: signed-in owner only; another user's session is a 404. State is rebuilt
by replaying the decision log from the seed (engine/actions/decisions.py).
Errors from the engine (validator, snapshot, action) are HTTP 400.
"""
import json
import secrets
from pathlib import Path

from django.conf import settings
from django.db import transaction
from django.http import Http404
from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import SimpleRateThrottle
from rest_framework.views import APIView

from .engine.actions import decisions
from .engine.actions.decisions import DecisionConflict
from .engine.actions.levers import ActionError
from .engine.core.expr import ExprError
from .engine.core.world import WorldConfigError
from .engine.schema.definition_v2 import DEFAULT_TICKS, MAX_TICKS
from .engine.snapshots import SnapshotError, save_snapshot
from .engine.assessment import assess
import re

from .experience import advisors, debrief, ranking, sim_access
from .experience import forecast as forecast_mod
from .experience.briefing import build_briefing, pick_language
from .experience.series import build_series
from .models import CompetencyEvidence, SimulationAssessment, SimulationSession, SimulationTemplate
from .flags import db_specs_enabled
from .models_experience import AdvisorProfile
from .models_specs import ScenarioSpec

FIXTURES = Path(__file__).resolve().parent / 'engine' / 'fixtures'
SCENARIOS = {'marketing_budget_v2'}  # allow-list: a request can never name a path
MAX_OPEN_SESSIONS = 20
MAX_SEED = 2 ** 63 - 1
_spec_cache = {}
_CONSULT_ID = re.compile(r'^[A-Za-z0-9_-]{1,64}$')


class SimV2Throttle(SimpleRateThrottle):
    """Per-user limit with its own counter. Rate: settings.SIM_V2_THROTTLE_RATE."""
    scope = 'sim_v2'

    def get_rate(self):
        return getattr(settings, 'SIM_V2_THROTTLE_RATE', '120/min')

    def get_cache_key(self, request, view):
        return self.cache_format % {'scope': self.scope, 'ident': request.user.pk}


def _db_spec(scenario):
    """Newest published ScenarioSpec (ADR-P25-001), or None. Never raises: any DB problem falls back."""
    try:
        row = ScenarioSpec.objects.filter(scenario=scenario, status=ScenarioSpec.PUBLISHED).order_by('-version').first()
    except Exception:  # noqa: BLE001 - table missing or DB down: keep v1/v2 running on the fixture
        return None
    return row.spec if row else None


def load_spec(scenario):
    if not isinstance(scenario, str):
        raise ActionError('unknown scenario')
    if db_specs_enabled() and _CONSULT_ID.match(scenario):
        spec = _db_spec(scenario)
        if spec is not None:
            return spec
    if scenario not in SCENARIOS:
        raise ActionError('unknown scenario')
    if scenario not in _spec_cache:
        _spec_cache[scenario] = json.loads((FIXTURES / f'{scenario}.json').read_text())
    return _spec_cache[scenario]


def _scenario_of(session):
    return session.template.slug.removeprefix('v2-').replace('-', '_')


def _total_ticks(spec):
    return spec['definition'].get('ticks', DEFAULT_TICKS)


def profile_of(assessment):
    """Performance profile: the Beta estimate per competency and the evidence with tick ids."""
    return {
        'competencies': assessment.competencies,
        'ticks_observed': assessment.ticks_observed,
        'evidence': [{'competency': e.competency, 'rule': e.rule, 'tick': e.tick,
                      'positive': e.positive, 'weight': e.weight, 'detail': e.detail}
                     for e in assessment.evidence.all()],
    }


def _body(request):
    return request.data if isinstance(request.data, dict) else {}


class V2Base(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [SimV2Throttle]

    def initial(self, request, *args, **kwargs):
        if not getattr(settings, 'SIM_ENGINE_V2_ENABLED', False):
            raise Http404  # flag off: the route does not exist, for everyone
        super().initial(request, *args, **kwargs)

    def handle_exception(self, exc):
        if isinstance(exc, (ActionError, SnapshotError, WorldConfigError, ExprError)):
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        if isinstance(exc, DecisionConflict):
            return Response({'detail': str(exc)}, status=status.HTTP_409_CONFLICT)
        return super().handle_exception(exc)

    def session_for(self, request, pk, lock=False):
        qs = SimulationSession.objects.select_related('template').filter(
            user=request.user, engine_version=2)
        if lock:
            qs = qs.select_for_update()
        try:
            return qs.get(pk=pk)
        except SimulationSession.DoesNotExist:
            raise Http404 from None

    def view_of(self, session, world, **extra):
        spec = load_spec(_scenario_of(session))
        data = {
            'session_id': session.pk,
            'scenario': _scenario_of(session),
            'status': session.status,
            'tick': world.tick,
            'ticks_total': _total_ticks(spec),
            'state': world.state,
            'events': world.event_log,
            'levers': spec['definition'].get('actions', {}),  # slider bounds (P05 T6)
            'pending': decisions.pending_for_tick(session.decision_history, spec['definition'], world.tick),
        }
        data.update(extra)
        return Response(data)

    def world_of(self, session):
        spec = load_spec(_scenario_of(session))
        tick = session.environment_state.get('tick', 0)
        world, by_tick = decisions.rebuild(spec, session.seed, session.pk, session.decision_history, tick)
        return spec, world, by_tick


class BriefingView(V2Base):
    """GET scenarios/<id>/briefing/[?lang=en|ar][&session=<id>]. Seed only with the caller's own session."""

    def get(self, request, scenario):
        if scenario not in SCENARIOS:
            raise Http404
        session = None
        raw = request.query_params.get('session')
        if raw:
            if not raw.isdigit():
                raise ActionError('session must be a whole number')
            session = self.session_for(request, int(raw))
            if _scenario_of(session) != scenario:
                raise Http404
        data = build_briefing(scenario, pick_language(request), session)
        if data is None:
            raise Http404
        return Response(data)


class ScenarioListView(V2Base):
    def get(self, request):
        from .experience.scenarios import list_v2_scenarios
        return Response({'scenarios': list_v2_scenarios()})


class SessionCreateView(V2Base):
    def post(self, request):
        body = _body(request)
        scenario = body.get('scenario')
        spec = load_spec(scenario)
        seed = body.get('seed')
        if seed is None:
            seed = secrets.randbelow(2 ** 31)
        elif isinstance(seed, bool) or not isinstance(seed, int) or not 0 <= seed <= MAX_SEED:
            raise ActionError(f'seed must be a whole number from 0 to {MAX_SEED}')
        with transaction.atomic():
            open_count = SimulationSession.objects.filter(
                user=request.user, engine_version=2, status='in_progress').count()
            if open_count >= MAX_OPEN_SESSIONS:
                return Response({'detail': 'too many open sessions'}, status=status.HTTP_409_CONFLICT)
            sim_access.enforce_run_start(request.user)  # P13B-S2-T03; flag off does nothing
            template, _ = SimulationTemplate.objects.get_or_create(
                slug='v2-' + scenario.replace('_', '-'),
                defaults={'title': spec['definition'].get('title') or scenario,
                          'description': 'Engine v2 scenario', 'engine_version': 2,
                          'is_active': False})
            if template.engine_version != 2:
                raise ActionError('scenario template is not an engine v2 template')
            difficulty = body.get('difficulty')
            if difficulty is not None and difficulty not in ranking.DIFFICULTIES:
                raise ActionError('difficulty must be easy, standard or hard')
            session = SimulationSession.objects.create(
                user=request.user, template=template, engine_version=2, seed=seed,
                environment_state={'tick': 0}, decision_history=[],
                resources_state={'difficulty': difficulty} if difficulty else {})
            _, world, _ = self.world_of(session)
            save_snapshot(session, 0, world.state, [])
        resp = self.view_of(session, world, seed=seed)
        resp.status_code = status.HTTP_201_CREATED
        return resp


class SessionStateView(V2Base):
    def get(self, request, pk):
        session = self.session_for(request, pk)
        _, world, _ = self.world_of(session)
        return self.view_of(session, world)


class SeriesView(V2Base):
    """GET sessions/<id>/series/?vars=a,b&start=0&limit=100 (P05 T5)."""

    def get(self, request, pk):
        session = self.session_for(request, pk)
        return Response(build_series(session, request.query_params))


class ActionView(V2Base):
    def post(self, request, pk):
        body = _body(request)
        with transaction.atomic():
            session = self.session_for(request, pk, lock=True)
            spec, world, _ = self.world_of(session)
            log = list(session.decision_history)
            entry, replayed = decisions.record(
                log, spec['definition'], body.get('action_id'), world.tick,
                body.get('action'), body.get('value'))
            if not replayed:
                if session.status != 'in_progress':
                    return Response({'detail': 'session is finished'}, status=status.HTTP_409_CONFLICT)
                session.decision_history = log
                session.decisions_made = len(log)
                session.save(update_fields=['decision_history', 'decisions_made', 'last_activity_at'])
        resp = self.view_of(session, world, accepted=entry, replayed=replayed)
        resp.status_code = status.HTTP_200_OK if replayed else status.HTTP_201_CREATED
        return resp


class AdvanceView(V2Base):
    def post(self, request, pk):
        body = _body(request)
        n = body.get('ticks', 1)
        if isinstance(n, bool) or not isinstance(n, int) or not 1 <= n <= MAX_TICKS:
            raise ActionError(f'ticks must be a whole number from 1 to {MAX_TICKS}')
        with transaction.atomic():
            session = self.session_for(request, pk, lock=True)
            if session.status != 'in_progress':
                return Response({'detail': 'session is finished'}, status=status.HTTP_409_CONFLICT)
            spec, world, _ = self.world_of(session)
            remaining = _total_ticks(spec) - world.tick
            if n > remaining:
                raise ActionError(f'only {remaining} ticks are left')
            run_ticks(session, spec, world, n)
            session.save(update_fields=['environment_state', 'last_activity_at'])
        return self.view_of(session, world, advanced=n)


def run_ticks(session, spec, world, n):
    """Step the world n ticks, save one snapshot per tick, set the session tick (caller saves)."""
    definition = spec['definition']
    for _ in range(n):
        t = world.tick
        before = len(world.event_log)
        world.step(decisions.pending_for_tick(session.decision_history, definition, t))
        save_snapshot(session, world.tick, world.state, world.event_log[before:])
    session.environment_state = {'tick': world.tick}


class DebriefView(V2Base):
    """GET sessions/<id>/debrief/ (P05 T11). Finished sessions only, owner only."""

    def get(self, request, pk):
        session = self.session_for(request, pk)
        if session.status != 'completed':
            return Response({'detail': 'the session is not finished'}, status=status.HTTP_409_CONFLICT)
        assessment = SimulationAssessment.objects.filter(session=session).first()
        if assessment is None:
            return Response({'detail': 'no assessment for this session'}, status=status.HTTP_409_CONFLICT)
        return Response(debrief.build_debrief(session, load_spec(_scenario_of(session)), assessment))


class ReflectionView(V2Base):
    """POST sessions/<id>/reflection/ {text}: the learner's saved note (P05 T12). Not graded."""

    def post(self, request, pk):
        text = _body(request).get('text')
        if not isinstance(text, str) or not text.strip() or len(text) > debrief.MAX_REFLECTION:
            raise ActionError(f'text must be 1 to {debrief.MAX_REFLECTION} characters')
        with transaction.atomic():
            session = self.session_for(request, pk, lock=True)
            if session.status != 'completed':
                return Response({'detail': 'the session is not finished'}, status=status.HTTP_409_CONFLICT)
            saved = debrief.save_reflection(session, text.strip(), timezone.now())
            session.save(update_fields=['resources_state', 'last_activity_at'])
        return Response({'session_id': session.pk, 'reflection': saved})


class AdvisorsView(V2Base):
    """GET sessions/<id>/advisors/[?lang=]: advisors with cost first, consults left, past advice (P05 T8)."""

    def get(self, request, pk):
        session = self.session_for(request, pk)
        lang = pick_language(request)
        log = [e for e in session.active_events if e.get('kind') == 'consult']
        limit = sim_access.limit_for(request.user)
        rows = []
        for p in AdvisorProfile.objects.filter(scenario=_scenario_of(session)).order_by('key'):
            try:
                cost = advisors.cost_ticks(p)
            except ActionError:
                continue  # a bad profile is not offered
            rows.append({'key': p.key, 'name': advisors._pick(p, 'name', lang),
                         'viewpoint': advisors._pick(p, 'viewpoint', lang),
                         'limits': advisors._pick(p, 'limits', lang), 'cost': {'ticks': cost}})
        return Response({
            'session_id': session.pk, 'status': session.status, 'advisors': rows,
            'used': len(log), 'limit': None if limit == float('inf') else limit,  # None = unlimited
            'remaining': None if limit == float('inf') else max(0, int(limit) - len(log)),
            'history': log,
        })


class ForecastView(V2Base):
    """POST sessions/<id>/forecast/ {plans: [{name?, actions: {lever: value}}], runs?} (P05 T9).

    Seeded what-if runs from the current state. Nothing is written to the decision log and
    the world does not change. Each forecast is counted per session
    (resources_state['forecast_uses']); over the limit is 403.
    """

    def post(self, request, pk):
        body = _body(request)
        with transaction.atomic():
            session = self.session_for(request, pk, lock=True)
            if session.status != 'in_progress':
                return Response({'detail': 'session is finished'}, status=status.HTTP_409_CONFLICT)
            spec, world, _ = self.world_of(session)
            plans = forecast_mod.parse_plans(spec['definition'], body.get('plans'))
            runs = forecast_mod.parse_runs(body.get('runs'))
            state = dict(session.resources_state or {})
            used = state.get('forecast_uses', 0)
            if not sim_access.consume_forecast(request.user, session, used):
                return Response({'detail': 'forecasts are not available'}, status=status.HTTP_403_FORBIDDEN)
            result = forecast_mod.forecast(spec, session.seed, session.pk, session.decision_history,
                                           world, plans, runs)
            state['forecast_uses'] = used + 1
            session.resources_state = state
            session.save(update_fields=['resources_state', 'last_activity_at'])
        limit = sim_access.forecast_limit_for(request.user)
        result['used'] = used + 1
        result['remaining'] = None if limit == float('inf') else max(0, int(limit) - used - 1)
        return Response(result)


class ConsultView(V2Base):
    """POST sessions/<id>/consult/ {consult_id, advisor} (P05 T7).

    Cost is the advisor's fixed tick cost, charged once per consult_id. The advice is stored
    in session.active_events. It never changes a lever. Limit denied gives 403.
    """

    def post(self, request, pk):
        body = _body(request)
        cid, key = body.get('consult_id'), body.get('advisor')
        if not isinstance(cid, str) or not _CONSULT_ID.match(cid):
            raise ActionError('consult_id must be 1 to 64 letters, digits, - or _')
        if not isinstance(key, str) or not key:
            raise ActionError('advisor is required')
        lang = pick_language(request)
        with transaction.atomic():
            session = self.session_for(request, pk, lock=True)
            log = list(session.active_events)
            for e in log:
                if e.get('kind') == 'consult' and e.get('id') == cid:
                    if e['advisor'] != key:
                        return Response({'detail': 'consult_id was already used for another advisor'},
                                        status=status.HTTP_409_CONFLICT)
                    spec, world, _ = self.world_of(session)
                    return self.view_of(session, world, consult=e, replayed=True)
            if session.status != 'in_progress':
                return Response({'detail': 'session is finished'}, status=status.HTTP_409_CONFLICT)
            profile = AdvisorProfile.objects.filter(scenario=_scenario_of(session), key=key).first()
            if profile is None:
                raise Http404
            used = sum(1 for e in log if e.get('kind') == 'consult')
            if not sim_access.consume(request.user, session, used):
                return Response({'detail': 'advisor consults are not available'},
                                status=status.HTTP_403_FORBIDDEN)
            cost = advisors.cost_ticks(profile)
            spec, world, _ = self.world_of(session)
            remaining = _total_ticks(spec) - world.tick
            if cost > remaining:
                raise ActionError(f'only {remaining} ticks are left')
            text, source = advisors.advise(profile, lang, world.tick, world.state, request.user.pk)
            entry = {'kind': 'consult', 'id': cid, 'advisor': key, 'tick': world.tick,
                     'cost': {'ticks': cost}, 'lang': lang, 'source': source, 'text': text}
            log.append(entry)
            session.active_events = log
            run_ticks(session, spec, world, cost)
            session.save(update_fields=['active_events', 'environment_state', 'last_activity_at'])
        resp = self.view_of(session, world, consult=entry, replayed=False)
        resp.status_code = status.HTTP_201_CREATED
        return resp


class FinishView(V2Base):
    def post(self, request, pk):
        with transaction.atomic():
            session = self.session_for(request, pk, lock=True)
            spec, world, _ = self.world_of(session)
            replayed = session.status != 'in_progress'
            if not replayed:
                session.status = 'completed'
                session.completed_at = timezone.now()
                session.save(update_fields=['status', 'completed_at', 'last_activity_at'])
            # One assessment per session: the row is created once, a repeat finish reads it.
            assessment = SimulationAssessment.objects.filter(session=session).first()
            if assessment is None:
                result = assess(spec, session.seed, session.pk, session.decision_history, world.tick)
                assessment = SimulationAssessment.objects.create(
                    session=session, competencies=result['competencies'], ticks_observed=world.tick)
                CompetencyEvidence.objects.bulk_create(
                    CompetencyEvidence(assessment=assessment, competency=e['competency'], rule=e['rule'],
                                       tick=e['tick'], positive=e['positive'], weight=e['weight'],
                                       detail=e['detail'][:300])
                    for e in result['evidence'])
                ranking.record_run(session, spec, assessment, _scenario_of(session))  # no-op while SIM_DAILY_ENABLED is off
        return self.view_of(session, world, replayed=replayed, assessment=profile_of(assessment))
