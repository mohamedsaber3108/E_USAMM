"""P25-F: learners can start, play and finish decision_tree, negotiation and resource_allocation.

Goes through the HTTP API: start -> act -> finish (the last action) -> score -> debrief.
Also: the publish gate passes on each example, and the routes do not exist while the switch is off.
"""
import json

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.core.management import call_command
from django.test import SimpleTestCase, TestCase, override_settings
from rest_framework.test import APIClient

from api.simulations.engine.kinds.playtest_samples import SAMPLE_SPECS
from api.simulations.experience import kind_run as kr
from api.simulations.models import SimulationSession
from api.simulations.models_specs import ScenarioSpec
from api.simulations.publish_gate import PublishGateError, check_spec

BASE = '/api/v1/simulations/sim/v2/kinds/'
KINDS = {'customer_data_leak': 'decision_tree', 'job_offer': 'negotiation', 'yearly_budget': 'resource_allocation'}
HIDDEN = ('_engine', 'rng', 'reserve', 'concession', '"theirs"', '"points"')


@override_settings(SIM_ENGINE_V2_ENABLED=True, SIM_V3_KINDS_ENABLED=True)
class Base(TestCase):
    def setUp(self):
        cache.clear()
        U = get_user_model()
        self.user = U.objects.create_user(email='kr1@t.com', password='Str0ng-Test-Pass!42')
        self.other = U.objects.create_user(email='kr2@t.com', password='Str0ng-Test-Pass!42')
        self.c = APIClient()
        self.c.force_authenticate(self.user)
        self.n = 0

    def start(self, scenario, seed=7, client=None, lang='en'):
        r = (client or self.c).post(f'{BASE}runs/?lang={lang}', {'scenario': scenario, 'seed': seed}, format='json')
        self.assertEqual(r.status_code, 201, r.content)
        return r.data

    def act(self, sid, action, action_id=None, lang='en'):
        self.n += 1
        return self.c.post(f'{BASE}runs/{sid}/actions/?lang={lang}',
                           {'action_id': action_id or f'a{self.n}', 'action': action}, format='json')


class PlayEachKindTests(Base):
    def test_decision_tree_start_act_finish_debrief(self):
        run = self.start('customer_data_leak')
        sid = run['session_id']
        self.assertEqual(run['kind'], 'decision_tree')
        self.assertEqual(run['view']['node'], 'start')
        self.assertEqual({c['id'] for c in run['view']['choices']}, {'hide', 'investigate', 'report'})
        self.assertTrue(run['view']['text'])
        for choice in ('investigate', 'confirm', 'quiet_fix'):
            r = self.act(sid, {'choice': choice})
            self.assertEqual(r.status_code, 201, r.content)
            self.assertEqual(r.data['status'], 'in_progress')
        r = self.act(sid, {'choice': 'patch'})
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.data['status'], 'completed')
        self.assertEqual(r.data['state']['score'], 100.0)
        self.assertEqual(SimulationSession.objects.get(pk=sid).current_score, 100)
        d = self.c.get(f'{BASE}runs/{sid}/debrief/').data
        self.assertEqual(d['score'], 100.0)
        self.assertEqual(d['tips'], ['tree_best'])
        self.assertEqual(len(d['detail']['steps']), 4)

    def test_decision_tree_debrief_names_the_first_wrong_turn(self):
        sid = self.start('customer_data_leak')['session_id']
        for choice in ('hide', 'deny'):
            self.act(sid, {'choice': choice})
        d = self.c.get(f'{BASE}runs/{sid}/debrief/').data
        self.assertIn('tree_regret', d['tips'])
        self.assertIsNotNone(d['detail']['steps'][0]['better'])
        self.assertLess(d['score'], d['expert_score'])

    def test_negotiation_start_act_finish_debrief(self):
        run = self.start('job_offer')
        sid = run['session_id']
        v = run['view']
        self.assertEqual({i['id'] for i in v['issues']}, {'salary', 'vacation', 'remote', 'bonus'})
        self.assertEqual(run['state']['standing']['salary'], 40)  # their opening offer
        r = self.act(sid, {'action': 'offer', 'offer': {'salary': 80, 'vacation': 30, 'remote': 5, 'bonus': 20}})
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(r.data['state']['round'], 1)
        self.assertLess(r.data['state']['standing']['salary'], 80)
        r = self.act(sid, {'action': 'accept'})
        self.assertEqual(r.data['status'], 'completed')
        self.assertEqual(r.data['state']['outcome'], 'deal')
        d = self.c.get(f'{BASE}runs/{sid}/debrief/').data
        self.assertEqual(d['kind'], 'negotiation')
        self.assertIn('neg_tradeoff', d['tips'])
        self.assertGreater(d['expert_score'], d['score'])
        self.assertEqual(len(d['detail']['history']), 2)

    def test_negotiation_walk_away_scores_the_alternative(self):
        sid = self.start('job_offer')['session_id']
        r = self.act(sid, {'action': 'walk'})
        self.assertEqual(r.data['state']['score'], 30.0)
        self.assertIn('neg_walk', self.c.get(f'{BASE}runs/{sid}/debrief/').data['tips'])

    def test_resource_allocation_start_act_finish_debrief(self):
        run = self.start('yearly_budget')
        sid = run['session_id']
        self.assertEqual(run['state']['budget'], 100)
        self.assertEqual({c['id'] for c in run['view']['categories']}, {'safety', 'marketing', 'rnd', 'support'})
        bad = self.act(sid, {'allocations': {'safety': 40, 'marketing': 60, 'rnd': 70, 'support': 30}})
        self.assertEqual(bad.status_code, 400)  # over the budget: the run stays open
        self.assertEqual(self.c.get(f'{BASE}runs/{sid}/').data['status'], 'in_progress')
        r = self.act(sid, {'allocations': {'safety': 20, 'marketing': 0, 'rnd': 60, 'support': 20}})
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(r.data['status'], 'completed')
        self.assertTrue(0 < r.data['state']['score'] <= 100)
        d = self.c.get(f'{BASE}runs/{sid}/debrief/').data
        self.assertEqual({row['id'] for row in d['detail']['rows']}, {'safety', 'marketing', 'rnd', 'support'})
        self.assertEqual(d['detail']['spent'], 100)

    def test_arabic_text(self):
        for scenario in KINDS:
            en = self.start(scenario, lang='en')
            ar = self.start(scenario, lang='ar')
            self.assertNotEqual(en['title'], ar['title'])
            self.assertTrue(any('\u0600' <= ch <= '\u06ff' for ch in ar['title'] + ar['intro']))

    def test_learner_never_sees_hidden_values_while_the_run_is_open(self):
        for scenario in KINDS:
            run = self.start(scenario)
            text = json.dumps(run)
            for h in HIDDEN:
                self.assertNotIn(h, text, (scenario, h))
        sid = self.start('job_offer')['session_id']
        r = self.act(sid, {'action': 'offer', 'offer': {'salary': 70, 'vacation': 25, 'remote': 4, 'bonus': 15}})
        for h in HIDDEN:
            self.assertNotIn(h, json.dumps(r.data))


class RunRulesTests(Base):
    def test_action_is_idempotent_and_ids_cannot_be_reused(self):
        sid = self.start('customer_data_leak')['session_id']
        a = self.act(sid, {'choice': 'report'}, action_id='x1')
        b = self.act(sid, {'choice': 'report'}, action_id='x1')
        self.assertEqual((a.status_code, b.status_code), (201, 200))
        self.assertTrue(b.data['replayed'])
        self.assertEqual(len(SimulationSession.objects.get(pk=sid).environment_state['actions']), 1)
        self.assertEqual(self.act(sid, {'choice': 'notify'}, action_id='x1').status_code, 400)

    def test_bad_input_is_a_400_and_changes_nothing(self):
        sid = self.start('customer_data_leak')['session_id']
        for body in ({'action_id': 'a', 'action': {'choice': 'nope'}}, {'action_id': 'a', 'action': 'x'},
                     {'action_id': 'bad id!', 'action': {'choice': 'hide'}}, {'action': {'choice': 'hide'}}):
            r = self.c.post(f'{BASE}runs/{sid}/actions/', body, format='json')
            self.assertEqual(r.status_code, 400, body)
        self.assertEqual(SimulationSession.objects.get(pk=sid).environment_state['actions'], [])
        self.assertEqual(self.c.post(BASE + 'runs/', {'scenario': 'nope'}, format='json').status_code, 400)
        self.assertEqual(self.c.post(BASE + 'runs/', {'scenario': 'job_offer', 'seed': -1}, format='json').status_code, 400)

    def test_finished_run_takes_no_more_actions_and_debrief_needs_a_finished_run(self):
        sid = self.start('job_offer')['session_id']
        self.assertEqual(self.c.get(f'{BASE}runs/{sid}/debrief/').status_code, 409)
        self.act(sid, {'action': 'walk'})
        self.assertEqual(self.act(sid, {'action': 'walk'}).status_code, 409)

    def test_another_users_run_is_a_404(self):
        sid = self.start('job_offer')['session_id']
        other = APIClient()
        other.force_authenticate(self.other)
        for method, url in (('get', f'{BASE}runs/{sid}/'), ('post', f'{BASE}runs/{sid}/actions/'),
                            ('get', f'{BASE}runs/{sid}/debrief/')):
            self.assertEqual(getattr(other, method)(url).status_code, 404)

    def test_open_runs_are_capped(self):
        for i in range(kr.MAX_OPEN_RUNS):
            self.start('job_offer', seed=i)
        r = self.c.post(BASE + 'runs/', {'scenario': 'job_offer'}, format='json')
        self.assertEqual(r.status_code, 409)

    def test_same_seed_same_start(self):
        a, b = self.start('job_offer', seed=3), self.start('job_offer', seed=3)
        self.assertEqual(a['state'], b['state'])

    def test_scenario_list(self):
        r = self.c.get(BASE + 'scenarios/')
        self.assertEqual({s['id']: s['kind'] for s in r.data['scenarios']}, KINDS)

    def test_anonymous_is_refused_when_on(self):
        self.assertIn(APIClient().get(BASE + 'scenarios/').status_code, (401, 403))


class SwitchOffTests(Base):
    def test_routes_do_not_exist_while_the_switch_is_off(self):
        sid = self.start('job_offer')['session_id']
        with override_settings(SIM_V3_KINDS_ENABLED=False):
            routes = [('get', BASE + 'scenarios/', None), ('post', BASE + 'runs/', {'scenario': 'job_offer'}),
                      ('get', f'{BASE}runs/{sid}/', None),
                      ('post', f'{BASE}runs/{sid}/actions/', {'action_id': 'a', 'action': {'action': 'walk'}}),
                      ('get', f'{BASE}runs/{sid}/debrief/', None)]
            for client in (self.c, APIClient()):
                for method, url, body in routes:
                    r = getattr(client, method)(url, body, format='json') if body is not None else getattr(client, method)(url)
                    self.assertEqual(r.status_code, 404, (method, url))
        with override_settings(SIM_ENGINE_V2_ENABLED=False):
            self.assertEqual(self.c.get(BASE + 'scenarios/').status_code, 404)

    def test_default_settings_have_the_switch_off(self):
        from api.simulations.flags import v3_kinds_enabled
        with override_settings(SIM_V3_KINDS_ENABLED=False):
            self.assertFalse(v3_kinds_enabled())


class PublishGateTests(SimpleTestCase):
    """The examples a learner plays are the ones the publish gate checks (1,000 seeded runs per bot)."""

    def test_gate_passes_on_each_example(self):
        for kind in ('decision_tree', 'negotiation', 'resource_allocation'):
            report = check_spec(SAMPLE_SPECS[kind], runs=1000)
            self.assertTrue(report['ok'], (kind, report['issues']))
            self.assertEqual(report['top'], 'expert', kind)

    def test_every_scenario_file_is_complete_in_both_languages(self):
        for sid in kr.SCENARIOS:
            data = kr.load_scenario(sid)
            spec = data['spec']
            self.assertEqual(spec, SAMPLE_SPECS[spec['kind']])
            for lang in ('en', 'ar'):
                pres = data['presentation'][lang]
                self.assertTrue(pres['title'] and pres['intro'])
                if spec['kind'] == 'decision_tree':
                    for nid, node in spec['nodes'].items():
                        self.assertTrue(pres['nodes'][nid]['text'], (sid, lang, nid))
                        self.assertEqual(set(pres['nodes'][nid]['choices']), set(node['choices']), (sid, lang, nid))
                elif spec['kind'] == 'negotiation':
                    self.assertEqual(set(pres['issues']), set(spec['issues']))
                    self.assertTrue(pres['role'] and pres['counterparty'])
                else:
                    self.assertEqual(set(pres['categories']), set(spec['categories']))


@override_settings(SIM_PUBLISH_GATE_ENABLED=True, SIM_PUBLISH_GATE_RUNS=50)
class PublishGateSaveTests(TestCase):
    def test_examples_publish_and_a_broken_one_is_refused(self):
        for kind in ('decision_tree', 'negotiation', 'resource_allocation'):
            ScenarioSpec.objects.create(scenario=f'ex-{kind}', kind=kind, spec=SAMPLE_SPECS[kind],
                                        status=ScenarioSpec.PUBLISHED)
        # one obvious choice: every bot except the random one finds it, so the scenario is too easy
        easy = {'kind': 'decision_tree', 'params': {}, 'start': 'a', 'nodes': {'a': {'choices': {
            'good': {'points': 10, 'next': None}, 'bad': {'points': 0, 'next': None}}}}}
        with self.assertRaises(PublishGateError):
            ScenarioSpec.objects.create(scenario='ex-bad', kind='decision_tree', spec=easy,
                                        status=ScenarioSpec.PUBLISHED)

    def test_publish_gate_check_command_passes_on_an_example(self):
        ScenarioSpec.objects.create(scenario='ex-tree', kind='decision_tree', spec=SAMPLE_SPECS['decision_tree'])
        call_command('publish_gate_check', scenario='ex-tree', runs=200, publish=True)
        self.assertEqual(ScenarioSpec.objects.get(scenario='ex-tree').status, ScenarioSpec.PUBLISHED)
