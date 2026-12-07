"""P04-S2-T11: expression linter and author spec."""
import json
from pathlib import Path

from django.test import SimpleTestCase

from api.simulations.engine.core import lint

FIXTURE = Path(__file__).parent / 'engine' / 'fixtures' / 'marketing_budget_v2.json'


class LinterTests(SimpleTestCase):
    NAMES = ['cash', 'price']

    def test_good_expression(self):
        res = lint.lint_expression('max(cash * 0.1, price)', self.NAMES)
        self.assertTrue(res['ok'])
        self.assertEqual(res['errors'], [])

    def test_rejects_non_whitelisted_names_all_at_once(self):
        res = lint.lint_expression('cash + foo * bar', self.NAMES)
        self.assertFalse(res['ok'])
        self.assertEqual(res['unknown_names'], ['bar', 'foo'])
        self.assertIn('unknown name: foo', res['errors'])

    def test_rejects_unsafe_forms(self):
        for bad in ('__import__("os")', 'cash.real', 'open(1)', '(lambda: 1)()', '[1]', '"a"', 'cash +', '', 'min(1)'):
            self.assertFalse(lint.lint_expression(bad, self.NAMES)['ok'], bad)

    def test_function_names_are_not_unknown_names(self):
        self.assertEqual(lint.lint_expression('sigmoid(cash)', self.NAMES)['unknown_names'], [])

    def test_lint_definition_lists_only_failures(self):
        d = {'vars': {'a': 1, 'b': 2}, 'equations': {'a': 'b + 1', 'b': 'zzz * 2'}}
        out = lint.lint_definition(d)
        self.assertEqual(list(out), ['equations.b'])
        ref = json.loads(FIXTURE.read_text())
        self.assertEqual(lint.lint_definition(ref['definition']), {})

    def test_author_spec_lists_engine_functions(self):
        spec = lint.author_spec()
        self.assertEqual(set(spec['functions']), {'min', 'max', 'clamp', 'abs', 'sigmoid', 'log', 'exp'})
        json.dumps(spec)
