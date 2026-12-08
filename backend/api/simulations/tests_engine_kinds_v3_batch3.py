"""P25-A1 batch 3 (workspace kind, learner-safe snapshots, param checks) and P25-A5 (playtest harness)."""
import copy
import io
import json

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import SimpleTestCase, override_settings

from .engine.core.world import WorldConfigError
from .engine.kinds._common import public_state, restore_checked
from .engine.kinds.playtest import playtest
from .engine.kinds.playtest_samples import SAMPLE_SPECS
from .engine.kinds.policies import (
    POLICY_NAMES,
    expert_policy,
    get_policy,
    kinds_with_policies,
)
from .engine.kinds.registry import KindError, available_kinds, build_world, get_kind
from .engine.kinds.workspace import WorkspaceWorld

WS = SAMPLE_SPECS['workspace']
GOOD = ('dear customer we are sorry about your order and offer a refund with our apology ' + 'word ' * 30
        + 'regards team')


def _run(world, policy, rnd_seed=1):
    import random
    rnd = random.Random(rnd_seed)
    while not world.done:
        world.step(policy(world, rnd))
    return world


class WorkspaceTests(SimpleTestCase):
    def test_full_marks_for_a_good_draft(self):
        w = WorkspaceWorld.from_spec({**WS, 'params': {'review_noise': 0}}, 1)
        w.step({'artifact': {'email': GOOD}})
        self.assertEqual(w.score(), 100.0)

    def test_empty_draft_scores_zero(self):
        w = WorkspaceWorld.from_spec({**WS, 'params': {'review_noise': 0}}, 1)
        w.step({'artifact': {}})
        self.assertEqual(w.score(), 0.0)

    def test_same_seed_same_result(self):
        a = _run(WorkspaceWorld.from_spec(WS, 7), get_policy('workspace', 'random'))
        b = _run(WorkspaceWorld.from_spec(WS, 7), get_policy('workspace', 'random'))
        self.assertEqual(a.scores, b.scores)
        self.assertEqual(a.snapshot_state(), b.snapshot_state())

    def test_best_draft_counts_and_run_ends(self):
        w = WorkspaceWorld.from_spec({**WS, 'params': {'max_submissions': 2, 'review_noise': 0}}, 1)
        w.step({'artifact': {'email': GOOD}})
        w.step({'artifact': {'email': ''}})
        self.assertTrue(w.done)
        self.assertEqual(w.score(), 100.0)
        with self.assertRaises(WorldConfigError):
            w.step({'artifact': {'email': GOOD}})

    def test_finish_needs_a_draft(self):
        w = WorkspaceWorld.from_spec(WS, 1)
        with self.assertRaises(WorldConfigError):
            w.step({'finish': True})

    def test_bad_input_is_refused(self):
        w = WorkspaceWorld.from_spec(WS, 1)
        for bad in ({'artifact': {'nope': 'x'}}, {'artifact': {'email': 5}}, {'artifact': {'email': 'x' * 1001}},
                    {'artifact': 'text'}, 'text', {}):
            with self.assertRaises(WorldConfigError):
                w.step(bad)
        self.assertEqual(w.tick, 0)

    def test_spec_validation(self):
        for mutate in (lambda s: s['rubric']['content']['check'].update(min=9),
                       lambda s: s['rubric']['content'].update(weight=0),
                       lambda s: s['rubric']['content'].update(field='zzz'),
                       lambda s: s['rubric']['length']['check'].update(min_words=500),
                       lambda s: s['params'].update(max_submissions=2.5),
                       lambda s: s['params'].update(review_noise=float('nan')),
                       lambda s: s.update(fields={})):
            spec = copy.deepcopy(WS)
            mutate(spec)
            with self.assertRaises(WorldConfigError):
                WorkspaceWorld.from_spec(spec, 1)

    def test_restore_gives_same_future(self):
        a = WorkspaceWorld.from_spec(WS, 3)
        a.step({'artifact': {'email': 'dear refund'}})
        snap = json.loads(json.dumps(a.snapshot_state()))
        b = WorkspaceWorld.from_spec(WS, 3)
        restore_checked(b, snap)
        a.step({'artifact': {'email': GOOD}})
        b.step({'artifact': {'email': GOOD}})
        self.assertEqual(a.scores, b.scores)

    @override_settings(SIM_V3_KINDS_ENABLED=True)
    def test_registry_with_flag(self):
        self.assertIn('workspace', available_kinds())
        self.assertIsInstance(build_world(WS, 1), WorkspaceWorld)

    @override_settings(SIM_V3_KINDS_ENABLED=False)
    def test_registry_closed_without_flag(self):
        with self.assertRaises(KindError):
            build_world(WS, 1)
        self.assertIs(get_kind('workspace', ignore_flag=True), WorkspaceWorld)


class LearnerSafeStateTests(SimpleTestCase):
    def test_public_state_has_no_engine_state_for_any_kind(self):
        for kind, spec in SAMPLE_SPECS.items():
            w = get_kind(kind, ignore_flag=True).from_spec(spec, 5)
            snap = w.snapshot_state()
            self.assertIn('_engine', snap, kind)
            pub = public_state(snap)
            self.assertNotIn('_engine', pub, kind)
            self.assertNotIn('rng', json.dumps(pub), kind)
            self.assertIn('_engine', snap)  # the input is not changed

    def test_step_results_have_no_engine_or_rng_state_for_any_kind(self):
        import random
        for kind, spec in SAMPLE_SPECS.items():
            w = get_kind(kind, ignore_flag=True).from_spec(spec, 5)
            policy = get_policy(kind, 'random')
            rnd = random.Random(3)
            seen = 0
            while not w.done and seen < 60:
                out = w.step(policy(w, rnd))
                text = json.dumps(out, default=str)
                self.assertNotIn('_engine', text, kind)
                self.assertNotIn('"rng"', text, kind)
                self.assertNotIn('"truth"', text, kind)
                seen += 1
            self.assertGreater(seen, 0, kind)
            self.assertIn('_engine', w.snapshot_state(), kind)  # the saved copy keeps it

    def test_public_state_refuses_non_objects(self):
        with self.assertRaises(WorldConfigError):
            public_state([1])

    def test_restore_of_old_or_damaged_snapshots_is_a_clean_error(self):
        for kind, spec in SAMPLE_SPECS.items():
            snap = json.loads(json.dumps(get_kind(kind, ignore_flag=True).from_spec(spec, 5).snapshot_state()))
            old = {k: v for k, v in snap.items() if k != '_engine'}
            damaged = copy.deepcopy(snap)
            damaged['_engine'] = {'rng': {}}
            for bad in (old, damaged, None, [], {'_engine': 'x'}):
                w = get_kind(kind, ignore_flag=True).from_spec(spec, 5)
                with self.assertRaises(WorldConfigError, msg=kind):
                    restore_checked(w, bad)

    def test_good_snapshot_restores(self):
        for kind, spec in SAMPLE_SPECS.items():
            snap = json.loads(json.dumps(get_kind(kind, ignore_flag=True).from_spec(spec, 5).snapshot_state()))
            restore_checked(get_kind(kind, ignore_flag=True).from_spec(spec, 5), snap)


class ParamTests(SimpleTestCase):
    def test_count_params_must_be_whole_numbers(self):
        cases = {'queue_ops': 'max_ticks', 'agent_market': 'agents', 'supply_chain': 'lead_time',
                 'competitive_rounds': 'rounds', 'portfolio_project': 'max_ticks', 'crisis_timeline': None,
                 'stakeholder_roleplay': 'max_turns', 'workspace': 'max_submissions'}
        for kind, key in cases.items():
            if key is None:
                continue
            spec = copy.deepcopy(SAMPLE_SPECS[kind])
            spec['params'][key] = 2.5
            with self.assertRaises(WorldConfigError, msg=kind):
                get_kind(kind, ignore_flag=True).from_spec(spec, 1)
            spec['params'][key] = 20 if key == 'agents' else 2
            get_kind(kind, ignore_flag=True).from_spec(spec, 1)  # a whole number is fine

    def test_non_number_params_are_refused(self):
        for kind in ('queue_ops', 'agent_market', 'supply_chain', 'competitive_rounds', 'portfolio_project',
                     'stakeholder_roleplay', 'workspace'):
            for bad in ('5', None, True, [1], float('inf')):
                spec = copy.deepcopy(SAMPLE_SPECS[kind])
                key = {'queue_ops': 'max_ticks', 'agent_market': 'max_ticks', 'supply_chain': 'max_ticks',
                       'competitive_rounds': 'rounds', 'portfolio_project': 'max_ticks',
                       'stakeholder_roleplay': 'max_turns', 'workspace': 'max_submissions'}[kind]
                spec['params'][key] = bad
                with self.assertRaises(WorldConfigError, msg=f'{kind} {bad!r}'):
                    get_kind(kind, ignore_flag=True).from_spec(spec, 1)


class PolicyTests(SimpleTestCase):
    def test_every_kind_has_all_policies(self):
        self.assertEqual(set(kinds_with_policies()), set(SAMPLE_SPECS))
        for kind in SAMPLE_SPECS:
            expert_policy(kind)
            for n in POLICY_NAMES:
                get_policy(kind, n)
        with self.assertRaises(ValueError):
            get_policy('queue_ops', 'nope')
        with self.assertRaises(ValueError):
            get_policy('stocks_flows', 'expert')

    def test_every_policy_finishes_every_sample(self):
        for kind, spec in SAMPLE_SPECS.items():
            for n in POLICY_NAMES:
                w = _run(get_kind(kind, ignore_flag=True).from_spec(spec, 2), get_policy(kind, n))
                self.assertTrue(0 <= w.score() <= 100, f'{kind} {n}')

    def test_bots_do_not_touch_world_rng(self):
        # the same bot on the same seed twice gives the same score: bots own their random.Random
        for kind, spec in SAMPLE_SPECS.items():
            cls = get_kind(kind, ignore_flag=True)
            a = _run(cls.from_spec(spec, 4), get_policy(kind, 'random'), rnd_seed=9).score()
            b = _run(cls.from_spec(spec, 4), get_policy(kind, 'random'), rnd_seed=9).score()
            self.assertEqual(a, b, kind)


class PlaytestTests(SimpleTestCase):
    def test_same_seed_same_report(self):
        for kind in ('queue_ops', 'investigation', 'workspace'):
            a = playtest(SAMPLE_SPECS[kind], runs=10, seed=3)
            b = playtest(SAMPLE_SPECS[kind], runs=10, seed=3)
            self.assertEqual(a, b)

    def test_report_shape_and_expert_beats_trivial_bots(self):
        for kind in ('queue_ops', 'stakeholder_roleplay', 'workspace', 'supply_chain'):
            r = playtest(SAMPLE_SPECS[kind], runs=20)
            self.assertEqual(set(r['policies']), set(POLICY_NAMES))
            self.assertEqual(r['top'], 'expert', kind)
            self.assertTrue(r['ok'], (kind, r['issues']))

    def test_flat_scenario_is_flagged(self):
        spec = copy.deepcopy(SAMPLE_SPECS['workspace'])
        spec['rubric'] = {'x': {'weight': 1, 'field': 'email',
                                'check': {'type': 'length', 'min_words': 0, 'max_words': 5000}}}
        r = playtest(spec, runs=5)
        self.assertFalse(r['ok'])
        self.assertTrue(any('flat' in i or 'too easy' in i for i in r['issues']))

    def test_dead_end_is_flagged(self):
        # a policy-proof dead end: max_steps below the run length leaves runs unfinished
        r = playtest(SAMPLE_SPECS['queue_ops'], runs=3, max_steps=2)
        self.assertTrue(any('dead end' in i for i in r['issues']))

    def test_refused_actions_are_flagged(self):
        # an investigation with a clue the bots cannot afford twice still ends; force a refusal instead
        spec = copy.deepcopy(SAMPLE_SPECS['workspace'])
        spec['fields']['email']['max_chars'] = 1  # any random-bot word is longer, so the model refuses it
        r = playtest(spec, runs=3, policies=['random'])
        self.assertTrue(any('refused' in i for i in r['issues']))

    def test_inputs_are_checked(self):
        spec = SAMPLE_SPECS['queue_ops']
        for kwargs in ({'runs': 0}, {'runs': 'x'}, {'runs': True}, {'runs': 10 ** 6}, {'max_steps': 0},
                       {'seed': 1.5}, {'policies': []}, {'policies': ['nope']}):
            with self.assertRaises(WorldConfigError, msg=str(kwargs)):
                playtest(spec, **kwargs)
        with self.assertRaises(WorldConfigError):
            playtest('x')
        with self.assertRaises(KindError):
            playtest({'kind': 'nope'})

    def test_nan_is_flagged(self):
        from .engine.kinds import playtest as pt
        self.assertTrue(pt._bad_numbers({'a': [1, float('nan')]}))
        self.assertTrue(pt._bad_numbers({'a': 1e13}))
        self.assertFalse(pt._bad_numbers({'a': [1, 2.5, True, 'x']}))


class PlaytestCommandTests(SimpleTestCase):
    def _call(self, *args):
        out = io.StringIO()
        call_command('playtest_kinds', *args, stdout=out)
        return out.getvalue()

    def test_text_and_json_output(self):
        text = self._call('--kind', 'queue_ops', '--runs', '5')
        self.assertIn('queue_ops:', text)
        data = json.loads(self._call('--kind', 'workspace', '--runs', '5', '--json'))
        self.assertEqual(data[0]['kind'], 'workspace')

    def test_strict_fails_on_issues(self):
        with self.assertRaises(CommandError):
            self._call('--kind', 'queue_ops', '--runs', '3', '--max-steps', '1', '--strict')

    def test_bad_spec_file(self):
        with self.assertRaises(CommandError):
            self._call('--spec', '/nonexistent/spec.json')
        with self.assertRaises(CommandError):
            self._call('--runs', '0', '--kind', 'queue_ops')
