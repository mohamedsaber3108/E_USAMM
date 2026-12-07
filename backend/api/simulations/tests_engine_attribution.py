"""P04-S2-T06: decision attribution by re-run."""
import json
from pathlib import Path

from django.test import SimpleTestCase

from api.simulations.engine.analysis import attribution
from api.simulations.engine.core.world import WorldConfigError

FIXTURE = Path(__file__).parent / 'engine' / 'fixtures' / 'marketing_budget_v2.json'


def reference():
    return json.loads(FIXTURE.read_text())


class AttributionTests(SimpleTestCase):
    def test_effect_per_decision_on_fixture(self):
        decisions = [{'tick': 0, 'actions': {'spend': 1500}},
                     {'tick': 10, 'actions': {'spend': 0}}]
        out = attribution.attribute(reference(), 5, decisions, ['customers'])
        self.assertEqual(len(out['effects']), 2)
        first, second = out['effects']
        self.assertGreater(first['effect']['customers'], 0)  # spending beats the default 500
        self.assertLess(second['effect']['customers'], 0)    # cutting spend later costs customers
        self.assertEqual(out['effects'][0]['tick'], 0)

    def test_repeatable_and_json_safe(self):
        d = [{'tick': 3, 'actions': {'spend': 2000}}]
        a = attribution.attribute(reference(), 9, d)
        self.assertEqual(a, attribution.attribute(reference(), 9, d))
        json.dumps(a)

    def test_no_decisions_means_no_effects(self):
        self.assertEqual(attribution.attribute(reference(), 1, [])['effects'], [])

    def test_bad_input(self):
        for bad in ([{'tick': 99, 'actions': {}}], [{'tick': -1, 'actions': {}}],
                    [{'tick': 'a', 'actions': {}}], [{'tick': 1}], 'x', [None]):
            with self.assertRaises(WorldConfigError, msg=repr(bad)):
                attribution.attribute(reference(), 1, bad)
        with self.assertRaises(WorldConfigError):
            attribution.attribute(reference(), 1, [], ['nope'])
        with self.assertRaises(WorldConfigError):
            attribution.attribute(reference(), 1, [{'tick': 0, 'actions': {}}] * 101)
