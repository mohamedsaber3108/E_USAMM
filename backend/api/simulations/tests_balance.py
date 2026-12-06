"""P04 T9: balance analysis and the rq job. Rollouts run in-process, few of them, no Redis."""
import copy
import json
from unittest import mock

from django.test import SimpleTestCase, TestCase

from api.simulations.engine.actions.levers import ActionError
from api.simulations.engine.analysis import balance
from api.simulations.engine.core.world import WorldConfigError
from api.simulations.models import SimulationTemplate
from api.simulations.views_v2 import FIXTURES
from tasks import sim_balance_tasks

N = 12  # small rollout count for tests; the job default is 500


def reference():
    return json.loads((FIXTURES / 'marketing_budget_v2.json').read_text())


class AnalyseTests(SimpleTestCase):
    def test_passive_cannot_win_on_reference(self):
        report = balance.analyse(reference(), rollouts=N)
        self.assertEqual(report['policies']['passive']['win_rate'], 0.0)
        self.assertEqual(report['policies']['expert']['win_rate'], 1.0)
        self.assertTrue(report['gate']['passed'])
        self.assertEqual(set(report['policies']), {'random', 'greedy', 'passive', 'expert'})
        for p in report['policies'].values():
            self.assertEqual(p['rollouts'], N)

    def test_deterministic_for_fixed_seed(self):
        a = balance.analyse(reference(), rollouts=N, base_seed=7)
        b = balance.analyse(reference(), rollouts=N, base_seed=7)
        self.assertEqual(a, b)
        json.dumps(a)  # JSON-safe

    def test_one_rollout_is_repeatable_per_policy(self):
        for policy in balance.POLICIES:
            self.assertEqual(balance.rollout(reference(), policy, 5), balance.rollout(reference(), policy, 5))

    def test_gate_fails_when_passive_can_win(self):
        spec = reference()
        spec['balance']['win'] = [{'var': 'customers', 'op': '>=', 'value': 0}]
        report = balance.analyse(spec, rollouts=3)
        self.assertFalse(report['gate']['checks']['passive_cannot_win'])
        self.assertFalse(report['gate']['passed'])

    def test_gate_fails_when_expert_is_too_weak(self):
        spec = reference()
        spec['balance']['expert'] = {'set_spend': 0}
        report = balance.analyse(spec, rollouts=3)
        self.assertFalse(report['gate']['checks']['expert_can_win'])
        self.assertFalse(report['gate']['passed'])

    def test_bad_rollout_counts(self):
        for bad in (0, -1, 5001, True, 2.5, '10', None):
            with self.assertRaises(WorldConfigError, msg=repr(bad)):
                balance.analyse(reference(), rollouts=bad)
        self.assertEqual(balance.analyse(reference(), rollouts=1)['rollouts'], 1)

    def test_bad_balance_blocks(self):
        spec = reference()
        del spec['balance']
        with self.assertRaises(WorldConfigError):
            balance.analyse(spec, rollouts=1)
        for mutate in (
            lambda b: b.update(win=[]),
            lambda b: b.update(win=[{'var': 'nope', 'op': '>=', 'value': 1}]),
            lambda b: b.update(win=[{'var': 'cash', 'op': '==', 'value': 1}]),
            lambda b: b.update(win=[{'var': 'cash', 'op': '>=', 'value': True}]),
            lambda b: b.update(expert={}),
        ):
            spec = copy.deepcopy(reference())
            mutate(spec['balance'])
            with self.assertRaises(WorldConfigError):
                balance.analyse(spec, rollouts=1)
        spec = reference()
        spec['balance']['expert'] = {'set_spend': 999999}  # outside the lever range
        with self.assertRaises(ActionError):
            balance.analyse(spec, rollouts=1)
        spec['balance']['expert'] = {'no_such_lever': 1}
        with self.assertRaises(ActionError):
            balance.analyse(spec, rollouts=1)


class JobTests(TestCase):
    def make_template(self, slug='v2-marketing-budget-v2', engine_version=2):
        return SimulationTemplate.objects.create(
            slug=slug, title='Marketing budget', description='x',
            engine_version=engine_version, is_active=False)

    def test_job_stores_report_and_stays_draft(self):
        t = self.make_template()
        result = sim_balance_tasks.run_balance_job(t.pk, rollouts=N)
        self.assertEqual(result, {'ok': True, 'passed': True})
        t.refresh_from_db()
        stored = t.scenario_context['balance']
        self.assertEqual(stored['status'], 'done')
        self.assertTrue(stored['gate']['passed'])
        self.assertEqual(stored['report']['policies']['passive']['win_rate'], 0.0)
        self.assertFalse(t.is_active)  # the job never publishes

    def test_job_keeps_other_context_keys(self):
        t = self.make_template()
        t.scenario_context = {'en': 'hello'}
        t.save()
        sim_balance_tasks.run_balance_job(t.pk, rollouts=2)
        t.refresh_from_db()
        self.assertEqual(t.scenario_context['en'], 'hello')
        self.assertIn('balance', t.scenario_context)

    def test_job_is_deterministic(self):
        t = self.make_template()
        sim_balance_tasks.run_balance_job(t.pk, rollouts=4, base_seed=3)
        t.refresh_from_db()
        first = t.scenario_context['balance']['report']
        sim_balance_tasks.run_balance_job(t.pk, rollouts=4, base_seed=3)
        t.refresh_from_db()
        self.assertEqual(first, t.scenario_context['balance']['report'])

    def test_failure_leaves_draft_and_records_it(self):
        t = self.make_template()
        with mock.patch('api.simulations.engine.analysis.balance.analyse', side_effect=RuntimeError('boom secret')):
            result = sim_balance_tasks.run_balance_job(t.pk, rollouts=N)
        self.assertEqual(result, {'ok': False, 'error': 'RuntimeError'})
        t.refresh_from_db()
        stored = t.scenario_context['balance']
        self.assertEqual(stored['status'], 'failed')
        self.assertFalse(stored['gate']['passed'])
        self.assertNotIn('secret', json.dumps(stored))  # class name only
        self.assertFalse(t.is_active)

    def test_unknown_scenario_fails_cleanly(self):
        t = self.make_template(slug='v2-not-a-scenario')
        self.assertFalse(sim_balance_tasks.run_balance_job(t.pk, rollouts=2)['ok'])
        t.refresh_from_db()
        self.assertEqual(t.scenario_context['balance']['status'], 'failed')
        self.assertFalse(t.is_active)

    def test_bad_rollouts_fail_cleanly(self):
        t = self.make_template()
        self.assertFalse(sim_balance_tasks.run_balance_job(t.pk, rollouts=0)['ok'])
        t.refresh_from_db()
        self.assertEqual(t.scenario_context['balance']['status'], 'failed')

    def test_legacy_template_is_not_touched(self):
        t = self.make_template(slug='legacy-one', engine_version=1)
        self.assertFalse(sim_balance_tasks.run_balance_job(t.pk, rollouts=2)['ok'])
        t.refresh_from_db()
        self.assertNotIn('balance', t.scenario_context)

    def test_missing_template_does_not_raise(self):
        self.assertFalse(sim_balance_tasks.run_balance_job(999999, rollouts=2)['ok'])

    def test_enqueue_uses_default_queue(self):
        with mock.patch('django_rq.get_queue') as get_queue:
            sim_balance_tasks.enqueue_balance_job(5, rollouts=7)
        get_queue.assert_called_once_with('default')
        args = get_queue.return_value.enqueue.call_args
        self.assertEqual(args.args, (sim_balance_tasks.run_balance_job, 5, 7, 1000))
