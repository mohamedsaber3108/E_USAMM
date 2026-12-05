"""P02 task 1: card variant registry and details validators (pure Python)."""

import copy

from django.test import SimpleTestCase

from services import card_variants as cv

MCQ = {
    "options": ["a", "b", "c", "d"],
    "correctAnswer": 1,
    "explanation": "why b",
    "wrongAnswerExplanations": ["not a", "not c", "not d"],
}
ORDER = {
    "items": [{"id": "s1", "text": "one"}, {"id": "s2", "text": "two"}, {"id": "s3", "text": "three"}],
    "correctOrder": ["s2", "s1", "s3"],
}
MATCH = {
    "left": [{"id": "l1", "text": "x"}, {"id": "l2", "text": "y"}],
    "right": [{"id": "r1", "text": "X"}, {"id": "r2", "text": "Y"}],
    "correctPairs": {"l1": "r2", "l2": "r1"},
}
CATEGORIZE = {
    "categories": [{"id": "c1", "text": "A"}, {"id": "c2", "text": "B"}],
    "items": [{"id": "i1", "text": "p"}, {"id": "i2", "text": "q"}],
    "correctMapping": {"i1": "c1", "i2": "c2"},
}
FILL = {"template": "A {{b1}} and a {{b2}}.", "answers": {"b1": ["cat"], "b2": ["dog", "hound"]}}
SPOT = {"lines": ["x = 1", "y = x +", "print(y)"], "errorIndexes": [1]}
PREDICT = {"prompt": "What prints?", "options": ["1", "2"], "outcome": "2"}
CONCEPT = {"explanation": "text", "example": "e", "whyItMatters": "w"}

VALID = [
    ("knowledge", "", CONCEPT),
    ("knowledge", "concept", CONCEPT),
    ("quiz", "", MCQ),
    ("quiz", "mcq", MCQ),
    ("quiz", "order_steps", ORDER),
    ("quiz", "match", MATCH),
    ("quiz", "categorize", CATEGORIZE),
    ("quiz", "fill_blank", FILL),
    ("quiz", "spot_the_error", SPOT),
    ("quiz", "predict", PREDICT),
]


def _with(base, **changes):
    d = copy.deepcopy(base)
    d.update(changes)
    return d


class ValidDetailsTest(SimpleTestCase):
    def test_valid_per_variant(self):
        for family, variant, details in VALID:
            with self.subTest(variant=variant or family):
                self.assertEqual(cv.validate_details(family, variant, details), [])

    def test_same_schema_for_arabic_details(self):
        ar = _with(MCQ, options=["أ", "ب", "ج", "د"], explanation="لأن ب",
                   wrongAnswerExplanations=["ليس أ", "ليس ج", "ليس د"])
        self.assertEqual(cv.validate_details("quiz", "mcq", ar), [])
        bad = _with(ar, correctAnswer=9)
        self.assertTrue(cv.validate_details("quiz", "mcq", bad))


class InvalidDetailsTest(SimpleTestCase):
    def assertInvalid(self, family, variant, details):
        self.assertTrue(cv.validate_details(family, variant, details), details)

    def test_not_an_object(self):
        for family, variant, _ in VALID:
            self.assertInvalid(family, variant, "text")
            self.assertInvalid(family, variant, None)

    def test_concept(self):
        self.assertInvalid("knowledge", "concept", {})
        self.assertInvalid("knowledge", "concept", {"explanation": 5})

    def test_mcq(self):
        self.assertInvalid("quiz", "mcq", _with(MCQ, correctAnswer=4))
        self.assertInvalid("quiz", "mcq", _with(MCQ, correctAnswer=True))
        self.assertInvalid("quiz", "mcq", _with(MCQ, correctAnswer="1"))
        self.assertInvalid("quiz", "mcq", _with(MCQ, options=["only"]))
        self.assertInvalid("quiz", "mcq", _with(MCQ, options=["a", "", "c", "d"]))
        self.assertInvalid("quiz", "mcq", _with(MCQ, wrongAnswerExplanations=["x"]))

    def test_order_steps(self):
        self.assertInvalid("quiz", "order_steps", _with(ORDER, correctOrder=["s1", "s2"]))
        self.assertInvalid("quiz", "order_steps", _with(ORDER, correctOrder=["s1", "s1", "s3"]))
        self.assertInvalid("quiz", "order_steps", _with(ORDER, items=ORDER["items"][:1]))
        dup = [{"id": "s1", "text": "a"}, {"id": "s1", "text": "b"}]
        self.assertInvalid("quiz", "order_steps", _with(ORDER, items=dup))

    def test_match(self):
        self.assertInvalid("quiz", "match", _with(MATCH, correctPairs={"l1": "r2"}))
        self.assertInvalid("quiz", "match", _with(MATCH, correctPairs={"l1": "zz", "l2": "r1"}))
        self.assertInvalid("quiz", "match", _with(MATCH, correctPairs={}))

    def test_categorize(self):
        self.assertInvalid("quiz", "categorize", _with(CATEGORIZE, correctMapping={"i1": "c1"}))
        self.assertInvalid("quiz", "categorize",
                           _with(CATEGORIZE, correctMapping={"i1": "c1", "i2": "nope"}))

    def test_fill_blank(self):
        self.assertInvalid("quiz", "fill_blank", _with(FILL, template="no blanks"))
        self.assertInvalid("quiz", "fill_blank", _with(FILL, answers={"b1": ["cat"]}))
        self.assertInvalid("quiz", "fill_blank", _with(FILL, answers={"b1": [], "b2": ["x"]}))
        self.assertInvalid("quiz", "fill_blank", _with(FILL, caseSensitive="yes"))

    def test_spot_the_error(self):
        self.assertInvalid("quiz", "spot_the_error", _with(SPOT, errorIndexes=[7]))
        self.assertInvalid("quiz", "spot_the_error", _with(SPOT, errorIndexes=[]))
        self.assertInvalid("quiz", "spot_the_error", _with(SPOT, errorIndexes=[1, 1]))
        self.assertInvalid("quiz", "spot_the_error", _with(SPOT, lines=["one"]))

    def test_predict(self):
        self.assertInvalid("quiz", "predict", _with(PREDICT, prompt=""))
        self.assertInvalid("quiz", "predict", _with(PREDICT, options="1,2"))

    def test_unknown_family_or_variant(self):
        self.assertInvalid("nope", "", {})
        self.assertInvalid("quiz", "nope", {})


class LegacyShapesTest(SimpleTestCase):
    """Shapes taken from seed_c37 and the course generators."""

    def test_seed_knowledge_card(self):
        details = {
            "explanation": "Function declaration ...",
            "example": "Closures power ...",
            "whyItMatters": "Understanding closures ...",
        }
        self.assertEqual(cv.validate_details("knowledge", "", details), [])

    def test_seed_quiz_without_wrong_explanations(self):
        details = {
            "options": ["local, local", "global, global", "local, global", "local, undefined"],
            "correctAnswer": 2,
            "explanation": "Inside test() ...",
        }
        self.assertEqual(cv.validate_details("quiz", "", details), [])

    def test_generator_quiz_with_n_minus_1_explanations(self):
        details = {
            "options": ["A", "B", "C", "D"],
            "correctAnswer": 1,
            "explanation": "B is right",
            "wrongAnswerExplanations": ["A wrong", "C wrong", "D wrong"],
        }
        self.assertEqual(cv.validate_details("quiz", "", details), [])

    def test_seed_action_and_discussion_cards(self):
        action = {"timeLimit": "30 minutes", "expectedOutput": "Working HTML", "instructorTip": "x"}
        self.assertEqual(cv.validate_details("action", "", action), [])
        disc = {"discussionGoal": "g", "followUp": "f"}
        self.assertEqual(cv.validate_details("discussion", "", disc), [])


class RegistryTest(SimpleTestCase):
    def test_blank_variant_is_family_default(self):
        self.assertEqual(cv.resolve_variant("knowledge", ""), "concept")
        self.assertEqual(cv.resolve_variant("quiz", None), "mcq")
        for family in cv.FAMILIES:
            self.assertIn(cv.resolve_variant(family, ""), [n for (f, n) in cv.VARIANTS if f == family])

    def test_unknown_raises(self):
        with self.assertRaises(ValueError):
            cv.resolve_variant("quiz", "concept")
        with self.assertRaises(ValueError):
            cv.resolve_variant("nope", "")

    def test_icap_levels_valid(self):
        for (family, name) in cv.VARIANTS:
            self.assertIn(cv.icap_level(family, name), cv.ICAP_LEVELS)
        self.assertEqual(cv.icap_level("knowledge", ""), "passive")
        self.assertEqual(cv.icap_level("quiz", "mcq"), "active")

    def test_server_only_keys_name_the_answer_keys(self):
        self.assertIn("correctAnswer", cv.server_only_keys("quiz", ""))
        self.assertIn("correctOrder", cv.server_only_keys("quiz", "order_steps"))
        self.assertIn("correctPairs", cv.server_only_keys("quiz", "match"))
        self.assertIn("correctMapping", cv.server_only_keys("quiz", "categorize"))
        self.assertIn("answers", cv.server_only_keys("quiz", "fill_blank"))
        self.assertIn("errorIndexes", cv.server_only_keys("quiz", "spot_the_error"))
        self.assertIn("solution", cv.server_only_keys("action", "code_challenge"))
        self.assertIn("rubric", cv.server_only_keys("action", "build_artifact"))
        self.assertEqual(cv.server_only_keys("knowledge", ""), ())

    def test_every_graded_validator_key_is_server_only(self):
        # Each answer key a validator requires must be in the strip list.
        keys = {
            "order_steps": "correctOrder", "match": "correctPairs",
            "categorize": "correctMapping", "fill_blank": "answers",
            "spot_the_error": "errorIndexes", "mcq": "correctAnswer",
        }
        for variant, key in keys.items():
            self.assertIn(key, cv.server_only_keys("quiz", variant))


class NormalizeFeedbackTest(SimpleTestCase):
    def test_n_minus_1_gets_none_at_correct_index(self):
        out = cv.normalize_options_feedback(MCQ)
        self.assertEqual(out, ["not a", None, "not c", "not d"])

    def test_correct_first_and_last(self):
        d = _with(MCQ, correctAnswer=0)
        self.assertEqual(cv.normalize_options_feedback(d), [None, "not a", "not c", "not d"])
        d = _with(MCQ, correctAnswer=3)
        self.assertEqual(cv.normalize_options_feedback(d), ["not a", "not c", "not d", None])

    def test_n_entries_kept(self):
        d = _with(MCQ, wrongAnswerExplanations=["a", None, "c", "d"])
        self.assertEqual(cv.normalize_options_feedback(d), ["a", None, "c", "d"])

    def test_missing_gives_all_none(self):
        d = {"options": ["a", "b"], "correctAnswer": 0}
        self.assertEqual(cv.normalize_options_feedback(d), [None, None])

    def test_bad_length_raises(self):
        with self.assertRaises(ValueError):
            cv.normalize_options_feedback(_with(MCQ, wrongAnswerExplanations=["x"]))

    def test_input_not_mutated(self):
        d = copy.deepcopy(MCQ)
        cv.normalize_options_feedback(d)
        self.assertEqual(d, MCQ)
