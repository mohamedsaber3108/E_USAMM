import copy
import json
import math
from pathlib import Path

from django.test import SimpleTestCase

from api.simulations.engine.core.world import WorldConfigError
from api.simulations.engine.kinds.stocks_flows import (
    StocksFlowsWorld, interpolate, validate_sections,
)
from api.simulations.engine.schema.definition_v2 import validate_definition

FIXTURE = Path(__file__).parent / 'engine' / 'fixtures' / 'marketing_budget_v2.json'


def make(vars_, sections, equations=None, noise=None, seed=1):
    d = {'schema_version': 2, 'vars': vars_}
    if equations:
        d['equations'] = equations
    if noise:
        d['noise'] = noise
    return StocksFlowsWorld(d, sections, seed)


class FlowTests(SimpleTestCase):
    def test_flow_moves_known_amounts(self):
        w = make({'a': 100, 'b': 0}, {'flows': {'f': {'from': 'a', 'to': 'b', 'rate': 'a * 0.1'}}})
        self.assertEqual(w.step(), {'a': 90.0, 'b': 10.0})
        s = w.step()
        self.assertAlmostEqual(s['a'], 81.0)
        self.assertAlmostEqual(s['b'], 19.0)
        self.assertAlmostEqual(s['a'] + s['b'], 100.0)  # conserved

    def test_source_only_and_sink_only_flows(self):
        w = make({'a': 10, 'b': 10}, {'flows': {
            'in': {'to': 'a', 'rate': '5'}, 'out': {'from': 'b', 'rate': '3'}}})
        self.assertEqual(w.step(), {'a': 15.0, 'b': 7.0})

    def test_negative_rate_moves_nothing(self):
        w = make({'a': 10, 'b': 0}, {'flows': {'f': {'from': 'a', 'to': 'b', 'rate': '0 - 5'}}})
        self.assertEqual(w.step(), {'a': 10.0, 'b': 0.0})

    def test_clamp_stops_stock_going_negative(self):
        w = make({'a': 10, 'b': 0}, {
            'flows': {'f': {'from': 'a', 'to': 'b', 'rate': '1000'}},
            'clamps': {'a': {'min': 0}, 'b': {'max': 500}}})
        self.assertEqual(w.step(), {'a': 0.0, 'b': 500.0})

    def test_clamp_with_equal_min_max_and_start_value(self):
        w = make({'a': 99}, {'clamps': {'a': {'min': 5, 'max': 5}}})
        self.assertEqual(w.state['a'], 5.0)  # start value is clamped too
        self.assertEqual(w.step()['a'], 5.0)

    def test_failing_flow_is_skipped(self):
        w = make({'a': 10, 'b': 0}, {'flows': {'f': {'from': 'a', 'to': 'b', 'rate': '2 ** 100'}}})
        self.assertEqual(w.step(), {'a': 10.0, 'b': 0.0})  # ExprError: exponent too large


class DelayTests(SimpleTestCase):
    def test_delay1_known_values(self):
        w = make({'x': 0}, {'delays': {'x': {'input': '10', 'tau': 4}}})
        self.assertAlmostEqual(w.step()['x'], 2.5)
        self.assertAlmostEqual(w.step()['x'], 4.375)
        self.assertAlmostEqual(w.step()['x'], 5.78125)

    def test_tau_one_jumps_at_once(self):
        w = make({'x': 0}, {'delays': {'x': {'input': '10', 'tau': 1}}})
        self.assertEqual(w.step()['x'], 10.0)

    def test_delay_converges_to_input(self):
        w = make({'x': 0}, {'delays': {'x': {'input': '10', 'tau': 3}}})
        for _ in range(60):
            w.step()
        self.assertAlmostEqual(w.state['x'], 10.0, places=3)

    def test_delay_reads_start_of_tick_input(self):
        w = make({'x': 0, 'y': 4}, {'delays': {'x': {'input': 'y', 'tau': 2}}}, equations={'y': 'y + 100'})
        self.assertEqual(w.step()['x'], 2.0)  # y was 4 at the start, not 104


class LookupTests(SimpleTestCase):
    PTS = [[0, 0], [10, 100], [20, 100], [30, 0]]

    def test_interpolate_values_and_edges(self):
        cases = {-5: 0, 0: 0, 5: 50, 10: 100, 15: 100, 20: 100, 25: 50, 30: 0, 99: 0}
        for x, y in cases.items():
            self.assertAlmostEqual(interpolate(self.PTS, x), y, msg=f'x={x}')

    def test_interpolate_two_points_and_negative_x(self):
        self.assertAlmostEqual(interpolate([[-10, 0], [10, 1]], 0), 0.5)
        self.assertEqual(interpolate([[0, 3], [1, 3]], 0.5), 3.0)

    def test_lookup_in_world_is_used_in_same_tick(self):
        w = make({'x': 5, 'y': 0, 'z': 0}, {
            'lookups': {'y': {'input': 'x', 'points': self.PTS}}}, equations={'z': 'y + 1'})
        s = w.step()
        self.assertEqual((s['y'], s['z']), (50.0, 51.0))

    def test_lookup_of_action_value(self):
        w = make({'spend': 0, 'eff': 0}, {'lookups': {'eff': {'input': 'spend', 'points': [[0, 0], [100, 1]]}}})
        self.assertAlmostEqual(w.step({'spend': 25})['eff'], 0.25)
        self.assertAlmostEqual(w.step({'spend': 1e9})['eff'], 1.0)


class EventTests(SimpleTestCase):
    def test_anchor_fires_once_on_its_tick(self):
        w = make({'a': 0}, {'events': {'e': {'at_tick': 3, 'effects': {'a': 7}, 'message': 'hi'}}})
        seen = [w.step()['a'] for _ in range(5)]
        self.assertEqual(seen, [0, 0, 7, 7, 7])
        self.assertEqual(w.event_log, [{'id': 'e', 'tick': 3, 'message': 'hi'}])

    def test_anchor_first_and_last_tick(self):
        w = make({'a': 0}, {'events': {
            'first': {'at_tick': 1, 'effects': {'a': 1}}, 'last': {'at_tick': 5, 'effects': {'a': 10}}}})
        for _ in range(5):
            w.step()
        self.assertEqual([(e['id'], e['tick']) for e in w.event_log], [('first', 1), ('last', 5)])

    def test_state_trigger_fires_once_when_condition_first_true(self):
        w = make({'a': 100}, {
            'flows': {'f': {'from': 'a', 'rate': '30'}},
            'events': {'low': {'when': 'a < 50', 'effects': {'a': 1000}}}})
        w.step()  # 70
        w.step()  # 40 -> fires, +1000
        self.assertEqual(w.state['a'], 1040.0)
        self.assertEqual([e['tick'] for e in w.event_log], [2])
        w.step()  # 1010, still no second firing
        self.assertEqual(len(w.event_log), 1)

    def test_state_trigger_boundary_is_strict(self):
        w = make({'a': 50}, {'events': {'e': {'when': 'a < 50', 'effects': {'a': 1}}}})
        w.step()
        self.assertEqual(w.event_log, [])

    def test_repeating_trigger_fires_every_tick(self):
        w = make({'a': 0}, {'events': {'e': {'when': 'a >= 0', 'once': False, 'effects': {'a': 1}}}})
        for _ in range(4):
            w.step()
        self.assertEqual(w.state['a'], 4.0)

    def test_anchor_and_trigger_both_needed(self):
        w = make({'a': 0}, {'events': {'e': {'at_tick': 2, 'when': 'a > 100', 'effects': {'a': 1}}}})
        for _ in range(3):
            w.step()
        self.assertEqual(w.event_log, [])

    def test_event_effect_is_clamped(self):
        w = make({'a': 0}, {'clamps': {'a': {'max': 5}}, 'events': {'e': {'at_tick': 1, 'effects': {'a': 99}}}})
        self.assertEqual(w.step()['a'], 5.0)

    def test_probability_bounds(self):
        never = make({'a': 0}, {'events': {'e': {'probability': 0, 'once': False, 'effects': {'a': 1}}}})
        always = make({'a': 0}, {'events': {'e': {'probability': 1, 'once': False, 'effects': {'a': 1}}}})
        near = make({'a': 0}, {'events': {'e': {'probability': 0.999999, 'once': False, 'effects': {'a': 1}}}})
        for _ in range(20):
            never.step(), always.step(), near.step()
        self.assertEqual((never.state['a'], always.state['a'], near.state['a']), (0.0, 20.0, 20.0))

    def _prob_log(self, seed, n=60):
        w = make({'a': 0}, {'events': {'e': {'probability': 0.3, 'once': False, 'effects': {'a': 1}}}}, seed=seed)
        for _ in range(n):
            w.step()
        return [e['tick'] for e in w.event_log]

    def test_probability_same_seed_same_events(self):
        self.assertEqual(self._prob_log(7), self._prob_log(7))
        self.assertTrue(0 < len(self._prob_log(7)) < 60)

    def test_probability_different_seed_differs(self):
        self.assertNotEqual(self._prob_log(7), self._prob_log(8))

    def test_probability_draws_do_not_depend_on_state(self):
        # Same seed. Event 'p' is blocked by its state trigger in one world and open in
        # the other. Event 'q' (drawn after 'p') must still fire on the same ticks.
        def log_q(a_start):
            w = make({'a': a_start, 'b': 0}, {'events': {
                'p': {'when': 'a > 50', 'probability': 0.5, 'once': False, 'effects': {'b': 1}},
                'q': {'probability': 0.3, 'once': False, 'effects': {'b': 1}}}}, seed=3)
            for _ in range(40):
                w.step()
            return [e['tick'] for e in w.event_log if e['id'] == 'q'], [e['tick'] for e in w.event_log if e['id'] == 'p']
        q_blocked, p_blocked = log_q(0)
        q_open, p_open = log_q(100)
        self.assertEqual(p_blocked, [])
        self.assertTrue(p_open)
        self.assertEqual(q_blocked, q_open)


class ValidationTests(SimpleTestCase):
    V = {'schema_version': 2, 'vars': {'a': 1, 'b': 2}, 'equations': {'b': 'a'}}

    def errs(self, sections):
        return validate_sections(self.V, sections)

    def test_good_sections(self):
        self.assertEqual(self.errs({'flows': {'f': {'from': 'a', 'rate': '1'}}}), [])

    def test_rejects_bad_input(self):
        bad = [
            {'nope': {}},
            {'flows': {'f': {'rate': '1'}}},  # no end
            {'flows': {'f': {'from': 'zz', 'rate': '1'}}},
            {'flows': {'f': {'from': 'a', 'rate': 'a.b'}}},
            {'flows': {'f': {'to': 'b', 'rate': '1'}}},  # b already set by an equation
            {'delays': {'a': {'input': '1', 'tau': 0.99}}},
            {'delays': {'a': {'input': '1', 'tau': True}}},
            {'delays': {'zz': {'input': '1', 'tau': 2}}},
            {'lookups': {'a': {'input': 'b', 'points': [[0, 0]]}}},
            {'lookups': {'a': {'input': 'b', 'points': [[0, 0], [0, 1]]}}},
            {'lookups': {'a': {'input': 'b', 'points': [[0, 0], [1, float('nan')]]}}},
            {'clamps': {'a': {'min': 5, 'max': 1}}},
            {'clamps': {'a': {}}},
            {'events': {'e': {'effects': {'a': 1}}}},  # no condition
            {'events': {'e': {'at_tick': 0, 'effects': {'a': 1}}}},
            {'events': {'e': {'probability': 1.0001, 'effects': {'a': 1}}}},
            {'events': {'e': {'probability': -0.1, 'effects': {'a': 1}}}},
            {'events': {'e': {'at_tick': 1, 'effects': {'zz': 1}}}},
            {'events': {'e': {'at_tick': 1, 'effects': {}}}},
            {'events': {'e': {'when': 'zz > 1', 'effects': {'a': 1}}}},
            'not a dict',
        ]
        for s in bad:
            self.assertTrue(self.errs(s), msg=str(s))

    def test_tau_one_and_probability_edges_accepted(self):
        self.assertEqual(self.errs({'delays': {'a': {'input': '1', 'tau': 1}}}), [])
        self.assertEqual(self.errs({'events': {'e': {'probability': 0, 'effects': {'a': 1}},
                                                 'f': {'probability': 1, 'effects': {'a': 1}}}}), [])

    def test_world_refuses_bad_config(self):
        with self.assertRaises(WorldConfigError):
            make({'a': 1}, {'flows': {'f': {'from': 'zz', 'rate': '1'}}})

    def test_from_spec_needs_kind(self):
        with self.assertRaises(WorldConfigError):
            StocksFlowsWorld.from_spec({'definition': self.V}, 1)


class MarketingBudgetFixtureTests(SimpleTestCase):
    def setUp(self):
        self.spec = json.loads(FIXTURE.read_text())

    def run_n(self, seed, n=30, actions=None):
        w = StocksFlowsWorld.from_spec(copy.deepcopy(self.spec), seed)
        states = [w.step(actions) for _ in range(n)]
        return w, states

    def test_passes_v2_validator_and_sections(self):
        self.assertEqual(validate_definition(self.spec['definition']), [])
        self.assertEqual(validate_sections(self.spec['definition'], self.spec['sections']), [])
        self.assertEqual(self.spec['definition']['ticks'], 30)

    def test_runs_30_ticks_deterministically(self):
        w1, s1 = self.run_n(11)
        w2, s2 = self.run_n(11)
        self.assertEqual(s1, s2)
        self.assertEqual(w1.event_log, w2.event_log)
        self.assertEqual(w1.tick, 30)

    def test_different_seed_differs(self):
        self.assertNotEqual(self.run_n(11)[1], self.run_n(12)[1])

    def test_values_stay_finite_and_in_range(self):
        for spend in (0, 500, 5000):
            _, states = self.run_n(5, actions={'spend': spend})
            for s in states:
                self.assertTrue(all(math.isfinite(v) for v in s.values()))
                self.assertTrue(0.0 <= s['awareness'] <= 1.0)
                self.assertGreaterEqual(s['customers'], 0.0)
                self.assertGreaterEqual(s['prospects'], 0.0)

    def test_competitor_anchor_fires_at_tick_20(self):
        w, _ = self.run_n(5)
        self.assertIn(('competitor_launch', 20), [(e['id'], e['tick']) for e in w.event_log])

    def test_passive_zero_spend_is_worse_than_moderate_spend(self):
        _, none = self.run_n(5, actions={'spend': 0})
        _, some = self.run_n(5, actions={'spend': 1000})
        self.assertLess(none[-1]['awareness'], some[-1]['awareness'])
        self.assertLess(none[-1]['customers'], some[-1]['customers'])

    def test_first_tick_known_values(self):
        w, states = self.run_n(5, n=1)
        s = states[0]
        # spend 500 -> table gives 0.6; awareness moves 1/4 of the way to 0.1 + 0.6 * 0.6
        self.assertAlmostEqual(s['spend_eff'], 0.6)
        self.assertAlmostEqual(s['awareness'], 0.1 + (0.46 - 0.1) / 4)
        # cash: +100*20 revenue, -500 spend, -800 fixed
        self.assertAlmostEqual(s['cash'], 10000 + 2000 - 500 - 800)
