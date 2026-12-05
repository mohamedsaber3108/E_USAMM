"""P02 review lows: size caps, empty accepted answers, Arabic text, answer-key rule."""

import unicodedata

from django.test import SimpleTestCase

from services import card_variants as cv
from services.card_grading import InvalidAnswer, grade

FILL_AR = {"template": "{{b1}} هو", "answers": {"b1": ["كتاب"]}}
S = "x"


def _errs(variant, details):
    return cv.validate_details("quiz", variant, details)


class SizeCapTest(SimpleTestCase):
    def test_mcq_too_many_options_or_long_option(self):
        self.assertTrue(_errs("mcq", {"options": ["a"] * 51, "correctAnswer": 0}))
        self.assertTrue(_errs("mcq", {"options": ["a", S * 2001], "correctAnswer": 0}))
        self.assertEqual(_errs("mcq", {"options": ["a", S * 2000], "correctAnswer": 0}), [])

    def test_items_template_lines_caps(self):
        many = [{"id": f"i{n}", "text": "t"} for n in range(51)]
        self.assertTrue(_errs("order_steps", {"items": many, "correctOrder": [i["id"] for i in many]}))
        long_id = [{"id": S * 65, "text": "t"}, {"id": "b", "text": "t"}]
        self.assertTrue(_errs("order_steps", {"items": long_id, "correctOrder": [S * 65, "b"]}))
        self.assertTrue(_errs("fill_blank", {"template": "{{a}}" + S * 4001, "answers": {"a": ["x"]}}))
        self.assertTrue(_errs("spot_the_error", {"lines": ["a"] * 51, "errorIndexes": [0]}))
        self.assertTrue(_errs("spot_the_error", {"lines": ["a", S * 2001], "errorIndexes": [0]}))

    def test_accepted_answer_caps(self):
        self.assertTrue(_errs("fill_blank", {"template": "{{a}}", "answers": {"a": [S * 201]}}))
        self.assertTrue(_errs("fill_blank", {"template": "{{a}}", "answers": {"a": ["x"] * 21}}))

    def test_very_long_typed_answer_is_refused(self):
        with self.assertRaises(InvalidAnswer):
            grade(FILL_AR, "fill_blank", {"b1": "ك" * 501})
        self.assertFalse(grade(FILL_AR, "fill_blank", {"b1": "ك" * 500})["correct"])


class EmptyAcceptedTest(SimpleTestCase):
    def test_accepted_answer_empty_after_normalising_is_invalid(self):
        for bad in ("\u0640\u0640", "\u064e\u064f", "\u0301"):  # tatweel, tashkeel, accent only
            errs = _errs("fill_blank", {"template": "{{a}}", "answers": {"a": [bad]}})
            self.assertTrue(errs, repr(bad))


class ArabicTextTest(SimpleTestCase):
    def test_arabic_indic_digits_match_ascii(self):
        d = {"template": "{{a}}", "answers": {"a": ["123"]}}
        self.assertTrue(grade(d, "fill_blank", {"a": "١٢٣"})["correct"])
        d = {"template": "{{a}}", "answers": {"a": ["١٢٣"]}}
        self.assertTrue(grade(d, "fill_blank", {"a": "123"})["correct"])
        self.assertTrue(grade(d, "fill_blank", {"a": "۱۲۳"})["correct"])  # Persian digits

    def test_tatweel_is_ignored(self):
        self.assertTrue(grade(FILL_AR, "fill_blank", {"b1": "كـــتاب"})["correct"])

    def test_nfc_and_nfd_are_the_same(self):
        d = {"template": "{{a}}", "answers": {"a": ["café"]}}
        for form in ("NFC", "NFD"):
            got = unicodedata.normalize(form, "café")
            self.assertTrue(grade(d, "fill_blank", {"a": got})["correct"], form)

    def test_wrong_arabic_is_wrong(self):
        self.assertFalse(grade(FILL_AR, "fill_blank", {"b1": "كتب"})["correct"])


class AnswerKeyRuleTest(SimpleTestCase):
    # Variants that hold no answer data. Adding a variant means choosing a side here.
    NO_ANSWERS = {
        "concept", "visual_explainer", "worked_example", "case_study", "concept_map",
        "scenario", "sketch", "reflection", "debate", "peer_review", "ai_socratic",
        "flashcard_deck",
    }

    def test_every_variant_holding_answers_lists_server_only_keys(self):
        for (family, name), v in cv.VARIANTS.items():
            if name in self.NO_ANSWERS:
                continue
            self.assertTrue(v.server_only, f"{family}/{name} holds answers but lists no keys")

    def test_power_variants_with_answers_are_covered(self):
        self.assertIn("correctAnswer", cv.server_only_keys("power", "boss_challenge"))
        self.assertIn("correctAnswer", cv.server_only_keys("power", "skip_if_known"))
