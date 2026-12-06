"""P04 T4 review fixes: type checks, snapshot restore, noise, log once."""
import logging

from django.test import SimpleTestCase

from api.simulations.engine.core.rng import RngStreams
from api.simulations.engine.core.world import WorldConfigError
from api.simulations.engine.events.engine import EventEngine
from api.simulations.engine.kinds.stocks_flows import StocksFlowsWorld, validate_sections
from api.simulations.engine.snapshots import pack_state, unpack_state

BAD = [5, [1], {'x': 1}, None]
V = {'schema_version': 2, 'vars': {'a': 1, 'b': 2}}


def make(sections, vars_=None, noise=None, seed=1):
    d = {'schema_version': 2, 'vars': vars_ or {'a': 100, 'b': 0}}
    if noise:
        d['noise'] = noise
    return StocksFlowsWorld(d, sections, seed)


class TypeCheckTests(SimpleTestCase):
    def _bad(self, sections, label):
        for bad in BAD:
            with self.subTest(field=label, value=repr(bad)):
                s = sections(bad)
                errs = validate_sections(V, s)  # must not raise
                self.assertTrue(errs)
                with self.assertRaises(WorldConfigError):
                    StocksFlowsWorld(V, s, 1)

    def test_flow_from(self):
        self._bad(lambda x: {'flows': {'f': {'from': x, 'to': 'b', 'rate': '1'}}}, 'from')

    def test_flow_to(self):
        self._bad(lambda x: {'flows': {'f': {'from': 'a', 'to': x, 'rate': '1'}}}, 'to')

    def test_flow_rate(self):
        self._bad(lambda x: {'flows': {'f': {'from': 'a', 'rate': x}}}, 'rate')

    def test_delay_input(self):
        self._bad(lambda x: {'delays': {'a': {'input': x, 'tau': 2}}}, 'delay input')

    def test_lookup_input(self):
        self._bad(lambda x: {'lookups': {'a': {'input': x, 'points': [[0, 0], [1, 1]]}}}, 'lookup input')

    def test_event_when(self):
        self._bad(lambda x: {'events': {'e': {'when': x, 'effects': {'a': 1}}}}, 'when')

    def test_event_engine_alone_refuses_non_text_when(self):
        for bad in BAD:
            with self.assertRaises(WorldConfigError):
                EventEngine({'e': {'when': bad, 'effects': {'a': 1}}}, {'a'}, RngStreams(1))


class RestoreTests(SimpleTestCase):
    SECTIONS = {
        'flows': {'f': {'from': 'a', 'to': 'b', 'rate': 'a * 0.05'}},
        'events': {
            'once_p': {'probability': 0.15, 'effects': {'a': 5}, 'message': 'x'},
            'rep_p': {'probability': 0.3, 'once': False, 'effects': {'b': 1}},
            'anchor': {'at_tick': 9, 'effects': {'a': 3}},
        },
    }

    def _world(self):
        return make(self.SECTIONS, noise={'a': 2.0, 'b': 0.5}, seed=21)

    def test_restore_at_k_then_run_equals_uninterrupted(self):
        n = 25
        full = self._world()
        for _ in range(n):
            full.step()
        for k in (1, 5, 9, 13):
            with self.subTest(k=k):
                first = self._world()
                for _ in range(k):
                    first.step()
                blob = pack_state(first.snapshot_state())  # through the real storage format
                second = self._world()
                second.restore_state(unpack_state(blob))
                self.assertEqual(second.tick, k)
                for _ in range(n - k):
                    second.step()
                self.assertEqual(second.state, full.state)
                self.assertEqual(second.event_log, full.event_log)
                self.assertEqual(second.events.fired_ids, full.events.fired_ids)
                self.assertEqual(second.tick, full.tick)

    def test_fired_once_event_does_not_fire_again_after_restore(self):
        w = make({'events': {'e': {'at_tick': 1, 'effects': {'a': 7}}}})
        w.step()
        fresh = make({'events': {'e': {'at_tick': 1, 'effects': {'a': 7}}}})
        fresh.restore_state(unpack_state(pack_state(w.snapshot_state())))
        self.assertEqual(fresh.events.fired_ids, {'e'})


class NoiseTests(SimpleTestCase):
    def _run(self, seed, n=8):
        w = make({}, vars_={'a': 0, 'b': 0}, noise={'a': 1.0}, seed=seed)
        return [w.step()['a'] for _ in range(n)]

    def test_noise_changes_each_tick(self):
        vals = self._run(4)
        steps = [round(b - a, 9) for a, b in zip([0.0] + vals, vals)]
        self.assertEqual(len(set(steps)), len(steps))
        self.assertTrue(all(s != 0 for s in steps))

    def test_same_seed_same_noise_other_seed_differs(self):
        self.assertEqual(self._run(4), self._run(4))
        self.assertNotEqual(self._run(4), self._run(5))


class LogOnceTests(SimpleTestCase):
    def test_failing_expression_logs_once_per_variable(self):
        w = make({'flows': {'f': {'from': 'a', 'rate': '2 ** 100'}}})
        with self.assertLogs('api.simulations.engine.kinds.stocks_flows', level=logging.WARNING) as cm:
            for _ in range(5):
                w.step()
        self.assertEqual(len(cm.output), 1)
