"""P04 T5: runtime API for engine v2 (views_v2.py)."""
import json
from pathlib import Path
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from api.simulations.engine.kinds.stocks_flows import StocksFlowsWorld
from api.simulations.engine.snapshots import SnapshotError, load_snapshot
from api.simulations.models import SimulationSession, SimulationTickSnapshot

BASE = '/api/v1/simulations/sim/v2/sessions/'
SPEC = json.loads((Path(__file__).parent / 'engine' / 'fixtures' / 'marketing_budget_v2.json').read_text())
TOTAL = SPEC['definition']['ticks']  # 30


def act(aid, value, action='set_spend'):
    return {'action_id': aid, 'action': action, 'value': value}


@override_settings(SIM_ENGINE_V2_ENABLED=True)
class V2Base(TestCase):
    def setUp(self):
        cache.clear()
        U = get_user_model()
        self.user = U.objects.create_user(email='v2a@t.com', password='Str0ng-Test-Pass!42')
        self.other = U.objects.create_user(email='v2b@t.com', password='Str0ng-Test-Pass!42')
        self.c = APIClient()
        self.c.force_authenticate(self.user)
        self.oc = APIClient()
        self.oc.force_authenticate(self.other)

    def create(self, client=None, seed=7):
        r = (client or self.c).post(BASE, {'scenario': 'marketing_budget_v2', 'seed': seed}, format='json')
        self.assertEqual(r.status_code, 201, r.content)
        return r.data['session_id']

    def url(self, sid, tail=''):
        return f'{BASE}{sid}/{tail}'


class FlagAndAuthTests(V2Base):
    def all_routes(self, sid=1):
        return [('post', BASE, {'scenario': 'marketing_budget_v2'}),
                ('get', self.url(sid), None),
                ('post', self.url(sid, 'actions/'), act('a1', 100)),
                ('post', self.url(sid, 'advance/'), {'ticks': 1}),
                ('post', self.url(sid, 'finish/'), {})]

    @override_settings(SIM_ENGINE_V2_ENABLED=False)
    def test_flag_off_is_404_on_every_route_even_for_anonymous(self):
        for client in (self.c, APIClient()):
            for method, url, body in self.all_routes():
                r = getattr(client, method)(url, body, format='json') if body is not None else getattr(client, method)(url)
                self.assertEqual(r.status_code, 404, (method, url))
        self.assertEqual(SimulationSession.objects.count(), 0)

    def test_flag_missing_is_404(self):
        from django.conf import settings
        with override_settings():
            del settings.SIM_ENGINE_V2_ENABLED
            self.assertEqual(self.c.get(self.url(1)).status_code, 404)

    def test_anonymous_is_refused_on_every_route(self):
        sid = self.create()
        for method, url, body in self.all_routes(sid):
            anon = APIClient()
            r = getattr(anon, method)(url, body, format='json') if body is not None else getattr(anon, method)(url)
            self.assertIn(r.status_code, (401, 403), (method, url))
        self.assertEqual(SimulationSession.objects.count(), 1)

    def test_other_user_gets_404_and_changes_nothing(self):
        sid = self.create()
        self.assertEqual(self.oc.get(self.url(sid)).status_code, 404)
        self.assertEqual(self.oc.post(self.url(sid, 'actions/'), act('x', 100), format='json').status_code, 404)
        self.assertEqual(self.oc.post(self.url(sid, 'advance/'), {'ticks': 1}, format='json').status_code, 404)
        self.assertEqual(self.oc.post(self.url(sid, 'finish/'), {}, format='json').status_code, 404)
        s = SimulationSession.objects.get(pk=sid)
        self.assertEqual((s.status, s.decision_history, s.environment_state), ('in_progress', [], {'tick': 0}))

    def test_missing_id_and_legacy_session_are_404(self):
        self.assertEqual(self.c.get(self.url(99999)).status_code, 404)
        legacy = self.create()
        SimulationSession.objects.filter(pk=legacy).update(engine_version=1)
        self.assertEqual(self.c.get(self.url(legacy)).status_code, 404)

    @override_settings(SIM_V2_THROTTLE_RATE='3/min')
    def test_rate_limit(self):
        codes = [self.c.get(self.url(99999)).status_code for _ in range(5)]
        self.assertEqual(codes[:3], [404, 404, 404])
        self.assertEqual(codes[3:], [429, 429])

    def test_legacy_routes_still_work(self):
        self.assertEqual(self.c.get('/api/v1/simulations/sessions/').status_code, 200)
        self.assertEqual(self.c.get('/api/v1/simulations/templates/').status_code, 200)


class CreateTests(V2Base):
    def test_create_returns_start_state_and_snapshot(self):
        r = self.c.post(BASE, {'scenario': 'marketing_budget_v2', 'seed': 5}, format='json')
        self.assertEqual(r.status_code, 201)
        self.assertEqual((r.data['tick'], r.data['ticks_total'], r.data['seed'], r.data['status']),
                         (0, TOTAL, 5, 'in_progress'))
        self.assertEqual(r.data['state']['spend'], 500)
        s = SimulationSession.objects.get(pk=r.data['session_id'])
        self.assertEqual((s.engine_version, s.seed, s.user), (2, 5, self.user))
        self.assertEqual(s.template.engine_version, 2)
        self.assertFalse(s.template.is_active)
        self.assertEqual(load_snapshot(s, 0)[0]['spend'], 500)

    def test_random_seed_when_none_given_and_template_reused(self):
        a = self.c.post(BASE, {'scenario': 'marketing_budget_v2'}, format='json')
        b = self.c.post(BASE, {'scenario': 'marketing_budget_v2', 'seed': 0}, format='json')
        self.assertEqual((a.status_code, b.status_code, b.data['seed']), (201, 201, 0))
        self.assertIsInstance(a.data['seed'], int)
        ta = SimulationSession.objects.get(pk=a.data['session_id']).template_id
        tb = SimulationSession.objects.get(pk=b.data['session_id']).template_id
        self.assertEqual(ta, tb)

    def test_bad_scenario_is_400(self):
        for scenario in (None, 'nope', '', '../../etc/passwd', 'marketing_budget_v2.json', 123, ['marketing_budget_v2'], {}):
            r = self.c.post(BASE, {'scenario': scenario}, format='json')
            self.assertEqual(r.status_code, 400, scenario)
        self.assertEqual(self.c.post(BASE, {}, format='json').status_code, 400)
        self.assertEqual(self.c.post(BASE, ['x'], format='json').status_code, 400)
        self.assertEqual(SimulationSession.objects.count(), 0)

    def test_bad_seed_is_400(self):
        for seed in (-1, 'a', True, 1.5, 2 ** 63, [1], {}):
            r = self.c.post(BASE, {'scenario': 'marketing_budget_v2', 'seed': seed}, format='json')
            self.assertEqual(r.status_code, 400, seed)
        ok = self.c.post(BASE, {'scenario': 'marketing_budget_v2', 'seed': 2 ** 63 - 1}, format='json')
        self.assertEqual(ok.status_code, 201)

    def test_open_session_cap(self):
        for _ in range(20):
            self.create()
        r = self.c.post(BASE, {'scenario': 'marketing_budget_v2'}, format='json')
        self.assertEqual(r.status_code, 409)
        self.assertEqual(self.create(client=self.oc) > 0, True)  # other user is not affected

    def test_snapshot_error_on_create_is_400_and_rolls_back(self):
        with mock.patch('api.simulations.views_v2.save_snapshot', side_effect=SnapshotError('too big')):
            r = self.c.post(BASE, {'scenario': 'marketing_budget_v2'}, format='json')
        self.assertEqual((r.status_code, r.data['detail']), (400, 'too big'))
        self.assertEqual(SimulationSession.objects.count(), 0)


class ActionTests(V2Base):
    def test_action_is_pending_until_advance(self):
        sid = self.create()
        r = self.c.post(self.url(sid, 'actions/'), act('a1', 1500), format='json')
        self.assertEqual((r.status_code, r.data['replayed']), (201, False))
        self.assertEqual(r.data['pending'], {'spend': 1500.0})
        self.assertEqual(r.data['state']['spend'], 500)
        r = self.c.post(self.url(sid, 'advance/'), {}, format='json')
        self.assertEqual((r.data['tick'], r.data['state']['spend'], r.data['pending']), (1, 1500, {}))

    def test_same_action_id_is_idempotent(self):
        sid = self.create()
        first = self.c.post(self.url(sid, 'actions/'), act('a1', 1500), format='json')
        again = self.c.post(self.url(sid, 'actions/'), act('a1', 1500), format='json')
        self.assertEqual((first.status_code, again.status_code, again.data['replayed']), (201, 200, True))
        self.assertEqual(again.data['accepted'], first.data['accepted'])
        s = SimulationSession.objects.get(pk=sid)
        self.assertEqual(len(s.decision_history), 1)
        self.assertEqual(s.decisions_made, 1)

    def test_replay_after_advance_does_not_apply_again(self):
        sid = self.create()
        self.c.post(self.url(sid, 'actions/'), act('a1', 1500), format='json')
        self.c.post(self.url(sid, 'advance/'), {'ticks': 2}, format='json')
        again = self.c.post(self.url(sid, 'actions/'), act('a1', 1500), format='json')
        self.assertEqual((again.status_code, again.data['tick'], again.data['pending']), (200, 2, {}))
        self.assertEqual(len(SimulationSession.objects.get(pk=sid).decision_history), 1)

    def test_same_id_other_content_is_409(self):
        sid = self.create()
        self.c.post(self.url(sid, 'actions/'), act('a1', 1500), format='json')
        r = self.c.post(self.url(sid, 'actions/'), act('a1', 1600), format='json')
        self.assertEqual(r.status_code, 409)
        self.assertEqual(SimulationSession.objects.get(pk=sid).decision_history[0]['value'], 1500.0)

    def test_two_actions_same_tick_last_wins(self):
        sid = self.create()
        self.c.post(self.url(sid, 'actions/'), act('a1', 100), format='json')
        self.c.post(self.url(sid, 'actions/'), act('a2', 900), format='json')
        r = self.c.post(self.url(sid, 'advance/'), {}, format='json')
        self.assertEqual(r.data['state']['spend'], 900)

    def test_bad_input_is_400_and_writes_nothing(self):
        sid = self.create()
        cases = [
            {}, {'action_id': 'a', 'action': 'set_spend'},                     # no value
            act('a', None), act('a', 'abc'), act('a', True), act('a', [1]), act('a', 'NaN'),
            act('a', -0.01), act('a', 5000.01), act('a', 10 ** 30), act('a', -1),
            act('a', 100, action='nope'), act('a', 100, action=None), act('a', 100, action=['set_spend']),
            act('', 100), act(None, 100), act('x' * 65, 100), act('bad id', 100), act('a/b', 100),
            act(['a'], 100), act(5, 100),
        ]
        for body in cases:
            r = self.c.post(self.url(sid, 'actions/'), body, format='json')
            self.assertEqual(r.status_code, 400, body)
        self.assertEqual(self.c.post(self.url(sid, 'actions/'), ['x'], format='json').status_code, 400)
        self.assertEqual(SimulationSession.objects.get(pk=sid).decision_history, [])

    def test_range_edges_are_accepted(self):
        sid = self.create()
        self.assertEqual(self.c.post(self.url(sid, 'actions/'), act('lo', 0), format='json').status_code, 201)
        self.assertEqual(self.c.post(self.url(sid, 'actions/'), act('hi', 5000), format='json').status_code, 201)
        self.assertEqual(self.c.post(self.url(sid, 'actions/'), act('A_1-b', 2500.5), format='json').status_code, 201)

    def test_action_log_cap(self):
        sid = self.create()
        with mock.patch('api.simulations.engine.actions.decisions.MAX_LOG', 2):
            for i in range(2):
                self.assertEqual(self.c.post(self.url(sid, 'actions/'), act(f'a{i}', 10), format='json').status_code, 201)
            self.assertEqual(self.c.post(self.url(sid, 'actions/'), act('a9', 10), format='json').status_code, 400)

    def test_action_after_finish_is_409_but_replay_is_ok(self):
        sid = self.create()
        self.c.post(self.url(sid, 'actions/'), act('a1', 100), format='json')
        self.c.post(self.url(sid, 'finish/'), {}, format='json')
        self.assertEqual(self.c.post(self.url(sid, 'actions/'), act('a2', 100), format='json').status_code, 409)
        self.assertEqual(self.c.post(self.url(sid, 'actions/'), act('a1', 100), format='json').status_code, 200)


class AdvanceTests(V2Base):
    def test_advance_default_and_many_store_snapshots_and_events(self):
        sid = self.create()
        r = self.c.post(self.url(sid, 'advance/'), format='json')
        self.assertEqual((r.status_code, r.data['tick'], r.data['advanced']), (200, 1, 1))
        r = self.c.post(self.url(sid, 'advance/'), {'ticks': 19}, format='json')
        self.assertEqual(r.data['tick'], 20)
        # the scripted event at tick 20 is in the response and in that tick's snapshot
        self.assertIn('competitor_launch', [e['id'] for e in r.data['events']])
        s = SimulationSession.objects.get(pk=sid)
        self.assertEqual(SimulationTickSnapshot.objects.filter(session=s).count(), 21)
        _, events = load_snapshot(s, 20)
        self.assertIn('competitor_launch', [e['id'] for e in events])

    def test_bad_ticks_is_400(self):
        sid = self.create()
        for n in (0, -1, True, '2', 1.5, None, [1], 1001, 10 ** 6, 10 ** 30):
            r = self.c.post(self.url(sid, 'advance/'), {'ticks': n}, format='json')
            self.assertEqual(r.status_code, 400, n)
        self.assertEqual(self.c.post(self.url(sid, 'advance/'), ['x'], format='json').status_code, 200)  # body ignored, default 1
        self.assertEqual(SimulationSession.objects.get(pk=sid).environment_state, {'tick': 1})

    def test_advance_past_the_end_is_400(self):
        sid = self.create()
        r = self.c.post(self.url(sid, 'advance/'), {'ticks': TOTAL + 1}, format='json')
        self.assertEqual(r.status_code, 400)
        self.assertEqual(self.c.get(self.url(sid)).data['tick'], 0)
        self.assertEqual(self.c.post(self.url(sid, 'advance/'), {'ticks': TOTAL}, format='json').status_code, 200)
        r = self.c.post(self.url(sid, 'advance/'), {'ticks': 1}, format='json')
        self.assertEqual((r.status_code, r.data['detail']), (400, 'only 0 ticks are left'))

    def test_snapshot_error_is_400_and_nothing_is_kept(self):
        sid = self.create()
        with mock.patch('api.simulations.views_v2.save_snapshot', side_effect=SnapshotError('events too large')):
            r = self.c.post(self.url(sid, 'advance/'), {'ticks': 3}, format='json')
        self.assertEqual((r.status_code, r.data['detail']), (400, 'events too large'))
        self.assertEqual(self.c.get(self.url(sid)).data['tick'], 0)
        self.assertEqual(SimulationTickSnapshot.objects.filter(session_id=sid).count(), 1)

    def test_advance_after_finish_is_409(self):
        sid = self.create()
        self.c.post(self.url(sid, 'finish/'), {}, format='json')
        self.assertEqual(self.c.post(self.url(sid, 'advance/'), {}, format='json').status_code, 409)

    def test_bad_definition_is_400(self):
        sid = self.create()
        broken = json.loads(json.dumps(SPEC))
        broken['sections']['flows']['bad'] = {'from': 'nope', 'rate': '1'}
        with mock.patch('api.simulations.views_v2.load_spec', return_value=broken):
            self.assertEqual(self.c.get(self.url(sid)).status_code, 400)


class FinishAndStateTests(V2Base):
    def test_finish_twice_returns_same_result(self):
        sid = self.create()
        self.c.post(self.url(sid, 'advance/'), {'ticks': 5}, format='json')
        one = self.c.post(self.url(sid, 'finish/'), {}, format='json')
        two = self.c.post(self.url(sid, 'finish/'), {}, format='json')
        self.assertEqual((one.status_code, two.status_code), (200, 200))
        self.assertEqual((one.data['status'], one.data['replayed'], two.data['replayed']), ('completed', False, True))
        self.assertEqual(one.data['state'], two.data['state'])
        s = SimulationSession.objects.get(pk=sid)
        self.assertEqual(s.status, 'completed')
        first_done = s.completed_at
        self.c.post(self.url(sid, 'finish/'), {}, format='json')
        s.refresh_from_db()
        self.assertEqual(s.completed_at, first_done)

    def test_finish_early_is_allowed(self):
        sid = self.create()
        r = self.c.post(self.url(sid, 'finish/'), {}, format='json')
        self.assertEqual((r.status_code, r.data['tick']), (200, 0))

    def test_get_state_matches_last_response(self):
        sid = self.create()
        adv = self.c.post(self.url(sid, 'advance/'), {'ticks': 7}, format='json')
        got = self.c.get(self.url(sid))
        self.assertEqual(got.data['state'], adv.data['state'])
        self.assertEqual(got.data['events'], adv.data['events'])

    def test_session_never_touches_legacy_score(self):
        sid = self.create()
        self.c.post(self.url(sid, 'advance/'), {'ticks': 3}, format='json')
        self.assertEqual(SimulationSession.objects.get(pk=sid).current_score, 0)


class DeterminismTests(V2Base):
    def run_session(self, seed, plan):
        """plan: list of (tick_to_reach, action id, value). Returns the final state."""
        sid = self.create(seed=seed)
        for n, (aid, value) in enumerate(plan):
            self.c.post(self.url(sid, 'actions/'), act(aid, value), format='json')
            self.c.post(self.url(sid, 'advance/'), {'ticks': 5}, format='json')
        return self.c.post(self.url(sid, 'advance/'), {'ticks': TOTAL - 5 * len(plan)}, format='json').data

    def test_same_seed_and_actions_give_same_state_and_events(self):
        plan = [('a', 1000), ('b', 2500), ('c', 0)]
        one, two = self.run_session(11, plan), self.run_session(11, plan)
        self.assertEqual(one['state'], two['state'])
        self.assertEqual(one['events'], two['events'])

    def test_api_matches_the_engine_run_directly(self):
        plan = [('a', 1000), ('b', 2500)]
        api = self.run_session(3, plan)
        world = StocksFlowsWorld.from_spec(SPEC, 3)
        for t in range(TOTAL):
            world.step({'spend': plan[t // 5][1]} if t % 5 == 0 and t // 5 < len(plan) else None)
        self.assertEqual(api['state'], world.state)
        self.assertEqual(api['events'], world.event_log)

    def test_other_seed_or_other_action_gives_other_state(self):
        base = self.run_session(11, [('a', 1000)])
        self.assertNotEqual(base['state'], self.run_session(12, [('a', 1000)])['state'])
        self.assertNotEqual(base['state'], self.run_session(11, [('a', 3000)])['state'])

    def test_state_does_not_depend_on_how_ticks_were_batched(self):
        a, b = self.create(seed=4), self.create(seed=4)
        self.c.post(self.url(a, 'advance/'), {'ticks': 10}, format='json')
        for _ in range(10):
            self.c.post(self.url(b, 'advance/'), {}, format='json')
        self.assertEqual(self.c.get(self.url(a)).data['state'], self.c.get(self.url(b)).data['state'])
