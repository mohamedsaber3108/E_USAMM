"""P14 T15: code_trace grader and validator checks (exact output match, whitespace rules)."""

from types import SimpleNamespace

from django.test import SimpleTestCase

from services.practice_graders import GraderSpecError, grade_code_trace, normalize_trace
from services.practice_validator import validate_template

SPEC = {"expected": "1\n2\n3"}


def grade(output, spec=SPEC, params=None):
    return grade_code_trace(spec, params or {}, {"output": output})


class NormalizeTests(SimpleTestCase):
    def test_lines_mode(self):
        self.assertEqual(normalize_trace("\r\n\n a  \r\nb\t\n\n"), " a\nb")

    def test_collapse_mode(self):
        self.assertEqual(normalize_trace("  a \n\n b\t c ", "collapse"), "a b c")


class GradeTests(SimpleTestCase):
    def test_exact_match_is_correct(self):
        r = grade("1\n2\n3")
        self.assertEqual((r["correct"], r["score"], r["feedback_key"]), (True, 100, "correct"))

    def test_line_endings_trailing_space_and_outer_blank_lines_are_ignored(self):
        for text in ("1\r\n2\r\n3", "1 \n2\t\n3  ", "\n\n1\n2\n3\n\n"):
            self.assertTrue(grade(text)["correct"], repr(text))

    def test_things_that_must_stay_significant(self):
        for text in ("1 2 3", "1\n\n2\n3", "  1\n2\n3", "1\n2", "1\n2\n3\n4", "One"):
            self.assertFalse(grade(text)["correct"], repr(text))

    def test_case_and_inner_spaces_count(self):
        spec = {"expected": "Hello World"}
        self.assertTrue(grade("Hello World", spec)["correct"])
        self.assertFalse(grade("hello world", spec)["correct"])
        self.assertFalse(grade("Hello  World", spec)["correct"])

    def test_collapse_mode_ignores_spacing_but_not_words(self):
        spec = {"expected": "a b c", "whitespace": "collapse"}
        self.assertTrue(grade("a\n b   c", spec)["correct"])
        self.assertFalse(grade("abc", spec)["correct"])

    def test_slots_come_from_params(self):
        spec = {"expected": "total={n}"}
        self.assertTrue(grade("total=7", spec, {"n": 7})["correct"])
        self.assertFalse(grade("total=8", spec, {"n": 7})["correct"])

    def test_bad_submissions_do_not_raise(self):
        self.assertEqual(grade_code_trace(SPEC, {}, "x")["feedback_key"], "bad_shape")
        self.assertEqual(grade_code_trace(SPEC, {}, {})["feedback_key"], "bad_shape")
        self.assertEqual(grade_code_trace(SPEC, {}, {"output": 5})["feedback_key"], "bad_shape")
        self.assertEqual(grade("   \n ")["feedback_key"], "empty")
        self.assertEqual(grade("x" * 2001)["feedback_key"], "too_large")

    def test_result_never_carries_the_key(self):
        r = grade("wrong")
        self.assertNotIn("1\n2\n3", str(r))
        self.assertEqual(r["per_part"], {"output": False})

    def test_bad_spec_raises(self):
        for spec in ({}, {"expected": ""}, {"expected": 5}, {"expected": "x", "whitespace": "no"}, {"expected": "{missing}"}):
            with self.assertRaises(GraderSpecError, msg=str(spec)):
                grade("x", spec)


def tpl(**over):
    base = dict(
        pk=None, code="trace-1", family="code_trace", title="Trace", title_ar="تتبع",
        stem="What does this print?\n\nprint('n =', {n})\nprint('half =', {n} // 2)",
        stem_ar="ماذا يطبع هذا الكود؟ {n}",
        param_schema=[{"name": "n", "kind": "int", "min": 10, "max": 99}],
        answer_spec={"expected": "n = {n}\nhalf = 5"}, version=1,
    )
    base.update(over)
    return SimpleNamespace(**base)


class ValidatorTests(SimpleTestCase):
    def test_good_trace_template_passes(self):
        report = validate_template(tpl(), seeds=5)
        self.assertTrue(report["passed"], report["failures"])
        self.assertIn("mutant_extra_char", report["checks"])

    def test_missing_expected_fails(self):
        self.assertFalse(validate_template(tpl(answer_spec={"expected": ""}), seeds=3)["passed"])

    def test_missing_arabic_fails(self):
        self.assertFalse(validate_template(tpl(stem_ar="", title_ar=""), seeds=3)["passed"])
