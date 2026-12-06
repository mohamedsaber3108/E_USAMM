"""P14 T4: practice graders (pure Python, no database)."""

from django.test import SimpleTestCase

from services.practice_graders import (
    GraderSpecError,
    build_mcq_options,
    grade_mcq_param,
    grade_multi_select,
    grade_numeric_calc,
    parse_number,
)

SHAPE = {"correct", "score", "per_part", "feedback_key"}
FORBIDDEN_KEYS = {"answer", "answer_key", "expected", "key", "tolerance", "tag", "distractors", "correct_ids"}


def walk(obj):
    """Every dict key and every leaf value, recursively."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield k
            yield from walk(v)
    elif isinstance(obj, (list, tuple, set)):
        for v in obj:
            yield from walk(v)
    else:
        yield obj


class NoKeyMixin:
    def assertShape(self, res, secrets=()):
        self.assertEqual(set(res), SHAPE)
        self.assertIsInstance(res["correct"], bool)
        self.assertIsInstance(res["score"], int)
        self.assertIsInstance(res["feedback_key"], str)
        leaves = list(walk(res))
        for k in leaves:
            if isinstance(k, str):
                self.assertNotIn(k, FORBIDDEN_KEYS)
        for secret in secrets:
            for leaf in leaves:
                if isinstance(leaf, bool):
                    continue
                self.assertNotEqual(str(leaf), str(secret))
                if isinstance(leaf, str) and len(str(secret)) > 2:
                    self.assertNotIn(str(secret), leaf)


MCQ = {
    "correct": "{a} percent",
    "distractors": [{"text": "{b} percent", "tag": "swap"}, "{c} percent", {"text": "none", "tag": "x"}],
}
MCQ_PARAMS = {"a": 12, "b": 21, "c": 120}


class McqParamTests(NoKeyMixin, SimpleTestCase):
    def right_id(self, seed):
        for o in build_mcq_options(MCQ, MCQ_PARAMS, seed):
            if o["text"] == "12 percent":
                return o["id"]

    def test_options_seeded_and_complete(self):
        a = build_mcq_options(MCQ, MCQ_PARAMS, 7)
        self.assertEqual(a, build_mcq_options(MCQ, MCQ_PARAMS, 7))
        self.assertEqual(sorted(o["text"] for o in a), ["12 percent", "120 percent", "21 percent", "none"])
        self.assertTrue(all(set(o) == {"id", "text"} for o in a))
        orders = {tuple(o["text"] for o in build_mcq_options(MCQ, MCQ_PARAMS, s)) for s in range(30)}
        self.assertGreater(len(orders), 1)

    def test_right_and_wrong(self):
        for seed in range(10):
            rid = self.right_id(seed)
            res = grade_mcq_param(MCQ, MCQ_PARAMS, seed, {"choice": rid})
            self.assertTrue(res["correct"])
            self.assertEqual(res["score"], 100)
            self.assertShape(res, secrets=["12 percent", "21 percent"])
            res = grade_mcq_param(MCQ, MCQ_PARAMS, seed, {"choice": str((rid + 1) % 4)})
            self.assertFalse(res["correct"])
            self.assertEqual(res["score"], 0)
            self.assertShape(res, secrets=["12 percent", "swap"])

    def test_bad_shape_empty_huge(self):
        for sub, fk in [
            (None, "bad_shape"), ([], "bad_shape"), ({}, "empty"), ({"choice": ""}, "empty"),
            ({"choice": True}, "bad_shape"), ({"choice": -1}, "bad_shape"), ({"choice": 4}, "bad_shape"),
            ({"choice": "abc"}, "bad_shape"), ({"choice": 1.5}, "bad_shape"),
            ({"choice": "1" * 100000}, "too_large"),
        ]:
            res = grade_mcq_param(MCQ, MCQ_PARAMS, 1, sub)
            self.assertFalse(res["correct"])
            self.assertEqual(res["feedback_key"], fk)
            self.assertShape(res)

    def test_bad_spec_raises(self):
        with self.assertRaises(GraderSpecError):
            build_mcq_options({"correct": "x", "distractors": []}, {}, 1)
        with self.assertRaises(GraderSpecError):
            build_mcq_options({"correct": "x", "distractors": ["x"]}, {}, 1)
        with self.assertRaises(GraderSpecError):
            build_mcq_options({"correct": "{zz}", "distractors": ["y"]}, {}, 1)
        with self.assertRaises(GraderSpecError):
            build_mcq_options(MCQ, MCQ_PARAMS, "seed")


MS = {"options": ["a", "b", "c", "d"], "correct": ["a", "c"]}


class MultiSelectTests(NoKeyMixin, SimpleTestCase):
    def test_exact(self):
        res = grade_multi_select(MS, {"selected": ["c", "a"]})
        self.assertTrue(res["correct"])
        self.assertEqual(res["score"], 100)
        self.assertEqual(res["feedback_key"], "correct")
        self.assertShape(res)

    def test_wrong(self):
        res = grade_multi_select(MS, {"selected": ["b", "d"]})
        self.assertFalse(res["correct"])
        self.assertEqual(res["score"], 0)
        self.assertEqual(res["feedback_key"], "incorrect")
        self.assertShape(res)

    def test_partial(self):
        res = grade_multi_select(MS, {"selected": ["a"]})
        self.assertEqual((res["correct"], res["score"], res["feedback_key"]), (False, 50, "partial"))
        self.assertEqual(res["per_part"], {})
        res = grade_multi_select(MS, {"selected": ["a"]}, include_per_part=True)
        self.assertEqual(res["per_part"], {"a": True, "b": True, "c": False, "d": True})
        self.assertShape(res)

    def test_default_result_has_no_per_option_marks(self):
        # Same wrong pick against two different keys: the results are equal, so
        # the learner learns nothing about which options are right.
        other = {"options": ["a", "b", "c", "d"], "correct": ["b", "d"]}
        sub = {"selected": ["a", "c"]}
        one = grade_multi_select(MS, sub)
        two = grade_multi_select(other, sub)
        self.assertEqual(one["per_part"], {})
        self.assertEqual(two["per_part"], {})
        self.assertEqual(grade_multi_select(MS, {"selected": ["a"]})["per_part"], {})
        self.assertEqual(grade_multi_select(MS, {"selected": ["b"]})["per_part"], {})

    def test_huge_int_selected(self):
        res = grade_multi_select(MS, {"selected": [10 ** 5000]})
        self.assertEqual((res["correct"], res["feedback_key"]), (False, "too_large"))

    def test_extra_pick_cuts_score(self):
        self.assertEqual(grade_multi_select(MS, {"selected": ["a", "c", "d"]})["score"], 50)
        self.assertEqual(grade_multi_select(MS, {"selected": ["a", "b"]})["score"], 0)

    def test_duplicates_in_submission_count_once(self):
        res = grade_multi_select(MS, {"selected": ["a", "a", "c"]})
        self.assertTrue(res["correct"])

    def test_numeric_ids_match_text_ids(self):
        spec = {"options": [1, 2, 3], "correct": [2]}
        self.assertTrue(grade_multi_select(spec, {"selected": ["2"]})["correct"])
        self.assertTrue(grade_multi_select(spec, {"selected": [2]})["correct"])

    def test_bad_shape_empty_huge(self):
        for sub, fk in [
            (None, "bad_shape"), ({}, "bad_shape"), ({"selected": "a"}, "bad_shape"),
            ({"selected": []}, "empty"), ({"selected": ["zzz"]}, "bad_shape"),
            ({"selected": [None]}, "bad_shape"), ({"selected": [True]}, "bad_shape"),
            ({"selected": ["a"] * 1000}, "too_large"), ({"selected": ["a" * 100000]}, "too_large"),
        ]:
            res = grade_multi_select(MS, sub)
            self.assertFalse(res["correct"])
            self.assertEqual(res["feedback_key"], fk)
            self.assertShape(res)

    def test_bad_spec_raises(self):
        for spec in [None, {}, {"options": ["a"], "correct": ["b"]}, {"options": ["a", "a"], "correct": ["a"]},
                     {"options": ["a"], "correct": []}]:
            with self.assertRaises(GraderSpecError):
                grade_multi_select(spec, {"selected": ["a"]})


def numeric(expr="a * b", **extra):
    spec = {"expression": expr}
    spec.update(extra)
    return spec


P = {"a": 5, "b": 2}  # expected 10


class NumericCalcTests(NoKeyMixin, SimpleTestCase):
    def test_right_and_wrong(self):
        res = grade_numeric_calc(numeric(), P, {"value": "10"})
        self.assertTrue(res["correct"])
        self.assertEqual(res["score"], 100)
        self.assertShape(res, secrets=[10, "10", "a * b"])
        res = grade_numeric_calc(numeric(), P, {"value": "11"})
        self.assertFalse(res["correct"])
        self.assertEqual(res["feedback_key"], "incorrect")
        self.assertShape(res, secrets=[10, "10"])

    def test_number_types(self):
        self.assertTrue(grade_numeric_calc(numeric(), P, {"value": 10})["correct"])
        self.assertTrue(grade_numeric_calc(numeric(), P, {"value": 10.0})["correct"])
        self.assertTrue(grade_numeric_calc(numeric(), P, {"value": " 10.00 "})["correct"])

    def test_abs_tolerance_edges(self):
        spec = numeric(tolerance={"abs": 0.01})
        self.assertTrue(grade_numeric_calc(spec, P, {"value": "10.01"})["correct"])
        self.assertTrue(grade_numeric_calc(spec, P, {"value": "9.99"})["correct"])
        self.assertFalse(grade_numeric_calc(spec, P, {"value": "10.011"})["correct"])
        self.assertFalse(grade_numeric_calc(spec, P, {"value": "9.989"})["correct"])

    def test_rel_tolerance_edges(self):
        spec = numeric(tolerance={"rel": 0.05})
        self.assertTrue(grade_numeric_calc(spec, P, {"value": "10.5"})["correct"])
        self.assertTrue(grade_numeric_calc(spec, P, {"value": "9.5"})["correct"])
        self.assertFalse(grade_numeric_calc(spec, P, {"value": "10.51"})["correct"])

    def test_default_is_exact(self):
        self.assertFalse(grade_numeric_calc(numeric("a / 3"), {"a": 1}, {"value": "0.33"})["correct"])

    def test_float_expected_edge(self):
        spec = numeric("a / b", tolerance={"abs": 0.001})
        self.assertTrue(grade_numeric_calc(spec, {"a": 1, "b": 3}, {"value": "0.3333"})["correct"])
        self.assertFalse(grade_numeric_calc(spec, {"a": 1, "b": 3}, {"value": "0.33"})["correct"])

    def test_decimal_comma_and_arabic_digits(self):
        spec = numeric("a / b", tolerance={"abs": 0.001})
        p = {"a": 25, "b": 2}  # 12.5
        for text in ["12,5", "12.5", "١٢٫٥", "١٢,٥", "۱۲.۵", "12٫5", "+12.5"]:
            self.assertTrue(grade_numeric_calc(spec, p, {"value": text})["correct"], text)
        self.assertTrue(grade_numeric_calc(numeric(), P, {"value": "١٠"})["correct"])
        self.assertTrue(grade_numeric_calc(numeric("a * b * 100"), P, {"value": "1,000"})["correct"] is False)
        self.assertTrue(grade_numeric_calc(numeric("a * b * 100"), P, {"value": "1,000.0"})["correct"])
        self.assertTrue(grade_numeric_calc(numeric("a * b * 100"), P, {"value": "1.000,0"})["correct"])
        self.assertTrue(grade_numeric_calc(numeric("a - 15"), P, {"value": "−10"})["correct"])

    def test_unit(self):
        spec = numeric(unit="USD")
        res = grade_numeric_calc(spec, P, {"value": "10", "unit": " usd "})
        self.assertTrue(res["correct"])
        self.assertEqual(res["per_part"], {"value": True, "unit": True})
        res = grade_numeric_calc(spec, P, {"value": "10", "unit": "EGP"})
        self.assertEqual((res["correct"], res["score"], res["feedback_key"]), (False, 50, "unit_wrong"))
        self.assertShape(res, secrets=["USD", 10])
        res = grade_numeric_calc(spec, P, {"value": "10"})
        self.assertEqual((res["correct"], res["score"]), (False, 50))
        res = grade_numeric_calc(spec, P, {"value": "9", "unit": "USD"})
        self.assertEqual((res["correct"], res["score"]), (False, 0))
        self.assertShape(res, secrets=["USD"])

    def test_unit_ignored_when_spec_has_none(self):
        res = grade_numeric_calc(numeric(), P, {"value": "10", "unit": "anything"})
        self.assertTrue(res["correct"])
        self.assertEqual(res["per_part"], {"value": True})

    def test_bad_shape_empty_huge(self):
        for sub, fk in [
            (None, "bad_shape"), ("10", "bad_shape"), ({}, "empty"), ({"value": ""}, "empty"),
            ({"value": "   "}, "empty"), ({"value": None}, "empty"), ({"value": "abc"}, "bad_shape"),
            ({"value": "nan"}, "bad_shape"), ({"value": "inf"}, "bad_shape"), ({"value": "1e5"}, "bad_shape"),
            ({"value": "1.2.3"}, "bad_shape"), ({"value": True}, "bad_shape"), ({"value": [10]}, "bad_shape"),
            ({"value": float("nan")}, "bad_shape"), ({"value": "9" * 100000}, "too_large"),
        ]:
            res = grade_numeric_calc(numeric(), P, sub)
            self.assertFalse(res["correct"], sub)
            self.assertEqual(res["feedback_key"], fk, sub)
            self.assertShape(res, secrets=[10])

    def test_huge_int_and_digit_string(self):
        for value in [10 ** 5000, -(10 ** 5000), "9" * 5000]:
            res = grade_numeric_calc(numeric(), P, {"value": value})
            self.assertFalse(res["correct"])
            self.assertEqual(res["feedback_key"], "too_large")
        self.assertIsNone(parse_number(10 ** 5000))

    def test_huge_int_mcq_choice(self):
        res = grade_mcq_param(MCQ, MCQ_PARAMS, 7, {"choice": 10 ** 5000})
        self.assertEqual((res["correct"], res["feedback_key"]), (False, "too_large"))

    def test_huge_unit_text(self):
        res = grade_numeric_calc(numeric(unit="USD"), P, {"value": "10", "unit": "U" * 100000})
        self.assertEqual(res["feedback_key"], "too_large")
        res = grade_numeric_calc(numeric(unit="USD"), P, {"value": "10", "unit": 5})
        self.assertEqual(res["feedback_key"], "bad_shape")

    def test_bad_spec_raises(self):
        for spec in [None, {}, numeric("a +"), numeric("zz"), numeric(tolerance="x"),
                     numeric(tolerance={"abs": -1}), numeric(tolerance={"rel": "x"}), numeric(unit=""),
                     numeric("a > 1")]:
            with self.assertRaises(GraderSpecError):
                grade_numeric_calc(spec, P, {"value": "10"})

    def test_parse_number(self):
        self.assertIsNone(parse_number(None))
        self.assertIsNone(parse_number("-"))
        self.assertIsNone(parse_number(float("inf")))
        self.assertEqual(str(parse_number("٣٫١٤")), "3.14")
