"""P25-A1: kind registry and the kinds queue_ops, stakeholder_roleplay, investigation.

No database, no model call. Determinism: same seed and same actions give the same result.
"""
from django.test import SimpleTestCase, override_settings

from .engine.core.world import WorldConfigError
from .engine.kinds.investigation import InvestigationWorld
from .engine.kinds.queue_ops import QueueOpsWorld
from .engine.kinds.registry import KindError, available_kinds, build_world, get_kind
from .engine.kinds.stakeholder_roleplay import StakeholderWorld

QUEUE = {'kind': 'queue_ops', 'params': {'max_ticks': 15, 'arrival_rate': 4.0}}
STAKE = {'kind': 'stakeholder_roleplay',
         'params': {'max_turns': 6, 'goal': 50},
         'stakeholders': {'cfo': {'style': 'analytical', 'trust': 30, 'weight': 2},
                          'ops': {'style': 'relational', 'trust': 40}}}
INVEST = {'kind': 'investigation', 'params': {'budget': 10},
          'hypotheses': ['a', 'b', 'c'],
          'clues': {'c1': {'indicates': 'a', 'reliability': 0.8, 'cost': 2},
                    'c2': {'indicates': 'b', 'reliability': 0.8, 'cost': 2},
                    'c3': {'indicates': 'c', 'reliability': 0.9, 'cost': 3}}}


def run_queue(seed, servers=2):
    w = QueueOpsWorld.from_spec(QUEUE, seed)
    while not w.done:
        w.step({'servers': servers})
    return w


class RegistryTests(SimpleTestCase):
    def test_flag_off_by_default(self):
        self.assertEqual(available_kinds(), ['stocks_flows'])
        with self.assertRaises(KindError):
            get_kind('queue_ops')
        with self.assertRaises(KindError):
            build_world(QUEUE, 1)

    @override_settings(SIM_V3_KINDS_ENABLED='yes')
    def test_only_exact_true_turns_it_on(self):
        self.assertEqual(available_kinds(), ['stocks_flows'])

    @override_settings(SIM_V3_KINDS_ENABLED=True)
    def test_flag_on(self):
        self.assertEqual(available_kinds(),
                         ['agent_market', 'competitive_rounds', 'crisis_timeline', 'decision_tree',
                          'investigation', 'negotiation', 'portfolio_project', 'queue_ops',
                          'resource_allocation', 'stakeholder_roleplay', 'stocks_flows',
                          'supply_chain', 'workspace'])
        self.assertIsInstance(build_world(QUEUE, 1), QueueOpsWorld)
        self.assertIsInstance(build_world(STAKE, 1), StakeholderWorld)
        self.assertIsInstance(build_world(INVEST, 1), InvestigationWorld)

    @override_settings(SIM_V3_KINDS_ENABLED=True)
    def test_unknown_kind_and_bad_spec(self):
        for bad in ({'kind': 'nope'}, {}, 'x'):
            with self.assertRaises(KindError):
                build_world(bad, 1)

    def test_old_kind_still_available_with_flag_off(self):
        from .engine.kinds.stocks_flows import StocksFlowsWorld
        self.assertIs(get_kind('stocks_flows'), StocksFlowsWorld)


class QueueOpsTests(SimpleTestCase):
    def test_same_seed_same_result(self):
        a, b = run_queue(7), run_queue(7)
        self.assertEqual(a.snapshot_state(), b.snapshot_state())
        self.assertEqual(a.score(), b.score())

    def test_different_seed_differs(self):
        self.assertNotEqual(run_queue(1).snapshot_state(), run_queue(2).snapshot_state())

    def test_bounds_and_counts(self):
        for seed in range(20):
            w = run_queue(seed, servers=1)
            s = w.snapshot_state()
            self.assertTrue(0 <= w.score() <= 100)
            self.assertLessEqual(s['queue'], w.p['queue_cap'])
            self.assertEqual(s['arrived'], s['served'] + s['abandoned'] + s['rejected'] + s['queue'])
            self.assertLessEqual(s['on_time'], s['served'])

    def test_servers_clamped(self):
        w = QueueOpsWorld.from_spec(QUEUE, 1)
        self.assertEqual(w.step({'servers': 999})['servers'], w.p['max_servers'])
        self.assertEqual(w.step({'servers': -5})['servers'], 1)
        self.assertEqual(w.step({'servers': 'x'})['servers'], 1)

    def test_more_servers_serve_more(self):
        self.assertGreater(run_queue(3, servers=5).on_time, run_queue(3, servers=1).on_time)

    def test_bad_params_and_end(self):
        for bad in ({'arrival_rate': -1}, {'max_ticks': 1000}, {'start_servers': 9, 'max_servers': 2},
                    {'x': 1}, {'arrival_rate': True}, {'arrival_rate': float('nan')}):
            with self.assertRaises(WorldConfigError):
                QueueOpsWorld({**bad}, 1)
        with self.assertRaises(WorldConfigError):
            run_queue(1).step()


class StakeholderTests(SimpleTestCase):
    def play(self, seed, moves):
        w = StakeholderWorld.from_spec(STAKE, seed)
        for who, how in moves:
            w.step({'stakeholder': who, 'approach': how})
        return w

    def test_same_seed_same_result(self):
        moves = [('cfo', 'inform'), ('ops', 'listen'), ('cfo', 'negotiate')]
        a, b = self.play(5, moves), self.play(5, moves)
        self.assertEqual(a.snapshot_state(), b.snapshot_state())
        self.assertEqual(a.score(), b.score())

    def test_style_matters(self):
        w = self.play(1, [('cfo', 'inform'), ('ops', 'inform')])
        self.assertGreater(w.trust['cfo'] - 30, w.trust['ops'] - 40)

    def test_trust_stays_in_bounds(self):
        w = StakeholderWorld.from_spec({**STAKE, 'params': {'max_turns': 30}}, 9)
        for _ in range(30):
            w.step({'stakeholder': 'ops', 'approach': 'pressure'})
        self.assertEqual(w.trust['ops'], 0.0)
        self.assertTrue(0 <= w.score() <= 100)

    def test_pressure_is_punished(self):
        good = self.play(2, [('cfo', 'inform'), ('ops', 'listen')] * 3)
        bad = self.play(2, [('cfo', 'pressure'), ('ops', 'pressure')] * 3)
        self.assertGreater(good.score(), bad.score())
        self.assertTrue(good.won())

    def test_bad_actions_and_spec(self):
        w = StakeholderWorld.from_spec(STAKE, 1)
        for bad in ({}, {'stakeholder': 'x', 'approach': 'listen'}, {'stakeholder': 'cfo', 'approach': 'shout'}):
            with self.assertRaises(WorldConfigError):
                w.step(bad)
        self.assertEqual(w.tick, 0)
        with self.assertRaises(WorldConfigError):
            StakeholderWorld({**STAKE, 'stakeholders': {'a': {'style': 'weird'}}}, 1)
        with self.assertRaises(WorldConfigError):
            StakeholderWorld({**STAKE, 'stakeholders': {}}, 1)


class InvestigationTests(SimpleTestCase):
    def test_same_seed_same_result(self):
        def go(seed):
            w = InvestigationWorld.from_spec(INVEST, seed)
            for c in ('c1', 'c2', 'c3'):
                w.step({'inspect': c})
            return w.truth, w.snapshot_state()
        self.assertEqual(go(4), go(4))

    def test_seed_picks_truth_from_hypotheses(self):
        truths = {InvestigationWorld.from_spec(INVEST, s).truth for s in range(40)}
        self.assertEqual(truths, {'a', 'b', 'c'})

    def test_belief_sums_to_one_and_budget_holds(self):
        for seed in range(30):
            w = InvestigationWorld.from_spec(INVEST, seed)
            for c in ('c1', 'c2', 'c3'):
                try:
                    w.step({'inspect': c})
                except WorldConfigError:
                    break
                self.assertAlmostEqual(sum(w.belief.values()), 1.0, places=9)
                self.assertTrue(all(0 <= v <= 1 for v in w.belief.values()))
            self.assertLessEqual(w.spent, w.budget)

    def test_truth_not_in_snapshot_and_score(self):
        w = InvestigationWorld.from_spec({**INVEST, 'truth': 'b'}, 1)
        self.assertNotIn('b', str(w.snapshot_state().get('truth')))
        self.assertNotIn('truth', w.snapshot_state())
        w.step({'conclude': 'b'})
        self.assertEqual(w.score(), 100.0)
        wrong = InvestigationWorld.from_spec({**INVEST, 'truth': 'b'}, 1)
        wrong.step({'conclude': 'a'})
        self.assertEqual(wrong.score(), 0.0)
        self.assertEqual(InvestigationWorld.from_spec(INVEST, 1).score(), 0.0)

    def test_rules(self):
        w = InvestigationWorld.from_spec(INVEST, 1)
        w.step({'inspect': 'c1'})
        for bad in ({'inspect': 'c1'}, {'inspect': 'zz'}, {'conclude': 'zz'}, {}):
            with self.assertRaises(WorldConfigError):
                w.step(bad)
        w.step({'inspect': 'c3'})
        w.step({'inspect': 'c2'})  # 2 + 3 + 2 = 7 of 10
        w2 = InvestigationWorld.from_spec({**INVEST, 'params': {'budget': 3}}, 1)
        w2.step({'inspect': 'c1'})
        with self.assertRaises(WorldConfigError):
            w2.step({'inspect': 'c3'})
        w.step({'conclude': 'a'})
        with self.assertRaises(WorldConfigError):
            w.step({'inspect': 'c3'})

    def test_spec_errors(self):
        for bad in ({**INVEST, 'hypotheses': ['a']}, {**INVEST, 'truth': 'z'},
                    {**INVEST, 'clues': {'c': {'indicates': 'z', 'reliability': 0.8, 'cost': 1}}},
                    {**INVEST, 'clues': {'c': {'indicates': 'a', 'reliability': 0.2, 'cost': 1}}},
                    {**INVEST, 'params': {'budget': 0}}):
            with self.assertRaises(WorldConfigError):
                InvestigationWorld(bad, 1)

    def test_good_clues_help(self):
        hits = 0
        for seed in range(60):
            w = InvestigationWorld.from_spec(INVEST, seed)
            for c in ('c1', 'c2', 'c3'):
                w.step({'inspect': c})
            if max(w.belief, key=w.belief.get) == w.truth:
                hits += 1
        self.assertGreater(hits, 35)
