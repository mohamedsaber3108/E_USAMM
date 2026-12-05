"""P04 T7: competency rules, Beta update, finish hook."""
import json
from pathlib import Path

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import SimpleTestCase, TestCase, override_settings
from rest_framework.test import APIClient

from api.simulations.engine.assessment import assess, competencies as C
from api.simulations.engine.assessment import rules
from api.simulations.engine.assessment.scoring import beta_update
from api.simulations.models import CompetencyEvidence, SimulationAssessment

SPEC = json.loads((Path(__file__).parent / 'engine' / 'fixtures' / 'marketing_budget_v2.json').read_text())
BASE = '/api/v1/simulations/sim/v2/sessions/'
INIT = {'set_spend': 500.0}


def D(i, tick, value=1000.0):
    return {'id': f'd{i}', 'tick': tick, 'action': 'set_spend', 'value': value}


def E(eid, tick):
    return {'id': eid, 'tick': tick, 'message': ''}


def states(n, cash=10000):
    return [{'cash': cash} for _ in range(n + 1)]


class UsedDataTests(SimpleTestCase):
    def test_fires_after_observation(self):
        out = rules.used_data_before_decision([D(1, 3)], [], states(10), INIT)
        self.assertEqual([(e['tick'], e['positive']) for e in out], [(3, True)])

    def test_does_not_fire_at_tick_zero(self):
        self.assertEqual(rules.used_data_before_decision([D(1, 0)], [], states(10), INIT), [])

    def test_edge_first_observed_tick_and_no_decisions(self):
        self.assertEqual(len(rules.used_data_before_decision([D(1, 1)], [], states(10), INIT)), 1)
        self.assertEqual(rules.used_data_before_decision([], [], states(10), INIT), [])

    def test_edge_decision_beyond_states_ignored(self):
        self.assertEqual(rules.used_data_before_decision([D(1, 11)], [], states(10), INIT), [])


class ShiftTests(SimpleTestCase):
    shock = [E('competitor_launch', 20)]

    def test_fires_on_change_in_window(self):
        out = rules.strategy_shift_after_shock([D(1, 22)], self.shock, states(30), INIT)
        self.assertEqual([(e['tick'], e['positive']) for e in out], [(22, True)])

    def test_against_when_no_change_and_window_closed(self):
        out = rules.strategy_shift_after_shock([], self.shock, states(30), INIT)
        self.assertEqual([(e['tick'], e['positive']) for e in out], [(20, False)])

    def test_no_verdict_while_window_open(self):
        self.assertEqual(rules.strategy_shift_after_shock([], self.shock, states(22), INIT), [])

    def test_same_value_is_not_a_shift(self):
        out = rules.strategy_shift_after_shock([D(1, 21, 500.0)], self.shock, states(30), INIT)
        self.assertFalse(out[0]['positive'])

    def test_edges_window_ends_and_late_change(self):
        self.assertTrue(rules.strategy_shift_after_shock([D(1, 25)], self.shock, states(30), INIT)[0]['positive'])
        self.assertFalse(rules.strategy_shift_after_shock([D(1, 26)], self.shock, states(30), INIT)[0]['positive'])

    def test_non_shock_event_ignored(self):
        self.assertEqual(rules.strategy_shift_after_shock([], [E('viral_mention', 5)], states(30), INIT), [])


class BurnTests(SimpleTestCase):
    def test_healthy_cash_is_for(self):
        out = rules.budget_burn_health([], [], states(10), INIT)
        self.assertEqual([(e['tick'], e['positive']) for e in out], [(10, True)])

    def test_low_cash_is_against_once_at_first_tick(self):
        st = [{'cash': 5000}, {'cash': 1999}, {'cash': 100}]
        out = rules.budget_burn_health([], [], st, INIT)
        self.assertEqual([(e['tick'], e['positive']) for e in out], [(1, False)])

    def test_edges(self):
        self.assertEqual(rules.budget_burn_health([], [], states(4), INIT), [])  # too short
        self.assertEqual(len(rules.budget_burn_health([], [], states(5), INIT)), 1)
        self.assertEqual(rules.budget_burn_health([], [], [{'cash': 2000}] * 6, INIT)[0]['positive'], True)
        self.assertEqual(rules.budget_burn_health([], [], [{'x': 1}] * 8, INIT), [])  # no cash var


class EarlyTests(SimpleTestCase):
    shock = [E('competitor_launch', 20)]

    def test_fires_within_one_tick(self):
        self.assertEqual(len(rules.early_detection([D(1, 21)], self.shock, states(30), INIT)), 1)

    def test_does_not_fire_when_slow_or_before(self):
        self.assertEqual(rules.early_detection([D(1, 23)], self.shock, states(30), INIT), [])
        self.assertEqual(rules.early_detection([D(1, 19)], self.shock, states(30), INIT), [])

    def test_edges_same_tick_and_no_shock(self):
        self.assertEqual(len(rules.early_detection([D(1, 20)], self.shock, states(30), INIT)), 1)
        self.assertEqual(rules.early_detection([D(1, 3)], [], states(30), INIT), [])


class ScoringTests(SimpleTestCase):
    def ev(self, positive, comp=C.ADAPTABILITY, w=1.0):
        return {'competency': comp, 'positive': positive, 'weight': w}

    def mean(self, evidence):
        return beta_update(evidence)[C.ADAPTABILITY]['mean']

    def test_prior_is_half(self):
        self.assertEqual(self.mean([]), 0.5)

    def test_monotone_more_good_never_lowers(self):
        base = [self.ev(True), self.ev(False), self.ev(False)]
        prev = self.mean(base)
        for k in range(1, 8):
            cur = self.mean(base + [self.ev(True)] * k)
            self.assertGreaterEqual(cur, prev)
            prev = cur

    def test_monotone_more_bad_never_raises(self):
        base = [self.ev(True)]
        prev = self.mean(base)
        for k in range(1, 8):
            cur = self.mean(base + [self.ev(False)] * k)
            self.assertLessEqual(cur, prev)
            prev = cur

    def test_other_competency_unaffected_and_bad_weight_skipped(self):
        out = beta_update([self.ev(True, C.FINANCIAL), self.ev(True, w=-1), self.ev(True, 'unknown')])
        self.assertEqual(out[C.ADAPTABILITY]['mean'], 0.5)
        self.assertGreater(out[C.FINANCIAL]['mean'], 0.5)

    def test_all_competencies_present(self):
        self.assertEqual(set(beta_update([])), set(C.COMPETENCIES))


class AssessReplayTests(SimpleTestCase):
    def test_same_inputs_same_result(self):
        log = [D(1, 2, 800.0), {'id': 'd2', 'tick': 21, 'action': 'set_spend', 'value': 300.0}]
        a = assess(SPEC, 7, 1, log, 30)
        b = assess(SPEC, 7, 1, log, 30)
        self.assertEqual(a, b)
        self.assertTrue(all('tick' in e for e in a['evidence']))

    def test_no_decisions_is_not_all_for(self):
        a = assess(SPEC, 7, 1, [], 30)
        self.assertFalse(any(e['rule'] == 'used_data_before_decision' for e in a['evidence']))


@override_settings(SIM_ENGINE_V2_ENABLED=True)
class FinishHookTests(TestCase):
    def setUp(self):
        cache.clear()
        self.user = get_user_model().objects.create_user(email='as@t.com', password='Str0ng-Test-Pass!42')
        self.c = APIClient()
        self.c.force_authenticate(self.user)

    def started(self):
        r = self.c.post(BASE, {'scenario': 'marketing_budget_v2', 'seed': 7}, format='json')
        sid = r.data['session_id']
        self.c.post(f'{BASE}{sid}/actions/', {'action_id': 'a1', 'action': 'set_spend', 'value': 900}, format='json')
        self.c.post(f'{BASE}{sid}/advance/', {'ticks': 3}, format='json')
        self.c.post(f'{BASE}{sid}/actions/', {'action_id': 'a2', 'action': 'set_spend', 'value': 700}, format='json')
        self.c.post(f'{BASE}{sid}/advance/', {'ticks': 27}, format='json')
        return sid

    def test_finish_writes_profile_with_tick_ids(self):
        sid = self.started()
        r = self.c.post(f'{BASE}{sid}/finish/', {}, format='json')
        self.assertEqual(r.status_code, 200, r.content)
        profile = r.data['assessment']
        self.assertEqual(set(profile['competencies']), set(C.COMPETENCIES))
        self.assertTrue(profile['evidence'])
        for e in profile['evidence']:
            self.assertIsInstance(e['tick'], int)
        self.assertEqual(SimulationAssessment.objects.filter(session_id=sid).count(), 1)

    def test_finish_twice_is_one_assessment(self):
        sid = self.started()
        r1 = self.c.post(f'{BASE}{sid}/finish/', {}, format='json')
        n = CompetencyEvidence.objects.count()
        r2 = self.c.post(f'{BASE}{sid}/finish/', {}, format='json')
        self.assertTrue(r2.data['replayed'])
        self.assertEqual(SimulationAssessment.objects.count(), 1)
        self.assertEqual(CompetencyEvidence.objects.count(), n)
        self.assertEqual(r1.data['assessment'], r2.data['assessment'])

    def test_other_user_cannot_finish(self):
        sid = self.started()
        oc = APIClient()
        oc.force_authenticate(get_user_model().objects.create_user(email='as2@t.com', password='Str0ng-Test-Pass!42'))
        self.assertEqual(oc.post(f'{BASE}{sid}/finish/', {}, format='json').status_code, 404)
        self.assertEqual(SimulationAssessment.objects.count(), 0)

    @override_settings(SIM_ENGINE_V2_ENABLED=False)
    def test_flag_off_is_404_and_writes_nothing(self):
        self.assertEqual(self.c.post(f'{BASE}1/finish/', {}, format='json').status_code, 404)
        self.assertEqual(SimulationAssessment.objects.count(), 0)
