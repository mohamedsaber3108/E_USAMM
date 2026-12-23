"""
Tests for P25-F additional simulation kinds: decision_tree, resource_allocation, negotiation.

The worlds follow the same contract as the other kinds: from_spec validates, step raises
WorldConfigError on a bad action, done, score, snapshot_state / restore_state, learner-safe
public state. The learner API is in tests_kinds_playable.py.
"""
import copy
import json
import random

from django.test import SimpleTestCase, override_settings

from .engine.core.world import WorldConfigError
from .engine.kinds._common import public_state, restore_checked
from .engine.kinds.playtest_samples import SAMPLE_SPECS
from .engine.kinds.policies import get_policy
from .engine.kinds.registry import KindError, available_kinds, build_world, get_kind

TREE = SAMPLE_SPECS['decision_tree']
NEGO = SAMPLE_SPECS['negotiation']
ALLOC = SAMPLE_SPECS['resource_allocation']


def play(kind, spec, seed, policy, rnd_seed=1):
    world = get_kind(kind, ignore_flag=True).from_spec(spec, seed)
    rnd = random.Random(rnd_seed)
    pol = get_policy(kind, policy)
    while not world.done:
        world.step(pol(world, rnd))
    return world


class RegistryTests(SimpleTestCase):
    @override_settings(SIM_V3_KINDS_ENABLED=True)
    def test_available_with_flag(self):
        for kind in ('decision_tree', 'resource_allocation', 'negotiation'):
            self.assertIn(kind, available_kinds())
            self.assertEqual(get_kind(kind).KIND, kind)

    @override_settings(SIM_V3_KINDS_ENABLED=False)
    def test_not_offered_with_flag_off(self):
        for kind in ('decision_tree', 'resource_allocation', 'negotiation'):
            self.assertNotIn(kind, available_kinds())
            with self.assertRaises(KindError):
                get_kind(kind)
            with self.assertRaises(KindError):
                build_world(SAMPLE_SPECS[kind], 1)

    @override_settings(SIM_V3_KINDS_ENABLED=True)
    def test_original_kinds_still_present(self):
        kinds = available_kinds()
        self.assertGreaterEqual(len(kinds), 13)
        for k in ('stocks_flows', 'queue_ops', 'stakeholder_roleplay'):
            self.assertIn(k, kinds)


class DecisionTreeTests(SimpleTestCase):
    def test_walk_the_best_path(self):
        w = get_kind('decision_tree', ignore_flag=True).from_spec(TREE, 1)
        for c in ('investigate', 'confirm', 'quiet_fix', 'patch'):
            self.assertFalse(w.done)
            self.assertIn(c, w.available_choices())
            w.step({'choice': c})
        self.assertTrue(w.done)
        self.assertEqual(w.score(), 100.0)
        with self.assertRaises(WorldConfigError):
            w.step({'choice': 'patch'})

    def test_worst_path_scores_zero_and_points_stay_hidden_until_the_end(self):
        w = get_kind('decision_tree', ignore_flag=True).from_spec(TREE, 1)
        out = w.step({'choice': 'hide'})
        self.assertNotIn('score', out)
        self.assertNotIn('points', json.dumps(out))
        w.step({'choice': 'cover'})
        out = w.step({'choice': 'blame'})
        self.assertEqual(out['score'], 0.0)

    def test_bad_choice_is_refused(self):
        w = get_kind('decision_tree', ignore_flag=True).from_spec(TREE, 1)
        for bad in ({'choice': 'nope'}, {'choice': 0}, {}, {'choice': None}):
            with self.assertRaises(WorldConfigError):
                w.step(bad)
        with self.assertRaises(WorldConfigError):
            w.step([1])

    def test_spec_checks(self):
        cls = get_kind('decision_tree', ignore_flag=True)
        loop = copy.deepcopy(TREE)
        loop['nodes']['fix']['choices']['ignore']['next'] = 'start'
        dangling = copy.deepcopy(TREE)
        dangling['nodes']['fix']['choices']['ignore']['next'] = 'nowhere'
        flat = {'kind': 'decision_tree', 'start': 'a',
                'nodes': {'a': {'choices': {'x': {'points': 1, 'next': None}, 'y': {'points': 1, 'next': None}}}}}
        wrong_kind = {**TREE, 'kind': 'negotiation'}
        for bad in (loop, dangling, flat, wrong_kind, {**TREE, 'start': 'zz'}, {**TREE, 'nodes': {}}, 'x'):
            with self.assertRaises(WorldConfigError):
                cls.from_spec(bad, 1)

    def test_snapshot_round_trip(self):
        cls = get_kind('decision_tree', ignore_flag=True)
        w = cls.from_spec(TREE, 1)
        w.step({'choice': 'report'})
        snap = json.loads(json.dumps(w.snapshot_state()))
        w2 = cls.from_spec(TREE, 1)
        restore_checked(w2, snap)
        w.step({'choice': 'notify'})
        w2.step({'choice': 'notify'})
        self.assertEqual(w.snapshot_state(), w2.snapshot_state())


class ResourceAllocationTests(SimpleTestCase):
    def test_best_allocation_scores_100_and_uses_the_budget(self):
        w = get_kind('resource_allocation', ignore_flag=True).from_spec(ALLOC, 1)
        best = w.best_allocation()
        self.assertEqual(sum(best.values()), 100)
        out = w.step({'allocations': best})
        self.assertEqual(out['score'], 100.0)
        self.assertTrue(w.done)

    def test_worse_split_scores_lower(self):
        w = get_kind('resource_allocation', ignore_flag=True).from_spec(ALLOC, 1)
        w.step({'allocations': {'safety': 10, 'marketing': 60, 'rnd': 10, 'support': 5}})
        self.assertLess(w.score(), 60)

    def test_refused_actions(self):
        cls = get_kind('resource_allocation', ignore_flag=True)
        good = {'safety': 20, 'marketing': 20, 'rnd': 30, 'support': 10}
        cases = [
            {**good, 'rnd': 70, 'marketing': 40},  # over the budget
            {**good, 'safety': 5},  # under a floor
            {**good, 'rnd': 71},  # over a ceiling
            {**good, 'safety': 20.5},  # not whole
            {**good, 'safety': True},
            {**good, 'safety': float('nan')},
            {k: v for k, v in good.items() if k != 'support'},  # a category is missing
            {**good, 'extra': 1},
        ]
        for bad in cases:
            with self.assertRaises(WorldConfigError, msg=str(bad)):
                cls.from_spec(ALLOC, 1).step({'allocations': bad})
        for bad in ({}, {'allocations': 'x'}, {'allocations': None}):
            with self.assertRaises(WorldConfigError):
                cls.from_spec(ALLOC, 1).step(bad)

    def test_spec_checks(self):
        cls = get_kind('resource_allocation', ignore_flag=True)
        too_much = copy.deepcopy(ALLOC)
        too_much['params']['budget'] = 20  # the floors add up to 25
        backwards = copy.deepcopy(ALLOC)
        backwards['categories']['rnd'].update(min=80, max=70)
        for bad in (too_much, backwards, {**ALLOC, 'categories': {}}, {**ALLOC, 'params': {'budget': 2.5}}):
            with self.assertRaises(WorldConfigError):
                cls.from_spec(bad, 1)

    def test_snapshot_round_trip(self):
        cls = get_kind('resource_allocation', ignore_flag=True)
        w = cls.from_spec(ALLOC, 1)
        w.step({'allocations': w.best_allocation()})
        w2 = cls.from_spec(ALLOC, 1)
        restore_checked(w2, json.loads(json.dumps(w.snapshot_state())))
        self.assertEqual(w2.score(), w.score())
        self.assertTrue(w2.done)


class NegotiationTests(SimpleTestCase):
    def world(self, **params):
        spec = copy.deepcopy(NEGO)
        spec['params'].update(noise=0, **params)
        return get_kind('negotiation', ignore_flag=True).from_spec(spec, 1)

    def test_accepting_the_opening_offer_is_a_bad_deal(self):
        w = self.world()
        out = w.step({'action': 'accept'})
        self.assertEqual(out['outcome'], 'deal')
        self.assertEqual(out['score'], 0.0)

    def test_walking_away_takes_the_alternative(self):
        w = self.world()
        self.assertEqual(w.step({'action': 'walk'})['score'], 30.0)

    def test_greedy_offers_time_out_at_the_alternative(self):
        w = play('negotiation', NEGO, 1, 'greedy')
        self.assertEqual(w.outcome, 'timeout')
        self.assertEqual(w.score(), 30.0)

    def test_counter_offer_moves_toward_the_counterparty(self):
        w = self.world()
        ask = {'salary': 80, 'vacation': 30, 'remote': 5, 'bonus': 20}
        out = w.step({'action': 'offer', 'offer': ask})
        self.assertFalse(out['finished'])
        for k, v in out['standing'].items():
            self.assertLess(v, ask[k])
        self.assertEqual(out['round'], 1)
        self.assertEqual([h['by'] for h in out['history']], ['you', 'them'])

    def test_a_fair_late_offer_is_accepted(self):
        w = self.world()
        mid = {'salary': 60, 'vacation': 20, 'remote': 2.5, 'bonus': 10}
        for _ in range(7):
            out = w.step({'action': 'offer', 'offer': mid})
            if out['finished']:
                break
        self.assertEqual(out['outcome'], 'deal')
        self.assertEqual(out['agreement'], mid)

    def test_a_deal_gets_cheaper_with_every_round(self):
        w = self.world()
        mid = {'salary': 60, 'vacation': 20, 'remote': 2.5, 'bonus': 10}
        w.step({'action': 'offer', 'offer': mid})
        w.step({'action': 'offer', 'offer': mid})
        self.assertEqual(w.round, 2)
        self.assertAlmostEqual(w._discount(), 1 - 0.03 * 2)
        value = 100 * w.my_utility(mid)
        w.step({'action': 'offer', 'offer': mid})
        w.step({'action': 'offer', 'offer': mid})
        w.step({'action': 'offer', 'offer': mid})
        if w.outcome == 'deal':
            self.assertAlmostEqual(w.score(), value * (1 - 0.03 * w.round), places=3)

    def test_refused_actions(self):
        cls = get_kind('negotiation', ignore_flag=True)
        good = {'salary': 60, 'vacation': 20, 'remote': 2, 'bonus': 10}
        for bad in ({}, {'action': 'bribe'}, {'action': 'offer'}, {'action': 'offer', 'offer': 'x'},
                    {'action': 'offer', 'offer': {**good, 'salary': 81}},
                    {'action': 'offer', 'offer': {**good, 'salary': 'a lot'}},
                    {'action': 'offer', 'offer': {**good, 'salary': True}},
                    {'action': 'offer', 'offer': {k: v for k, v in good.items() if k != 'bonus'}},
                    {'action': 'offer', 'offer': {**good, 'x': 1}}):
            with self.assertRaises(WorldConfigError, msg=str(bad)):
                cls.from_spec(NEGO, 1).step(bad)
        w = cls.from_spec(NEGO, 1)
        w.step({'action': 'walk'})
        with self.assertRaises(WorldConfigError):
            w.step({'action': 'walk'})

    def test_spec_checks(self):
        cls = get_kind('negotiation', ignore_flag=True)
        bad_open = copy.deepcopy(NEGO)
        bad_open['params'].update(open=0.5, reserve=0.6)
        bad_range = copy.deepcopy(NEGO)
        bad_range['issues']['salary'].update(min=90, max=80)
        for bad in (bad_open, bad_range, {**NEGO, 'issues': {}}, {**NEGO, 'params': {'max_rounds': 2.5}},
                    {**NEGO, 'params': {'nope': 1}}):
            with self.assertRaises(WorldConfigError):
                cls.from_spec(bad, 1)

    def test_same_seed_same_run_and_snapshot_round_trip(self):
        a, b = play('negotiation', NEGO, 5, 'random', 3), play('negotiation', NEGO, 5, 'random', 3)
        self.assertEqual(a.snapshot_state(), b.snapshot_state())
        cls = get_kind('negotiation', ignore_flag=True)
        w = cls.from_spec(NEGO, 5)
        w.step({'action': 'offer', 'offer': {'salary': 70, 'vacation': 25, 'remote': 4, 'bonus': 15}})
        w2 = cls.from_spec(NEGO, 5)
        restore_checked(w2, json.loads(json.dumps(w.snapshot_state())))
        nxt = {'action': 'offer', 'offer': {'salary': 62, 'vacation': 22, 'remote': 3, 'bonus': 12}}
        self.assertEqual(w.step(nxt), w2.step(nxt))  # the counterparty's wobble continues from the saved stream

    def test_hidden_values_never_leave_the_world(self):
        w = self.world()
        out = w.step({'action': 'offer', 'offer': {'salary': 70, 'vacation': 25, 'remote': 4, 'bonus': 15}})
        text = json.dumps(out)
        for hidden in ('reserve', 'concession', 'theirs', 'wish', '_engine'):
            self.assertNotIn(hidden, text)
        self.assertNotIn('_engine', public_state(w.snapshot_state()))

    def test_expert_beats_the_other_bots(self):
        means = {}
        for name in ('random', 'greedy', 'cautious', 'expert'):
            means[name] = sum(play('negotiation', NEGO, s, name, s).score() for s in range(30)) / 30
        self.assertEqual(max(means, key=means.get), 'expert')
