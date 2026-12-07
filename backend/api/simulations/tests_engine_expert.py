"""P04-S2-T07: expert policy for comparison."""
import json
from pathlib import Path

from django.test import SimpleTestCase

from api.simulations.engine.analysis import expert
from api.simulations.engine.core.world import WorldConfigError

FIXTURE = Path(__file__).parent / 'engine' / 'fixtures' / 'marketing_budget_v2.json'


def reference():
    return json.loads(FIXTURE.read_text())


class ExpertTests(SimpleTestCase):
    def test_expert_wins_at_least_80_percent_on_reference(self):
        res = expert.expert_win_rate(reference(), rollouts=20)
        self.assertGreaterEqual(res['win_rate'], 0.8)
        self.assertTrue(res['meets_bar'])

    def test_weak_expert_misses_the_bar(self):
        spec = reference()
        spec['balance']['expert'] = {'set_spend': 0}
        self.assertFalse(expert.expert_win_rate(spec, rollouts=5)['meets_bar'])

    def test_path_has_one_row_per_tick_and_repeats(self):
        a = expert.run_expert(reference(), 3)
        self.assertEqual(len(a['path']), reference()['definition']['ticks'])
        self.assertEqual(a, expert.run_expert(reference(), 3))
        self.assertIn('customers', a['final'])

    def test_bad_rollouts(self):
        for bad in (0, 1001, True, 1.5, None):
            with self.assertRaises(WorldConfigError, msg=repr(bad)):
                expert.expert_win_rate(reference(), rollouts=bad)
