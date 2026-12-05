import ast

from django.conf import settings
from django.test import SimpleTestCase, TestCase
from django.contrib.auth import get_user_model

from api.simulations.engine.core.expr import ExprError, evaluate, compile_expr
from api.simulations.engine.core.rng import RngStreams
from api.simulations.engine.core.world import World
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


class EngineVersionTests(TestCase):
    def test_flag_off_by_default(self):
        self.assertFalse(getattr(settings, 'SIM_ENGINE_V2_ENABLED', False))

    def test_engine_version_default_is_1(self):
        self.assertEqual(SimulationTemplate._meta.get_field('engine_version').default, 1)
        f = SimulationSession._meta.get_field('engine_version')
        self.assertEqual(f.default, 1)
        self.assertTrue(SimulationSession._meta.get_field('seed').null)
