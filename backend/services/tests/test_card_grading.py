"""P02 task 2: deterministic card grader (pure Python)."""

import json

from django.test import SimpleTestCase

from services.card_grading import InvalidAnswer, InvalidCardDetails, grade
from services.tests.test_card_variants import (
    CATEGORIZE, FILL, MATCH, MCQ, ORDER, PREDICT, SPOT,
)

KEYS = {"correct", "score", "per_option_feedback", "explanation", "next_step"}


def _text(result) -> str:
    return json.dumps(result, ensure_ascii=False)


class ShapeMixin:
    def assertShape(self, r):
        self.assertEqual(set(r), KEYS)
        self.assertNotIn("mastery_delta", r)
        self.assertEqual(set(r["next_step"]), {"type", "target_id", "hint"})
        self.assertGreaterEqual(r["score"], 0)
        self.assertLessEqual(r["score"], 1)


class McqTest(ShapeMixin, SimpleTestCase):
    def test_right(self):
        r = grade(MCQ, "mcq", 1)
        self.assertShape(r)
        self.assertTrue(r["correct"])
        self.assertEqual(r["score"], 1.0)
        self.assertEqual(r["next_step"]["type"], "continue")
        self.assertEqual(r["explanation"], "why b")

    def test_wrong_gets_text_for_picked_option_only(self):
        r = grade(MCQ, "", 2)  # blank variant = mcq
        self.assertShape(r)
        self.assertFalse(r["correct"])
        self.assertEqual(r["score"], 0.0)
        self.assertEqual(r["next_step"]["type"], "retry")
        picked = [p for p in r["per_option_feedback"] if p["selected"]]
        self.assertEqual([p["feedback"] for p in picked], ["not c"])
        others = [p for p in r["per_option_feedback"] if not p["selected"]]
        self.assertTrue(all(p["feedback"] is None for p in others))
        self.assertNotIn("not a", _text(r))
        self.assertNotIn("correctAnswer", _text(r))

    def test_legacy_card_without_feedback_list(self):
        d = {"options": ["x", "y"], "correctAnswer": 0}
        r = grade(d, "", 1)
        self.assertFalse(r["correct"])
        self.assertIsNone(r["explanation"])

    def test_bad_answer_shape(self):
        for bad in (None, "1", 1.0, True, [1], {"a": 1}, -1, 4):
            with self.subTest(bad=bad):
                with self.assertRaises(InvalidAnswer):
                    grade(MCQ, "mcq", bad)


class OrderStepsTest(ShapeMixin, SimpleTestCase):
    def test_right(self):
        r = grade(ORDER, "order_steps", ["s2", "s1", "s3"])
        self.assertShape(r)
        self.assertTrue(r["correct"])

    def test_partial(self):
        r = grade(ORDER, "order_steps", ["s1", "s2", "s3"])  # only s3 in place
        self.assertFalse(r["correct"])
        self.assertAlmostEqual(r["score"], 0.3333, places=3)
        self.assertEqual([p["in_place"] for p in r["per_option_feedback"]], [False, False, True])

    def test_wrong(self):
        r = grade(ORDER, "order_steps", ["s3", "s2", "s1"])
        self.assertEqual(r["score"], 0.0)

    def test_bad_answer_shape(self):
        for bad in (None, "s1", ["s1", "s2"], ["s1", "s1", "s3"], ["s1", "s2", "zz"],
                    [1, 2, 3], {"s1": 1}):
            with self.subTest(bad=bad):
                with self.assertRaises(InvalidAnswer):
                    grade(ORDER, "order_steps", bad)

    def test_no_key_in_output(self):
        r = grade(ORDER, "order_steps", ["s1", "s2", "s3"])
        self.assertNotIn("correctOrder", _text(r))


class MatchTest(ShapeMixin, SimpleTestCase):
    def test_right(self):
        r = grade(MATCH, "match", {"l1": "r2", "l2": "r1"})
        self.assertShape(r)
        self.assertTrue(r["correct"])

    def test_partial(self):
        r = grade(MATCH, "match", {"l1": "r2", "l2": "r2"})
        self.assertEqual(r["score"], 0.5)
        self.assertFalse(r["correct"])
        self.assertEqual({p["left_id"]: p["correct"] for p in r["per_option_feedback"]},
                         {"l1": True, "l2": False})

    def test_missing_pair_counts_wrong(self):
        r = grade(MATCH, "match", {"l1": "r2"})
        self.assertEqual(r["score"], 0.5)

    def test_wrong(self):
        r = grade(MATCH, "match", {"l1": "r1", "l2": "r2"})
        self.assertEqual(r["score"], 0.0)
        self.assertNotIn("correctPairs", _text(r))

    def test_bad_answer_shape(self):
        for bad in (None, [], [["l1", "r1"]], {"zz": "r1"}, {"l1": "zz"}, {"l1": 1}):
            with self.subTest(bad=bad):
                with self.assertRaises(InvalidAnswer):
                    grade(MATCH, "match", bad)


class CategorizeTest(ShapeMixin, SimpleTestCase):
    def test_right(self):
        r = grade(CATEGORIZE, "categorize", {"i1": "c1", "i2": "c2"})
        self.assertShape(r)
        self.assertTrue(r["correct"])

    def test_partial_and_wrong(self):
        self.assertEqual(grade(CATEGORIZE, "categorize", {"i1": "c1", "i2": "c1"})["score"], 0.5)
        r = grade(CATEGORIZE, "categorize", {"i1": "c2", "i2": "c1"})
        self.assertEqual(r["score"], 0.0)
        self.assertNotIn("correctMapping", _text(r))

    def test_bad_answer_shape(self):
        for bad in (None, ["i1"], {"i1": "zz"}, {"zz": "c1"}, {"i1": 5}):
            with self.subTest(bad=bad):
                with self.assertRaises(InvalidAnswer):
                    grade(CATEGORIZE, "categorize", bad)


class FillBlankTest(ShapeMixin, SimpleTestCase):
    def test_right_with_alternative_and_loose_text(self):
        r = grade(FILL, "fill_blank", {"b1": "  CAT ", "b2": "Hound"})
        self.assertShape(r)
        self.assertTrue(r["correct"])

    def test_partial(self):
        r = grade(FILL, "fill_blank", {"b1": "cat", "b2": "fish"})
        self.assertEqual(r["score"], 0.5)
        self.assertFalse(r["correct"])

    def test_empty_answer_is_zero(self):
        r = grade(FILL, "fill_blank", {})
        self.assertEqual(r["score"], 0.0)

    def test_case_sensitive(self):
        d = dict(FILL, caseSensitive=True)
        self.assertEqual(grade(d, "fill_blank", {"b1": "Cat", "b2": "dog"})["score"], 0.5)

    def test_arabic_diacritics_ignored(self):
        d = {"template": "{{b1}}", "answers": {"b1": ["كتاب"]}}
        self.assertTrue(grade(d, "fill_blank", {"b1": "كِتَاب"})["correct"])

    def test_no_key_in_output(self):
        r = grade(FILL, "fill_blank", {"b1": "x", "b2": "y"})
        text = _text(r)
        for secret in ("cat", "dog", "hound", "answers"):
            self.assertNotIn(secret, text.lower().replace("category", ""))

    def test_bad_answer_shape(self):
        for bad in (None, "cat", ["cat"], {"zz": "x"}, {"b1": 5}):
            with self.subTest(bad=bad):
                with self.assertRaises(InvalidAnswer):
                    grade(FILL, "fill_blank", bad)


class SpotTheErrorTest(ShapeMixin, SimpleTestCase):
    def test_right(self):
        r = grade(SPOT, "spot_the_error", [1])
        self.assertShape(r)
        self.assertTrue(r["correct"])

    def test_wrong(self):
        r = grade(SPOT, "spot_the_error", [0])
        self.assertEqual(r["score"], 0.0)
        self.assertNotIn("errorIndexes", _text(r))

    def test_partial_with_two_errors(self):
        d = dict(SPOT, errorIndexes=[0, 1])
        self.assertEqual(grade(d, "spot_the_error", [0])["score"], 0.5)
        # a wrong pick cancels a hit
        self.assertEqual(grade(d, "spot_the_error", [0, 2])["score"], 0.0)
        # picking every line is not a free win
        self.assertFalse(grade(SPOT, "spot_the_error", [0, 1, 2])["correct"])

    def test_empty_pick_is_zero(self):
        self.assertEqual(grade(SPOT, "spot_the_error", [])["score"], 0.0)

    def test_bad_answer_shape(self):
        for bad in (None, 1, "1", [9], [-1], [1, 1], ["1"], [True]):
            with self.subTest(bad=bad):
                with self.assertRaises(InvalidAnswer):
                    grade(SPOT, "spot_the_error", bad)


class RefusalTest(SimpleTestCase):
    def test_predict_is_ungraded(self):
        with self.assertRaises(InvalidCardDetails):
            grade(PREDICT, "predict", 0)

    def test_unknown_or_non_quiz_variant(self):
        for v in ("concept", "nope", "short_answer"):
            with self.assertRaises(InvalidCardDetails):
                grade(MCQ, v, 0)

    def test_invalid_card_details(self):
        with self.assertRaises(InvalidCardDetails):
            grade({"options": ["a"], "correctAnswer": 0}, "mcq", 0)

    def test_deterministic(self):
        a = grade(ORDER, "order_steps", ["s1", "s2", "s3"])
        b = grade(ORDER, "order_steps", ["s1", "s2", "s3"])
        self.assertEqual(a, b)

    def test_card_details_not_mutated(self):
        import copy
        before = copy.deepcopy(MATCH)
        grade(MATCH, "match", {"l1": "r2"})
        self.assertEqual(MATCH, before)
