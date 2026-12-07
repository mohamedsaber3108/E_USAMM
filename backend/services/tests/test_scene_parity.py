import copy
from decimal import Decimal

from django.test import SimpleTestCase

from services import scene_parity as sp
from services.tests.test_card_grammar import good_spec


def failed(results, check=None):
    return [r for r in results if r["status"] == "fail" and (check is None or r["check"] == check)]


class ParityTests(SimpleTestCase):
    def test_good_spec_passes_and_meaning_is_not_run(self):
        res = sp.check_parity(good_spec(), glossary=[])
        self.assertEqual(failed(res), [])
        self.assertEqual([r["check"] for r in res if r["status"] == "not_run"], ["meaning"])

    def test_not_run_is_never_a_pass(self):
        s = sp.summarize(sp.check_parity(good_spec()))
        self.assertEqual(s["not_run"], 2)  # glossary (none given) and meaning
        self.assertFalse(s["complete"])
        self.assertEqual(s["fail"], 0)

    def test_counts_fail_when_a_language_is_missing(self):
        spec = good_spec()
        spec["elements"][1]["label"]["ar"] = ""
        self.assertTrue(failed(sp.check_parity(spec), "element_count"))
        self.assertTrue(failed(sp.check_parity(spec), "label_count"))
        spec = good_spec()
        spec["beats"][2]["text"]["ar"] = ""
        self.assertTrue(failed(sp.check_parity(spec), "beat_count"))

    def test_length_ratio_edges(self):
        spec = good_spec()
        spec["beats"][3]["text"] = {"en": "a" * 10, "ar": "ب" * 8}
        self.assertEqual(failed(sp.check_parity(spec), "length_ratio"), [])
        spec["beats"][3]["text"]["ar"] = "ب" * 15
        self.assertEqual(failed(sp.check_parity(spec), "length_ratio"), [])
        spec["beats"][3]["text"]["ar"] = "ب" * 7
        self.assertEqual(len(failed(sp.check_parity(spec), "length_ratio")), 1)
        spec["beats"][3]["text"]["ar"] = "ب" * 16
        self.assertEqual(len(failed(sp.check_parity(spec), "length_ratio")), 1)

    def test_numbers_compare_by_value_across_digit_sets(self):
        spec = good_spec()
        spec["beats"][2]["text"] = {"en": "It takes 3.5 seconds and 1,000 hits.", "ar": "يستغرق ٣٫٥ ثانية و١٬٠٠٠ إصابة."}
        self.assertEqual(failed(sp.check_parity(spec), "numbers"), [])
        spec["beats"][2]["text"]["ar"] = "يستغرق ٤ ثانية و١٬٠٠٠ إصابة."
        self.assertEqual(len(failed(sp.check_parity(spec), "numbers")), 1)

    def test_number_value(self):
        self.assertEqual(sp.number_value("٣٫٥"), Decimal("3.5"))
        self.assertEqual(sp.number_value("1,000"), sp.number_value("١٬٠٠٠"))
        self.assertEqual(sp.number_value("3.50"), Decimal("3.5"))

    def test_code_text_must_match(self):
        spec = good_spec()
        spec["beats"][2]["text"] = {"en": "Call `get(key)` now.", "ar": "استدعِ `get(key)` الآن."}
        self.assertEqual(failed(sp.check_parity(spec), "code_text"), [])
        spec["beats"][2]["text"]["ar"] = "استدعِ `get(id)` الآن."
        self.assertEqual(len(failed(sp.check_parity(spec), "code_text")), 1)

    def test_numbers_inside_code_are_left_to_code_check(self):
        spec = good_spec()
        spec["beats"][2]["text"] = {"en": "Run `x = 5` once.", "ar": "شغّل `x = 5` مرة."}
        self.assertEqual(failed(sp.check_parity(spec), "numbers"), [])

    def test_units(self):
        spec = good_spec()
        spec["beats"][2]["text"] = {"en": "Reply in 50 ms.", "ar": "الرد في 50 ms."}
        self.assertEqual(failed(sp.check_parity(spec), "units"), [])
        spec["beats"][2]["text"]["ar"] = "الرد في 50 جزء."
        self.assertEqual(len(failed(sp.check_parity(spec), "units")), 1)

    def test_glossary_pass_and_fail(self):
        term = {"en": "cache", "ar": "الذاكرة المؤقتة"}
        res = sp.check_parity(good_spec(), glossary=[term])
        self.assertEqual(failed(res, "glossary"), [])
        self.assertTrue([r for r in res if r["check"] == "glossary" and r["status"] == "pass"])
        spec = good_spec()
        spec["beats"][1]["text"]["ar"] = "اسأل المخزن أولا."
        self.assertEqual(len(failed(sp.check_parity(spec, glossary=[term]), "glossary")), 1)

    def test_input_not_changed_and_non_dict(self):
        spec = good_spec()
        before = copy.deepcopy(spec)
        sp.check_parity(spec)
        self.assertEqual(spec, before)
        self.assertEqual(failed(sp.check_parity(None)), sp.check_parity(None))
