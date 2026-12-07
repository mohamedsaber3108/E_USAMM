"""P14 T7: practice template validator (pure Python, no database)."""

from types import SimpleNamespace

from django.test import SimpleTestCase

from services.practice_validator import (
    content_hash,
    report_allows_publish,
    validate_template,
)

INT_AB = [{"name": "a", "kind": "int", "min": 2, "max": 30}, {"name": "b", "kind": "int", "min": 2, "max": 30}]


def stub(**kw):
    base = dict(
        code="x", pk=None, family="numeric_calc", title="Multiply", title_ar="الضرب",
        stem="{a} times {b}", stem_ar="{a} في {b}", param_schema=INT_AB, version=1,
        answer_spec={"expression": "a*b", "tolerance": {"abs": 0}, "unit": "EGP"},
        validation_report={},
    )
    base.update(kw)
    return SimpleNamespace(**base)


def mcq(**kw):
    spec = {"correct": "{a}", "distractors": ["x{a}", "y{a}", "none"]}
    base = dict(
        family="mcq_param", stem="Pick the value {a}", stem_ar="اختر القيمة {a}",
        param_schema=[{"name": "a", "kind": "int", "min": 2, "max": 90}], answer_spec=spec,
    )
    base.update(kw)
    return stub(**base)


class ValidatorTests(SimpleTestCase):
    def failed(self, report):
        return sorted(n for n, c in report["checks"].items() if not c["passed"])

    def test_good_numeric_passes(self):
        r = validate_template(stub())
        self.assertTrue(r["passed"], r["failures"])
        self.assertEqual(r["seeds"], 50)
        for name in ("reference_correct", "mutant_off_by_one", "mutant_sign_flip", "mutant_unit_swap"):
            self.assertIn(name, r["checks"])

    def test_good_mcq_passes(self):
        r = validate_template(mcq())
        self.assertTrue(r["passed"], r["failures"])
        self.assertIn("mutants_fail", r["checks"])

    def test_numeric_with_tolerance_passes_and_checks_tolerance_mutant(self):
        r = validate_template(stub(answer_spec={"expression": "a*b", "tolerance": {"abs": 0.5}}))
        self.assertTrue(r["passed"], r["failures"])
        self.assertIn("mutant_off_by_tolerance", r["checks"])

    def test_weak_tolerance_fails_mutation_check(self):
        r = validate_template(stub(answer_spec={"expression": "a*b", "tolerance": {"abs": 5000}, "unit": "EGP"}))
        self.assertFalse(r["passed"])
        self.assertIn("mutant_sign_flip", self.failed(r))

    def test_wrong_expression_unit_is_caught(self):
        r = validate_template(stub(answer_spec={"expression": "a*", "unit": "EGP"}))
        self.assertFalse(r["passed"])
        self.assertIn("answer_spec", self.failed(r))

    def test_mcq_distractor_can_equal_correct(self):
        spec = {"correct": "{a}", "distractors": ["{b}", "x{a}", "none"]}
        r = validate_template(mcq(param_schema=[
            {"name": "a", "kind": "int", "min": 1, "max": 3}, {"name": "b", "kind": "int", "min": 1, "max": 3},
        ], answer_spec=spec))
        self.assertFalse(r["passed"])
        self.assertIn("answer_spec", self.failed(r))

    def test_mcq_too_few_options_fails(self):
        r = validate_template(mcq(answer_spec={"correct": "{a}", "distractors": ["x{a}"]}))
        self.assertIn("options_count", self.failed(r))

    def test_duplicate_stems_fail(self):
        r = validate_template(stub(
            stem="Fixed {a}", stem_ar="ثابت {a}", param_schema=[{"name": "a", "kind": "choice", "values": [1, 2]}],
        ))
        self.assertIn("duplicate_stems", self.failed(r))

    def test_missing_arabic_fails(self):
        r = validate_template(stub(stem_ar="", title_ar=""))
        self.assertFalse(r["passed"])
        self.assertIn("arabic_present", self.failed(r))

    def test_english_text_in_arabic_field_fails(self):
        r = validate_template(stub(stem_ar="{a} times {b}"))
        self.assertIn("arabic_present", self.failed(r))

    def test_bad_stem_slot_fails_without_raising(self):
        r = validate_template(stub(stem="{a} and {zzz}"))
        self.assertFalse(r["passed"])
        self.assertIn("render", self.failed(r))

    def test_unknown_family_fails(self):
        self.assertIn("family", self.failed(validate_template(stub(family="poem"))))

    def test_report_gate_needs_pass_hash_and_version(self):
        tpl = stub()
        tpl.validation_report = validate_template(tpl)
        self.assertTrue(report_allows_publish(tpl))
        tpl.stem = "{a} multiplied by {b}"
        self.assertFalse(report_allows_publish(tpl))
        tpl.stem = "{a} times {b}"
        self.assertTrue(report_allows_publish(tpl))
        tpl.version = 2
        self.assertFalse(report_allows_publish(tpl))

    def test_failed_report_never_allows_publish(self):
        tpl = stub(stem_ar="")
        tpl.validation_report = validate_template(tpl)
        self.assertFalse(report_allows_publish(tpl))
        self.assertFalse(report_allows_publish(stub()))

    def test_hash_changes_with_answer_spec(self):
        self.assertNotEqual(content_hash(stub()), content_hash(stub(answer_spec={"expression": "a+b"})))
