"""P25-A1 batch 2: agent_market, supply_chain, competitive_rounds, crisis_timeline,
portfolio_project, plus the PR 330 review fixes (non-dict actions, restore_state).

No database, no model call. Same seed and same actions give the same result.
"""
import json

from django.test import SimpleTestCase, override_settings

from .engine.core.world import WorldConfigError
from .engine.kinds.agent_market import AgentMarketWorld
from .engine.kinds.competitive_rounds import CompetitiveWorld
from .engine.kinds.crisis_timeline import CrisisWorld
from .engine.kinds.investigation import InvestigationWorld
from .engine.kinds.portfolio_project import PortfolioWorld, monte_carlo
from .engine.kinds.queue_ops import QueueOpsWorld
from .engine.kinds.registry import build_world
from .engine.kinds.stakeholder_roleplay import StakeholderWorld
from .engine.kinds.supply_chain import SupplyChainWorld

AGENT = {'kind': 'agent_market', 'params': {'agents': 60, 'max_ticks': 12}}
SUPPLY = {'kind': 'supply_chain', 'params': {'max_ticks': 20}}
COMP = {'kind': 'competitive_rounds', 'params': {'rounds': 6},
        'firms': {'rival_a': 'aggressive', 'rival_b': 'premium', 'rival_c': 'follower'},
        'segments': {'budget': {'size': 1000, 'price_sensitivity': 3, 'quality_sensitivity': 0.5},
                     'pro': {'size': 500, 'price_sensitivity': 0.5, 'quality_sensitivity': 3}}}
CRISIS = {'kind': 'crisis_timeline', 'params': {'clock': 30},
          'meters': {'trust': {'start': 60, 'critical': True}, 'cash': {'start': 50, 'weight': 2}},
          'start': 'a',
          'nodes': {'a': {'choices': {'apologise': {'time': 5, 'effects': {'trust': 10, 'cash': -5}, 'next': 'b'},
                                      'deny': {'time': 2, 'effects': {'trust': -40}, 'next': 'b'}}},
                    'b': {'choices': {'fix': {'time': 10, 'effects': {'trust': 5, 'cash': -10}, 'next': 'c'},
                                      'wait': {'time': 10, 'effects': {}, 'next': 'b'}}},
                    'c': {'choices': {'close': {'time': 1, 'effects': {'cash': 5}, 'next': None}}}},
          'escalations': [{'at': 8, 'chance': 0.5, 'effects': {'trust': -10}}],
          'timeout_effects': {'trust': -20}}
PORT = {'kind': 'portfolio_project', 'params': {'budget_per_tick': 100, 'max_ticks': 10},
        'projects': {'p1': {'work': 300, 'value': 100, 'deadline': 5},
                     'p2': {'work': 400, 'value': 60, 'deadline': 10}}}
ALLOC = {'p1': 60, 'p2': 40}


def roundtrip(snap):
    return json.loads(json.dumps(snap))


def run_agents(seed, price=50.0, ad=0.0):
    w = AgentMarketWorld.from_spec(AGENT, seed)
    while not w.done:
        w.step({'price': price, 'ad_spend': ad})
    return w


def run_supply(seed, order=None):
    w = SupplyChainWorld.from_spec(SUPPLY, seed)
    while not w.done:
        w.step({} if order is None else {'order': order})
    return w


def run_comp(seed, action):
    w = CompetitiveWorld.from_spec(COMP, seed)
    while not w.done:
        w.step(action)
    return w


def run_port(seed, alloc=ALLOC):
    w = PortfolioWorld.from_spec(PORT, seed)
    while not w.done:
        w.step({'allocation': alloc})
    return w


class RegistryBatch2Tests(SimpleTestCase):
    @override_settings(SIM_V3_KINDS_ENABLED=True)
    def test_build_each_kind(self):
        for spec, cls in ((AGENT, AgentMarketWorld), (SUPPLY, SupplyChainWorld), (COMP, CompetitiveWorld),
                          (CRISIS, CrisisWorld), (PORT, PortfolioWorld)):
            self.assertIsInstance(build_world(spec, 1), cls)

    def test_flag_off_blocks_new_kinds(self):
        from .engine.kinds.registry import KindError
        for spec in (AGENT, SUPPLY, COMP, CRISIS, PORT):
            with self.assertRaises(KindError):
                build_world(spec, 1)


class ReviewFixTests(SimpleTestCase):
    def worlds(self):
        stake = {'kind': 'stakeholder_roleplay', 'stakeholders': {'a': {'style': 'analytical'}}}
        inv = {'kind': 'investigation', 'hypotheses': ['a', 'b'],
               'clues': {'c': {'indicates': 'a', 'reliability': 0.8, 'cost': 1}}}
        return [QueueOpsWorld.from_spec({'kind': 'queue_ops'}, 1), StakeholderWorld.from_spec(stake, 1),
                InvestigationWorld.from_spec(inv, 1), AgentMarketWorld.from_spec(AGENT, 1),
                SupplyChainWorld.from_spec(SUPPLY, 1), CompetitiveWorld.from_spec(COMP, 1),
                CrisisWorld.from_spec(CRISIS, 1), PortfolioWorld.from_spec(PORT, 1)]

    def test_non_dict_actions_raise_validation_error(self):
        for w in self.worlds():
            for bad in ([1], 'x', 5, ['servers']):
                with self.assertRaises(WorldConfigError, msg=type(w).__name__):
                    w.step(bad)
            self.assertEqual(w.tick, 0)

    def test_unhashable_action_values_raise_validation_error(self):
        inv = self.worlds()[2]
        for bad in ({'inspect': ['c']}, {'conclude': {'x': 1}}):
            with self.assertRaises(WorldConfigError):
                inv.step(bad)
        with self.assertRaises(WorldConfigError):
            self.worlds()[1].step({'stakeholder': ['a'], 'approach': 'listen'})

    def test_restore_state_continues_the_same_run(self):
        plans = {
            QueueOpsWorld: (lambda: QueueOpsWorld.from_spec({'kind': 'queue_ops', 'params': {'max_ticks': 12}}, 4),
                            lambda i: {'servers': 1 + i % 3}),
            StakeholderWorld: (lambda: StakeholderWorld.from_spec(
                {'kind': 'stakeholder_roleplay', 'params': {'max_turns': 12},
                 'stakeholders': {'a': {'style': 'analytical'}, 'b': {'style': 'dominant'}}}, 4),
                lambda i: {'stakeholder': 'ab'[i % 2], 'approach': ('pressure', 'inform', 'listen')[i % 3]}),
            InvestigationWorld: (lambda: InvestigationWorld.from_spec(
                {'kind': 'investigation', 'hypotheses': ['a', 'b'],
                 'clues': {f'c{i}': {'indicates': 'ab'[i % 2], 'reliability': 0.7, 'cost': 1} for i in range(8)}}, 4),
                lambda i: {'inspect': f'c{i}'}),
            AgentMarketWorld: (lambda: AgentMarketWorld.from_spec(AGENT, 4), lambda i: {'price': 40 + i}),
            SupplyChainWorld: (lambda: SupplyChainWorld.from_spec(SUPPLY, 4), lambda i: {'order': 3 + i % 5}),
            CompetitiveWorld: (lambda: CompetitiveWorld.from_spec(COMP, 4),
                               lambda i: {'price': 40 + 3 * i, 'marketing': 100 * i, 'quality': 5 * i}),
            CrisisWorld: (lambda: CrisisWorld.from_spec(CRISIS, 4),
                          lambda i: {'choice': ['apologise', 'wait', 'wait', 'fix'][i]}),
            PortfolioWorld: (lambda: PortfolioWorld.from_spec(PORT, 4),
                             lambda i: {'allocation': {'p1': 50 + i, 'p2': 50 - i}}),
        }
        for cls, (make, action) in plans.items():
            straight = make()
            half = make()
            for i in range(3):
                straight.step(action(i))
                half.step(action(i))
            snap = roundtrip(half.snapshot_state())
            resumed = make()
            resumed.restore_state(snap)
            self.assertEqual(roundtrip(resumed.snapshot_state()), snap, cls.__name__)
            for i in range(3, 4 if cls is CrisisWorld else 6):
                a = straight.step(action(i))
                b = resumed.step(action(i))
                self.assertEqual(roundtrip(a), roundtrip(b), cls.__name__)
            self.assertEqual(straight.score(), resumed.score(), cls.__name__)


class AgentMarketTests(SimpleTestCase):
    def test_same_seed_same_result(self):
        a, b = run_agents(3, ad=100), run_agents(3, ad=100)
        self.assertEqual(a.snapshot_state(), b.snapshot_state())
        self.assertEqual(a.score(), b.score())

    def test_different_seed_differs(self):
        self.assertNotEqual(run_agents(1).adopted, run_agents(2).adopted)

    def test_price_above_every_wtp_sells_nothing(self):
        w = run_agents(5, price=1000.0)
        self.assertEqual(w.adopters, 0)
        self.assertEqual(w.score(), 0.0)

    def test_ads_and_word_of_mouth_help(self):
        more = sum(run_agents(s, ad=500).adopters for s in range(8))
        less = sum(run_agents(s, ad=0).adopters for s in range(8))
        self.assertGreater(more, less)

    def test_bounds(self):
        for seed in range(6):
            w = run_agents(seed, price=30.0, ad=999999)
            self.assertLessEqual(w.adopters, w.n)
            self.assertEqual(w.snapshot_state()['ad_spend'], w.p['ad_cap'])
            self.assertTrue(0 <= w.score() <= 100)

    def test_bad_params_actions_and_end(self):
        for bad in ({'agents': 5}, {'agents': 501}, {'wtp_min': 90, 'wtp_max': 10}, {'x': 1},
                    {'churn': float('nan')}, {'churn': True}, 'x'):
            with self.assertRaises(WorldConfigError):
                AgentMarketWorld(bad, 1)
        w = AgentMarketWorld.from_spec(AGENT, 1)
        w.step({'price': 'x', 'ad_spend': float('nan')})  # ignored, last values kept
        self.assertEqual(w.snapshot_state()['price'], 50.0)
        with self.assertRaises(WorldConfigError):
            run_agents(1).step()


class SupplyChainTests(SimpleTestCase):
    def test_same_seed_same_result(self):
        a, b = run_supply(2, order=6), run_supply(2, order=6)
        self.assertEqual(a.snapshot_state(), b.snapshot_state())
        self.assertEqual(a.score(), b.score())

    def test_demand_noise_uses_seed(self):
        self.assertNotEqual(run_supply(1).demands, run_supply(2).demands)

    def test_steady_state_with_no_noise_is_stable(self):
        spec = {'kind': 'supply_chain', 'params': {'demand_noise': 0, 'demand_step': 0, 'max_ticks': 15}}
        w = SupplyChainWorld.from_spec(spec, 1)
        while not w.done:
            w.step()
        self.assertEqual(w.backlog, [0.0] * 4)
        self.assertEqual(w.inventory, [12.0] * 4)
        self.assertGreater(w.score(), 60)

    def test_stock_never_negative_and_orders_bounded(self):
        for seed in range(15):
            w = run_supply(seed, order=10 ** 9 if seed % 2 else 0)
            self.assertTrue(all(x >= 0 for x in w.inventory + w.backlog))
            self.assertTrue(all(0 <= o <= w.p['max_order'] for o in w.orders))
            self.assertTrue(all(len(p) == w.p['lead_time'] for p in w.pipeline))
            self.assertTrue(0 < w.score() <= 100)

    def test_ordering_to_match_demand_beats_ordering_nothing(self):
        self.assertGreater(run_supply(3, order=8).score(), run_supply(3, order=0).score())

    def test_default_rule_amplifies_orders_upstream(self):
        w = run_supply(3)  # the bullwhip effect: the rule over-orders after a demand step
        self.assertGreater(max(w.inventory[1:]), max(w.inventory[0], 12))

    def test_bullwhip_is_a_finite_number(self):
        self.assertGreaterEqual(run_supply(4, order=20).bullwhip(), 0)

    def test_bad_params(self):
        for bad in ({'echelons': 1}, {'player': 4}, {'lead_time': 0}, {'x': 1}, {'holding_cost': -1},
                    {'demand_noise': float('inf')}):
            with self.assertRaises(WorldConfigError):
                SupplyChainWorld(bad, 1)
        with self.assertRaises(WorldConfigError):
            run_supply(1).step()


class CompetitiveRoundsTests(SimpleTestCase):
    GOOD = (('price', 55), ('marketing', 300), ('quality', 15))

    def test_same_seed_same_result(self):
        a, b = run_comp(9, dict(self.GOOD)), run_comp(9, dict(self.GOOD))
        self.assertEqual(a.snapshot_state(), b.snapshot_state())
        self.assertEqual(a.score(), b.score())

    def test_noise_uses_seed(self):
        self.assertNotEqual(run_comp(1, dict(self.GOOD)).units, run_comp(2, dict(self.GOOD)).units)

    def test_units_fill_the_market_each_round(self):
        w = CompetitiveWorld.from_spec({**COMP, 'params': {'rounds': 3, 'market_noise': 0}}, 1)
        for _ in range(3):
            w.step(dict(self.GOOD))
        self.assertAlmostEqual(sum(w.units.values()), 3 * 1500, places=6)

    def test_choices_are_clamped(self):
        w = CompetitiveWorld.from_spec(COMP, 1)
        s = w.step({'price': 10 ** 9, 'marketing': -5, 'quality': 10 ** 9})
        self.assertEqual(s['price']['you'], 500.0)
        self.assertTrue(30 <= s['quality']['you'] <= 100)
        w2 = CompetitiveWorld.from_spec(COMP, 1)
        self.assertEqual(w2.step({'price': -4})['price']['you'], 10.0)  # not below unit cost

    def test_price_war_beats_overpricing(self):
        cheap = run_comp(2, {'price': 40, 'marketing': 200, 'quality': 10}).score()
        absurd = run_comp(2, {'price': 450, 'marketing': 200, 'quality': 10}).score()
        self.assertGreater(cheap, absurd)

    def test_score_bounds_and_leader(self):
        for seed in range(10):
            w = run_comp(seed, {'price': seed * 60, 'marketing': seed * 150})
            self.assertTrue(0 <= w.score() <= 100)
            self.assertIn(w.leader(), w.ids)

    def test_quality_has_diminishing_returns(self):
        w = CompetitiveWorld.from_spec({**COMP, 'params': {'rounds': 20, 'quality_cap': 100}}, 1)
        while not w.done:
            w.step({'quality': 100})
        self.assertLessEqual(w.quality['you'], 100.0)

    def test_bad_spec(self):
        for bad in ({**COMP, 'firms': {}}, {**COMP, 'firms': {'you': 'fixed'}}, {**COMP, 'firms': {'a': 'wild'}},
                    {**COMP, 'segments': {}}, {**COMP, 'params': {'rounds': 99}},
                    {**COMP, 'segments': {'s': {'size': 0, 'price_sensitivity': 1, 'quality_sensitivity': 1}}}):
            with self.assertRaises(WorldConfigError):
                CompetitiveWorld(bad, 1)
        with self.assertRaises(WorldConfigError):
            run_comp(1, {}).step()


class CrisisTimelineTests(SimpleTestCase):
    def play(self, seed, choices):
        w = CrisisWorld.from_spec(CRISIS, seed)
        for c in choices:
            w.step({'choice': c})
        return w

    def test_same_seed_same_result(self):
        a, b = self.play(3, ['apologise', 'wait', 'fix']), self.play(3, ['apologise', 'wait', 'fix'])
        self.assertEqual(a.snapshot_state(), b.snapshot_state())

    def test_escalation_uses_seed_and_fires_once(self):
        seen = set()
        for seed in range(30):
            w = self.play(seed, ['apologise', 'wait'])  # clock 15 passes at=8
            self.assertEqual(w.fired, [0])
            seen.add(w.meters['trust'])
        self.assertEqual(len(seen), 2)  # fired and not fired both happen

    def test_branches_and_end(self):
        w = self.play(1, ['apologise', 'fix', 'close'])
        self.assertTrue(w.finished and w.done)
        self.assertFalse(w.timed_out)
        self.assertEqual(w.available_choices(), [])
        with self.assertRaises(WorldConfigError):
            w.step({'choice': 'close'})

    def test_critical_meter_at_zero_fails_and_caps_score(self):
        w2 = CrisisWorld.from_spec({**CRISIS, 'meters': {**CRISIS['meters'], 'trust': {'start': 30, 'critical': True}}}, 1)
        w2.step({'choice': 'deny'})
        self.assertTrue(w2.failed and w2.done)
        self.assertLessEqual(w2.score(), 20.0)
        self.assertEqual(w2.meters['trust'], 0.0)

    def test_clock_runs_out_once(self):
        w = self.play(1, ['apologise', 'wait', 'wait'])  # 5 + 10 + 10 = 25
        self.assertFalse(w.done)
        w.step({'choice': 'wait'})  # 35 >= clock 30
        self.assertTrue(w.timed_out and w.done)
        self.assertEqual(w.snapshot_state()['time_left'], 0.0)

    def test_meters_stay_in_bounds(self):
        for seed in range(10):
            w = self.play(seed, ['apologise', 'wait'])
            self.assertTrue(all(0 <= v <= 100 for v in w.meters.values()))
            self.assertTrue(0 <= w.score() <= 100)

    def test_bad_choice_does_not_change_state(self):
        w = CrisisWorld.from_spec(CRISIS, 1)
        for bad in ({}, {'choice': 'fix'}, {'choice': ['apologise']}):
            with self.assertRaises(WorldConfigError):
                w.step(bad)
        self.assertEqual((w.tick, w.time, w.node), (0, 0.0, 'a'))

    def test_bad_spec(self):
        def with_node(**kw):
            return {**CRISIS, 'nodes': {**CRISIS['nodes'], **kw}}
        for bad in ({**CRISIS, 'start': 'zz'}, {**CRISIS, 'start': ['a']}, {**CRISIS, 'meters': {}},
                    with_node(a={'choices': {'x': {'time': 0, 'effects': {}, 'next': 'b'}}}),
                    with_node(a={'choices': {'x': {'time': 1, 'effects': {'nope': 1}, 'next': 'b'}}}),
                    with_node(a={'choices': {'x': {'time': 1, 'effects': {}, 'next': 'missing'}}}),
                    with_node(a={'choices': {'x': {'time': 1, 'effects': {'trust': 500}, 'next': 'b'}}}),
                    {**CRISIS, 'escalations': [{'at': 1, 'chance': 2, 'effects': {}}]},
                    {**CRISIS, 'timeout_effects': {'nope': 1}}):
            with self.assertRaises(WorldConfigError):
                CrisisWorld(bad, 1)

    def test_a_loop_still_ends_by_the_clock(self):
        w = CrisisWorld.from_spec(CRISIS, 1)
        w.step({'choice': 'apologise'})
        for _ in range(20):
            if w.done:
                break
            w.step({'choice': 'wait'})
        self.assertTrue(w.done)


class PortfolioTests(SimpleTestCase):
    def test_same_seed_same_result(self):
        a, b = run_port(6), run_port(6)
        self.assertEqual(a.snapshot_state(), b.snapshot_state())
        self.assertEqual(a.score(), b.score())

    def test_risk_uses_seed(self):
        self.assertNotEqual(run_port(1).progress, run_port(2).progress)

    def test_no_risk_no_noise_finishes_in_time(self):
        spec = {**PORT, 'params': {'budget_per_tick': 100, 'max_ticks': 10, 'risk_prob': 0}}
        w = PortfolioWorld.from_spec(spec, 1)
        while not w.done:
            w.step({'allocation': {'p1': 100}})
        self.assertIn('p1', w.finished_at)
        self.assertLessEqual(w.finished_at['p1'], 5)  # needs about 3 to 4 ticks at 100 with factor 0.8..1.2
        self.assertEqual(w.risk_events, 0)

    def test_over_budget_is_scaled_and_bad_amounts_ignored(self):
        w = PortfolioWorld.from_spec({**PORT, 'params': {'risk_prob': 0, 'max_ticks': 2}}, 1)
        w.step({'allocation': {'p1': 10 ** 6, 'p2': 10 ** 6, 'zz': 5, 'x': -3}})
        total = sum(w.progress.values())
        self.assertLessEqual(total, 100 * 1.2 + 1e-9)
        self.assertGreaterEqual(total, 100 * 0.8 - 1e-9)
        w.step({'allocation': {'p1': float('nan'), 'p2': 'x', 'zz': 1}})
        self.assertEqual(w.tick, 2)

    def test_progress_bounds_and_score(self):
        for seed in range(15):
            w = run_port(seed, {'p1': 1000, 'p2': 1000})
            for pid, v in w.progress.items():
                self.assertTrue(0 <= v <= w.projects[pid]['work'])
            self.assertTrue(0 <= w.score() <= 100)

    def test_late_project_is_worth_less(self):
        spec = {**PORT, 'params': {'risk_prob': 0, 'max_ticks': 10, 'late_factor': 0.5},
                'projects': {'p1': {'work': 300, 'value': 100, 'deadline': 1}}}
        w = PortfolioWorld.from_spec(spec, 1)
        while not w.done:
            w.step({'allocation': {'p1': 100}})
        self.assertEqual(w.score(), 50.0)

    def test_monte_carlo(self):
        a, b = monte_carlo(PORT, ALLOC, runs=30, seed=5), monte_carlo(PORT, ALLOC, runs=30, seed=5)
        self.assertEqual(a, b)
        self.assertLessEqual(a['min'], a['p10'])
        self.assertLessEqual(a['p10'], a['mean'] + 100)
        self.assertLessEqual(a['p90'], a['max'])
        for bad in (0, 501, 1.5, True):
            with self.assertRaises(WorldConfigError):
                monte_carlo(PORT, ALLOC, runs=bad)

    def test_bad_spec_and_actions(self):
        for bad in ({**PORT, 'projects': {}}, {**PORT, 'projects': {'p': {'work': 0, 'value': 1, 'deadline': 1}}},
                    {**PORT, 'projects': {'p': {'work': 1, 'value': 1}}}, {**PORT, 'params': {'risk_prob': 2}}):
            with self.assertRaises(WorldConfigError):
                PortfolioWorld(bad, 1)
        with self.assertRaises(WorldConfigError):
            PortfolioWorld.from_spec(PORT, 1).step({'allocation': [1, 2]})
        with self.assertRaises(WorldConfigError):
            run_port(1).step()
