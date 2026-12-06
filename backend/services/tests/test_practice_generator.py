"""P14 task 3: practice generator (pure Python, no database)."""

from django.test import SimpleTestCase

from services.practice_generator import (
    ConstraintError, ExpressionError, SchemaError, evaluate_expression,
    generate_instance, make_seed,
)

SCHEMA = [
    {"name": "spend", "kind": "int", "min": 100, "max": 900},
    {"name": "rate", "kind": "decimal", "min": "0.5", "max": "3.0", "step": "0.25"},
    {"name": "channel", "kind": "choice", "values": ["Email", "Search", "Social"]},
]
STEM = "Spend {spend} on {channel} at ROAS {rate}."
STEM_AR = "أنفقت {spend} على {channel} بعائد {rate}."


def gen(user=1, tpl=7, attempt=1, **kw):
    args = dict(
        template_id=tpl, user_id=user, attempt_no=attempt, param_schema=SCHEMA,
        constraints=["spend > 150"], stem=STEM, stem_ar=STEM_AR,
    )
    args.update(kw)
    return generate_instance(**args)


class DeterminismTests(SimpleTestCase):
    def test_same_seed_same_instance(self):
        self.assertEqual(gen(), gen())

    def test_seed_is_sha256_of_triple(self):
        self.assertEqual(make_seed(1, 7, 1), make_seed(1, 7, 1))
        self.assertNotEqual(make_seed(1, 7, 1), make_seed(1, 7, 2))
        self.assertNotEqual(make_seed(1, 7, 1), make_seed(7, 1, 1))
        self.assertNotEqual(make_seed("1", "27", 1), make_seed("12", "7", 1))

    def test_users_differ_over_100_seeds(self):
        stems = {gen(user=u)["stem"] for u in range(100)}
        self.assertGreater(len(stems), 50)

    def test_attempts_differ(self):
        self.assertGreater(len({gen(attempt=a)["stem"] for a in range(1, 40)}), 10)

    def test_constraint_always_holds(self):
        for u in range(100):
            self.assertGreater(gen(user=u)["params"]["spend"], 150)


class RenderTests(SimpleTestCase):
    def test_both_languages_filled(self):
        r = gen()
        for text in (r["stem"], r["stem_ar"]):
            self.assertNotIn("{", text)
        self.assertIn(str(r["params"]["spend"]), r["stem_ar"])
        self.assertIn(r["params"]["channel"], r["stem"])

    def test_decimal_keeps_places_and_step(self):
        for u in range(60):
            r = gen(user=u)
            rate = r["params"]["rate"]
            self.assertTrue(0.5 <= rate <= 3.0)
            self.assertEqual((rate * 4) % 1, 0)
            self.assertIn("{:.2f}".format(rate), r["stem"])

    def test_missing_slot_fails(self):
        with self.assertRaises(SchemaError):
            gen(stem="Hello {nope}")
        with self.assertRaises(SchemaError):
            gen(stem_ar="مرحبا {nope}")

    def test_empty_stem_fails(self):
        with self.assertRaises(SchemaError):
            gen(stem="  ")


class ConstraintTests(SimpleTestCase):
    def test_impossible_constraint_fails_clearly(self):
        with self.assertRaises(ConstraintError) as cm:
            gen(constraints=["spend > 5000"], max_tries=5)
        self.assertIn("5 tries", str(cm.exception))

    def test_retry_finds_a_valid_draw(self):
        r = gen(constraints=["spend > 880"], max_tries=1000)
        self.assertGreater(r["params"]["spend"], 880)
        self.assertGreater(r["tries"], 1)

    def test_no_constraints_ok(self):
        self.assertEqual(gen(constraints=[])["tries"], 1)

    def test_non_bool_constraint_is_not_a_pass(self):
        with self.assertRaises(ConstraintError):
            gen(constraints=["spend + 1"], max_tries=3)

    def test_bad_constraint_expression(self):
        with self.assertRaises(ExpressionError):
            gen(constraints=["ghost > 1"])


class SchemaTests(SimpleTestCase):
    def check_bad(self, schema):
        with self.assertRaises(SchemaError):
            gen(param_schema=schema, constraints=[], stem="x", stem_ar="y")

    def test_bad_schemas(self):
        self.check_bad([])
        self.check_bad("nope")
        self.check_bad([{"name": "a", "kind": "int", "min": 5, "max": 1}])
        self.check_bad([{"name": "a", "kind": "int", "min": 1.5, "max": 3}])
        self.check_bad([{"name": "a", "kind": "int", "min": True, "max": 3}])
        self.check_bad([{"name": "a", "kind": "decimal", "min": 0, "max": 1, "step": 0}])
        self.check_bad([{"name": "a", "kind": "decimal", "min": 0, "max": 10 ** 9, "step": "0.0001"}])
        self.check_bad([{"name": "a", "kind": "choice", "values": []}])
        self.check_bad([{"name": "a", "kind": "choice", "values": [[1]]}])
        self.check_bad([{"name": "a", "kind": "choice", "values": ["x" * 65]}])
        self.check_bad([{"name": "a", "kind": "weird"}])
        self.check_bad([{"name": "__x", "kind": "int", "min": 1, "max": 2}])
        self.check_bad([{"name": "a.b", "kind": "int", "min": 1, "max": 2}])
        self.check_bad([{"name": "abs", "kind": "int", "min": 1, "max": 2}])
        self.check_bad([{"name": "a", "kind": "int", "min": 1, "max": 2}] * 2)

    def test_single_value_range(self):
        r = gen(param_schema=[{"name": "a", "kind": "int", "min": 4, "max": 4}],
                constraints=["a == 4"], stem="{a}", stem_ar="{a}")
        self.assertEqual(r["stem"], "4")


class EvaluatorAllowedTests(SimpleTestCase):
    def test_allowed(self):
        env = {"a": 6, "b": 4, "x": 2.5}
        cases = {
            "a + b * 2": 14, "a / b": 1.5, "a // b": 1, "a % b": 2,
            "a ** 2": 36, "-a": -6, "abs(-3)": 3, "round(x * 3, 1)": 7.5,
            "min(a, b)": 4, "max(a, b, 9)": 9, "a > b and b > 1": True,
            "not (a < b)": True, "1 < b < a": True, "a ** -1 > 0": True,
            "2 ** 32": 4294967296,
        }
        for expr, want in cases.items():
            self.assertEqual(evaluate_expression(expr, env), want, expr)

    def test_short_string_compare(self):
        self.assertTrue(evaluate_expression("c == 'ab'", {"c": "ab"}))


class EvaluatorRejectTests(SimpleTestCase):
    def reject(self, expr, env=None):
        with self.assertRaises(ExpressionError, msg=expr):
            evaluate_expression(expr, env if env is not None else {"a": 3, "s": "hi"})

    def test_unknown_names(self):
        for e in ("zzz", "a + zzz", "__import__", "__builtins__", "True1", "None"):
            self.reject(e)

    def test_calls_outside_whitelist(self):
        for e in ("print(1)", "len(s)", "open('x')", "__import__('os')", "eval('1')",
                  "exec('1')", "pow(2, 3)", "sum(a)", "abs()", "abs(a, a)",
                  "round(a, b=1)", "abs(a)(1)", "(lambda: 1)()", "max()",
                  "round(1, 2, 3)", "round(1.234, 99)", "max(s, s)"):
            self.reject(e)

    def test_attribute_and_dunder(self):
        for e in ("a.real", "s.upper()", "a.__class__", "().__class__.__bases__",
                  "s.__len__", "[].__class__", "__class__", "a.__class__.__mro__"):
            self.reject(e)

    def test_other_syntax(self):
        for e in ("[a]", "[x for x in a]", "{a: 1}", "a[0]", "s[0]", "(a, 1)", "lambda: 1",
                  "a if a else 1", "a := 1", "f'{a}'", "a in s", "a is a", "a @ a",
                  "a << 2", "a & 1", "~a", "await a", "1; 2", "a = 1", "1j", "b'x'",
                  "...", "a +", "", "   ", "(" * 300 + "1" + ")" * 300):
            self.reject(e)

    def test_huge_exponent(self):
        for e in ("2 ** 1000000", "9 ** 9 ** 9", "10 ** 33", "a ** 33", "2 ** -33",
                  "2.5 ** 1000", "99999 ** 32", "(-2) ** 40 ** 2"):
            self.reject(e)

    def test_huge_numbers(self):
        for e in ("10 ** 30", "1000000000000000000", "999999999999 * 999999999999",
                  "1e308 * 10", "1e300", "1e999"):
            self.reject(e)

    def test_arithmetic_errors(self):
        for e in ("1 / 0", "1 // 0", "1 % 0", "0 ** -1", "(-8) ** 0.5"):
            self.reject(e)

    def test_string_limits(self):
        self.reject("'" + "a" * 65 + "'")
        self.reject("s * 10")
        self.reject("s + s")
        self.reject("a", {"a": 3, "b": 1} and {})
        self.assertEqual(evaluate_expression("'" + "a" * 64 + "'", {}), "a" * 64)

    def test_length_and_node_limits(self):
        self.reject("1 + " * 120 + "1")
        self.reject("a + " * 40 + "a")

    def test_not_a_string(self):
        for e in (None, 5, b"1", ["1"]):
            self.reject(e)
