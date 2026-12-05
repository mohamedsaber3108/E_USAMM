import ast

from django.conf import settings
from django.test import SimpleTestCase, TestCase, override_settings
from django.contrib.auth import get_user_model

from api.simulations.engine.core.expr import ExprError, evaluate, compile_expr
from api.simulations.engine.core.rng import RngStreams
from api.simulations.engine.core.world import World, WorldConfigError
from api.simulations.models import SimulationTemplate, SimulationSession

DEFINITION = {
    'vars': {'cash': 100.0, 'demand': 50.0},
    'equations': {'cash': 'cash + demand * 0.1', 'demand': 'clamp(demand * 1.02, 0, 500)'},
    'noise': {'demand': 2.0},
}


def run(seed, n=20):
    w = World(DEFINITION, seed)
    return [w.step() for _ in range(n)]


class DeterminismTests(SimpleTestCase):
    def test_same_seed_same_run(self):
        self.assertEqual(run(42), run(42))

    def test_different_seed_differs(self):
        self.assertNotEqual(run(1), run(2))

    def test_streams_independent_and_repeatable(self):
        a = RngStreams(7)
        b = RngStreams(7)
        self.assertEqual(a.stream('events').random(), b.stream('events').random())
        self.assertNotEqual(RngStreams(7).stream('events').random(),
                            RngStreams(7).stream('npc').random())


class ExprTests(SimpleTestCase):
    def test_arithmetic_and_allowed_calls(self):
        self.assertEqual(evaluate('max(a, 2) * 3 + 1', {'a': 5}), 16)
        self.assertEqual(evaluate('1 if a > 2 else 0', {'a': 3}), 1)

    def test_rejects_unsafe(self):
        bad = [
            '__import__("os")',
            'a.__class__',
            'a.real',
            'open("x")',
            'eval("1")',
            'print(a)',
            '[x for x in a]',
            'lambda: 1',
            '"abc"',
            'a[0]',
            'b + 1',
            'min(a, key=abs)',
            'a if 1 else __import__("os")',
        ]
        for text in bad:
            with self.subTest(text=text):
                with self.assertRaises(ExprError):
                    compile_expr(text, {'a'})

    def test_import_statement_is_syntax_error(self):
        with self.assertRaises(ExprError):
            compile_expr('import os', set())

    def test_limits(self):
        with self.assertRaises(ExprError):
            compile_expr('1+' * 300 + '1', set())
        with self.assertRaises(ExprError):
            compile_expr('abs(' * 30 + '1' + ')' * 30, set())

    def test_no_inf_or_nan(self):
        self.assertEqual(evaluate('a / 0', {'a': 1}), 0.0)
        self.assertEqual(evaluate('exp(1000)', {}), evaluate('exp(60)', {}))
        with self.assertRaises(ExprError):
            evaluate('a ** 1000', {'a': 10})
        self.assertLessEqual(evaluate('a * a * a * a', {'a': 1e9}), 1e12)

    def test_compile_returns_ast(self):
        self.assertIsInstance(compile_expr('a + 1', {'a'}), ast.AST)


class ExprDosTests(SimpleTestCase):
    def test_nested_pow_is_bounded(self):
        text = '(((((9**64)**64)**64)**64)**64)'
        with self.assertRaises(ExprError):  # float overflow in the 3rd level is rejected
            evaluate(text, {})
        self.assertEqual(evaluate('(9**20) * (9**20)', {}), 1e12)  # clamped

    def test_huge_literal_is_expr_error(self):
        with self.assertRaises(ExprError):
            compile_expr('1' + '0' * 400 + ' + 1.0', set())
        with self.assertRaises(ExprError):
            evaluate('9' * 4000, {})

    def test_tower_pow_rejected(self):
        with self.assertRaises(ExprError):
            evaluate('9**9**9', {})

    def test_arity_errors_at_compile_time(self):
        for text in ('min(a)', 'min()', 'clamp(1)', 'abs(1, 2)', 'exp()', 'max(1)'):
            with self.subTest(text=text):
                with self.assertRaises(ExprError):
                    compile_expr(text, {'a'})

    def test_variable_exponent(self):
        with self.assertRaises(ExprError):
            evaluate('2 ** a', {'a': 1000})
        self.assertEqual(evaluate('2 ** a', {'a': 3}), 8.0)

    def test_deep_nesting(self):
        with self.assertRaises(ExprError):
            compile_expr('(' * 25 + '1' + ')' * 25 + '+' + '-' * 5000 + '1', set())
        with self.assertRaises(ExprError):
            compile_expr('-' * 100 + '1', set())

    def test_null_byte_and_non_finite_env(self):
        with self.assertRaises(ExprError):
            compile_expr('1 + \x00', set())
        with self.assertRaises(ExprError):
            evaluate('a + 1', {'a': float('inf')})

    def test_negative_base_fractional_exponent(self):
        self.assertEqual(evaluate('(0 - 8) ** 0.5', {}), 0.0)


class WorldPolicyTests(SimpleTestCase):
    def test_step_continues_after_bad_equation(self):
        d = {'vars': {'a': 1.0, 'b': 2.0, 'e': 3.0},
             'equations': {'a': '2 ** e', 'b': 'b + 1'}}
        w = World(d, 1)
        s = w.step({'e': 1000})
        self.assertEqual(s['a'], 1.0)  # bad equation: unchanged
        self.assertEqual(s['b'], 3.0)  # others still run
        self.assertEqual(w.tick, 1)

    def test_unknown_variable_equation_is_config_error(self):
        with self.assertRaises(WorldConfigError):
            World({'vars': {'a': 1}, 'equations': {'zzz': 'a + 1'}}, 1)

    def test_noise_on_unknown_variable_ignored(self):
        w = World({'vars': {'a': 1}, 'noise': {'zzz': 5.0}}, 1)
        self.assertEqual(w.step(), {'a': 1.0})

    def test_non_finite_and_bad_actions(self):
        w = World({'vars': {'a': 1.0, 'b': 1.0, 'c': 1.0}}, 1)
        s = w.step({'a': float('nan'), 'b': 'x', 'c': 1e30, 'zzz': 1})
        self.assertEqual(s['a'], 1.0)
        self.assertEqual(s['b'], 1.0)
        self.assertEqual(s['c'], 1e12)

    def test_noise_cannot_pass_limit(self):
        w = World({'vars': {'a': 1e12}, 'noise': {'a': 1e11}}, 3)
        for _ in range(5):
            self.assertLessEqual(w.step()['a'], 1e12)

    def test_null_seed_gives_stable_stream(self):
        a = RngStreams(None, session_id='sess-1').stream('noise').random()
        b = RngStreams(None, session_id='sess-1').stream('noise').random()
        c = RngStreams(None, session_id='sess-2').stream('noise').random()
        self.assertEqual(a, b)
        self.assertNotEqual(a, c)
        self.assertTrue(RngStreams(None, session_id='x').seed_derived)
        with self.assertRaises(ValueError):
            RngStreams(None)

    def test_world_with_null_seed(self):
        d = DEFINITION
        r1 = [World(d, None, session_id=9).step() for _ in range(1)]
        r2 = [World(d, None, session_id=9).step() for _ in range(1)]
        self.assertEqual(r1, r2)


class EngineVersionTests(TestCase):
    def test_flag_off_by_default(self):
        with override_settings():
            del settings.SIM_ENGINE_V2_ENABLED
            self.assertFalse(getattr(settings, 'SIM_ENGINE_V2_ENABLED', False))

    @override_settings(SIM_ENGINE_V2_ENABLED=False)
    def test_flag_override_off(self):
        self.assertFalse(settings.SIM_ENGINE_V2_ENABLED)

    def test_engine_version_default_is_1(self):
        self.assertEqual(SimulationTemplate._meta.get_field('engine_version').default, 1)
        f = SimulationSession._meta.get_field('engine_version')
        self.assertEqual(f.default, 1)
        self.assertTrue(SimulationSession._meta.get_field('seed').null)
