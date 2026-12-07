"""P14 S2 T04, T06, T08: visual families and the mutation check. Pure Python, no DB."""

from types import SimpleNamespace

from django.test import SimpleTestCase

from services.practice_generator import generate_instance
from services.practice_graders import GraderSpecError, build_mcq_options, grade_mcq_param
from services.practice_validator import validate_template
from services.practice_visuals import (
    build_chart,
    build_log,
    build_regions,
    grade_design_critique,
)

SCHEMA = [{"name": "n", "kind": "int", "min": 10, "max": 90}]
CHART = {
    "chart": {"kind": "bar", "labels": ["Mon", "Tue", "Wed"], "series": [{"name": "Sales", "values": ["n", "n + 5", "n * 2"]}]},
    "expression": "n + 5",
    "tolerance": {"abs": 0},
}
LOG = {
    "log": ["12:00 db: pool {n}/100 used", "12:01 api: timeout after {n} s"],
    "correct": "Database pool is full",
    "distractors": ["Disk is full", "Bad DNS record"],
}
DESIGN = {
    "regions": [
        {"id": "nav", "label": "Menu", "label_ar": "القائمة", "x": 0, "y": 0, "w": 100, "h": 10},
        {"id": "cta", "label": "Buy button", "label_ar": "زر الشراء", "x": 10, "y": 40, "w": 30, "h": 10},
        {"id": "txt", "label": "Body text", "label_ar": "النص", "x": 10, "y": 55, "w": 80, "h": 30},
    ],
    "flawed": ["cta"],
}


def tpl(family, spec, stem="Look. {n}"):
    return SimpleNamespace(
        pk=1, code="t", family=family, stem=stem, stem_ar="انظر {n}", title="T", title_ar="ت",
        param_schema=SCHEMA, answer_spec=spec, version=1, validation_report=None,
    )


class ChartTests(SimpleTestCase):
    def test_same_seed_same_chart(self):
        a = generate_instance(template_id=1, user_id=2, attempt_no=1, param_schema=SCHEMA, stem="s {n}", stem_ar="س {n}")
        b = generate_instance(template_id=1, user_id=2, attempt_no=1, param_schema=SCHEMA, stem="s {n}", stem_ar="س {n}")
        self.assertEqual(build_chart(CHART, a["params"]), build_chart(CHART, b["params"]))

    def test_chart_has_numbers_and_no_key(self):
        chart = build_chart(CHART, {"n": 20})
        self.assertEqual(chart["series"][0]["values"], [20.0, 25.0, 40.0])
        self.assertNotIn("expression", str(chart))
        self.assertNotIn("tolerance", str(chart))

    def test_bad_chart_specs_raise(self):
        for bad in (
            {},
            {"chart": {"labels": ["a"], "series": [{"values": [1]}]}},
            {"chart": {"labels": ["a", "b"], "series": [{"values": [1]}]}},
            {"chart": {"labels": ["a", "b"], "series": [{"values": [1, "__import__('os')"]}]}},
            {"chart": {"kind": "pie", "labels": ["a", "b"], "series": [{"values": [1, 2]}]}},
        ):
            with self.assertRaises(GraderSpecError):
                build_chart(bad, {"n": 1})

    def test_validator_passes_good_chart_template_and_runs_mutants(self):
        rep = validate_template(tpl("chart_read", CHART))
        self.assertTrue(rep["passed"], rep["failures"])
        self.assertGreater(rep["mutation"]["tried"], 0)
        self.assertEqual(rep["mutation"]["tried"], rep["mutation"]["killed"])


class LogTests(SimpleTestCase):
    def test_log_is_filled_and_key_free(self):
        text = build_log(LOG, {"n": 97})
        self.assertIn("pool 97/100", text)
        self.assertNotIn("Database pool is full", text)

    def test_bad_log_raises(self):
        for bad in ({}, {"log": ""}, {"log": [1]}, {"log": "{nope}"}):
            with self.assertRaises(GraderSpecError):
                build_log(bad, {"n": 1})

    def test_grading_uses_the_mcq_rules(self):
        params, seed = {"n": 50}, 7
        opts = build_mcq_options(LOG, params, seed)
        right = [o["id"] for o in opts if o["text"] == "Database pool is full"][0]
        self.assertTrue(grade_mcq_param(LOG, params, seed, {"choice": right})["correct"])
        self.assertFalse(grade_mcq_param(LOG, params, seed, {"choice": (right + 1) % 3})["correct"])

    def test_validator_passes_good_log_template(self):
        rep = validate_template(tpl("diagnosis_logs", LOG))
        self.assertTrue(rep["passed"], rep["failures"])


class DesignCritiqueTests(SimpleTestCase):
    def test_regions_hide_the_flaw_and_follow_the_language(self):
        en = build_regions(DESIGN)
        ar = build_regions(DESIGN, arabic=True)
        self.assertNotIn("flawed", str(en))
        self.assertEqual(en[1]["label"], "Buy button")
        self.assertEqual(ar[1]["label"], "زر الشراء")

    def test_grading(self):
        self.assertTrue(grade_design_critique(DESIGN, {"selected": ["cta"]})["correct"])
        wrong = grade_design_critique(DESIGN, {"selected": ["nav"]})
        self.assertFalse(wrong["correct"])
        self.assertEqual(wrong["per_part"], {})
        self.assertFalse(grade_design_critique(DESIGN, {"selected": ["cta", "nav"]})["correct"])
        self.assertEqual(grade_design_critique(DESIGN, {"selected": ["nope"]})["feedback_key"], "bad_shape")

    def test_bad_specs_raise(self):
        base = dict(DESIGN)
        for bad in (
            {**base, "flawed": ["zzz"]},
            {**base, "flawed": []},
            {**base, "regions": base["regions"][:1]},
            {**base, "regions": [{**base["regions"][0], "w": 150}] + base["regions"][1:]},
            {**base, "regions": [base["regions"][0], base["regions"][0]]},
        ):
            with self.assertRaises(GraderSpecError):
                build_regions(bad)

    def test_validator_passes_good_template(self):
        rep = validate_template(tpl("design_critique", DESIGN))
        self.assertTrue(rep["passed"], rep["failures"])
        self.assertGreater(rep["mutation"]["tried"], 0)


class MutationCheckTests(SimpleTestCase):
    def test_multi_select_gets_mutants(self):
        spec = {"options": ["a", "b", "c", "d"], "correct": ["a", "b"]}
        rep = validate_template(tpl("multi_select", spec))
        self.assertTrue(rep["passed"], rep["failures"])
        self.assertEqual(rep["mutation"]["tried"], rep["mutation"]["killed"])
        self.assertIn("mutant_drop_one", rep["checks"])
        self.assertIn("mutant_add_wrong", rep["checks"])

    def test_a_grader_that_lets_a_wrong_answer_pass_fails_the_template(self):
        import services.practice_validator as v

        real = v.grade_multi_select
        v.grade_multi_select = lambda spec, sub, include_per_part=False: {"correct": True}
        try:
            rep = validate_template(tpl("multi_select", {"options": ["a", "b", "c"], "correct": ["a"]}))
        finally:
            v.grade_multi_select = real
        self.assertFalse(rep["passed"])
        self.assertLess(rep["mutation"]["killed"], rep["mutation"]["tried"])

    def test_report_without_wrong_answers_tried_fails(self):
        # an unsupported family renders nothing, so nothing is tried and the report cannot pass
        rep = validate_template(tpl("nope_family", {"x": 1}))
        self.assertFalse(rep["passed"])
