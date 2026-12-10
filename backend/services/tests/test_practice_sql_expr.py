"""P14 S2 T02 and T03: sql_query and expression graders and validator."""

from types import SimpleNamespace

from django.test import SimpleTestCase

from services.practice_graders import GraderSpecError
from services.practice_sql_expr import grade_expression, grade_sql_query
from services.practice_validator import validate_template

SQL = {
    "schema_sql": (
        "CREATE TABLE emp(id INTEGER, name TEXT, dept TEXT, pay REAL);"
        "INSERT INTO emp VALUES (1,'Ann','IT',10),(2,'Bob','IT',20),(3,'Cy','HR',15),(4,'Di','HR',NULL);"
    ),
    "expected_sql": "SELECT dept, COUNT(*) FROM emp GROUP BY dept",
    "schema_text": "emp(id, name, dept, pay)",
}


def sql(text):
    return grade_sql_query(SQL, {"sql": text})


class SqlQueryTests(SimpleTestCase):
    def test_same_result_is_correct_in_any_order_and_with_other_names(self):
        # COUNT(id) equals COUNT(*) here (ids are set); row order and column names do not matter
        self.assertTrue(sql("select dept as d, count(id) as n from emp group by dept order by dept desc")["correct"])

    def test_wrong_rows_columns_or_values_are_not_correct(self):
        for text in (
            "SELECT dept FROM emp GROUP BY dept",
            "SELECT dept, COUNT(pay) FROM emp GROUP BY dept",
            "SELECT dept, COUNT(*) FROM emp WHERE pay > 10 GROUP BY dept",
        ):
            self.assertFalse(sql(text)["correct"], text)

    def test_ordered_spec_checks_order(self):
        spec = {**SQL, "expected_sql": "SELECT name FROM emp ORDER BY id", "ordered": True}
        self.assertTrue(grade_sql_query(spec, {"sql": "SELECT name FROM emp ORDER BY id"})["correct"])
        self.assertFalse(grade_sql_query(spec, {"sql": "SELECT name FROM emp ORDER BY id DESC"})["correct"])

    def test_only_select_is_allowed_and_data_is_never_changed(self):
        for text in (
            "DELETE FROM emp",
            "SELECT 1; DELETE FROM emp",
            "PRAGMA table_info(emp)",
            "ATTACH DATABASE ':memory:' AS x",
            "SELECT name FROM sqlite_master",
            "WITH t AS (SELECT 1) DELETE FROM emp",
            "SELECT load_extension('x')",
            "SELECT nope FROM emp",
        ):
            res = sql(text)
            self.assertFalse(res["correct"], text)
            self.assertEqual(res["feedback_key"], "sql_error", text)

    def test_runaway_query_is_stopped(self):
        res = sql("WITH RECURSIVE r(n) AS (SELECT 1 UNION ALL SELECT n+1 FROM r) SELECT COUNT(*) FROM r")
        self.assertEqual(res["feedback_key"], "sql_error")

    def test_huge_blob_is_refused(self):
        self.assertEqual(sql("SELECT zeroblob(1000000000)")["feedback_key"], "sql_error")

    def test_bad_submissions(self):
        self.assertEqual(grade_sql_query(SQL, {})["feedback_key"], "bad_shape")
        self.assertEqual(grade_sql_query(SQL, {"sql": "  "})["feedback_key"], "empty")
        self.assertEqual(grade_sql_query(SQL, {"sql": "x" * 1001})["feedback_key"], "too_large")
        self.assertEqual(grade_sql_query(SQL, "SELECT 1")["feedback_key"], "bad_shape")

    def test_result_never_holds_the_key(self):
        res = sql("SELECT 1")
        self.assertNotIn("IT", str(res))
        self.assertNotIn("expected", str(res))

    def test_bad_spec_raises(self):
        for spec in ({}, {**SQL, "schema_sql": "NOT SQL"}, {**SQL, "expected_sql": "SELECT * FROM nope"},
                     {**SQL, "expected_sql": "DELETE FROM emp"}, {**SQL, "ordered": "yes"}):
            with self.assertRaises(GraderSpecError):
                grade_sql_query(spec, {"sql": "SELECT 1"})


EXPR = {"expression": "a*x + b", "variables": ["x"]}
PARAMS = {"a": 3, "b": 4}


def expr(text, spec=EXPR, params=PARAMS):
    return grade_expression(spec, params, {"expression": text})


class ExpressionTests(SimpleTestCase):
    def test_equal_forms_are_correct(self):
        for text in ("3*x+4", "4+x*3", "x+x+x+4", "(3*x+4)", "٣*x+٤", "3 × x + 4"):
            self.assertTrue(expr(text)["correct"], text)

    def test_power_uses_caret(self):
        spec = {"expression": "x**2 + 1", "variables": ["x"]}
        self.assertTrue(expr("x^2+1", spec, {})["correct"])
        self.assertFalse(expr("x^3+1", spec, {})["correct"])

    def test_wrong_forms_are_not_correct(self):
        for text in ("3*x+5", "-(3*x+4)", "2*(3*x+4)", "x", "7"):
            self.assertFalse(expr(text)["correct"], text)

    def test_unreadable_text_is_a_result_not_an_error(self):
        for text in ("3*y+4", "3*x+", "__import__('os')", "open('f')", "x.real", "3*x+4 if x else 0"):
            res = expr(text)
            self.assertFalse(res["correct"], text)
            self.assertEqual(res["feedback_key"], "bad_expression", text)

    def test_reference_undefined_at_some_points_still_grades(self):
        spec = {"expression": "1/(x-2)", "variables": ["x"]}
        self.assertTrue(expr("1/(x-2)", spec, {})["correct"])
        self.assertFalse(expr("1/(x-3)", spec, {})["correct"])

    def test_bad_submissions(self):
        self.assertEqual(grade_expression(EXPR, PARAMS, {})["feedback_key"], "bad_shape")
        self.assertEqual(expr("")["feedback_key"], "empty")
        self.assertEqual(expr("x" * 301)["feedback_key"], "too_large")

    def test_bad_spec_raises(self):
        for spec in ({}, {"expression": "x", "variables": []}, {"expression": "x", "variables": ["xy"]},
                     {"expression": "x", "variables": ["a"]}, {"expression": "y", "variables": ["x"]},
                     {"expression": "x", "variables": ["x"], "tolerance": -1}):
            with self.assertRaises(GraderSpecError):
                expr("x", spec)


def _tpl(family, spec, schema=None):
    return SimpleNamespace(
        pk=None, code="t", family=family, title="T", title_ar="ت", stem="Q {a}", stem_ar="سؤال {a}",
        param_schema=schema or [{"name": "a", "kind": "int", "min": 2, "max": 99}], answer_spec=spec, version=1,
    )


class ValidatorTests(SimpleTestCase):
    def test_good_sql_template_passes_with_mutants(self):
        rep = validate_template(_tpl("sql_query", SQL))
        self.assertTrue(rep["passed"], rep["failures"])
        self.assertGreater(rep["mutation"]["tried"], 0)
        self.assertEqual(rep["mutation"]["tried"], rep["mutation"]["killed"])

    def test_good_expression_template_passes_with_mutants(self):
        rep = validate_template(_tpl("expression", {"expression": "a*x + 1", "variables": ["x"]}))
        self.assertTrue(rep["passed"], rep["failures"])
        self.assertEqual(rep["mutation"]["tried"], rep["mutation"]["killed"])

    def test_bad_specs_fail_the_report(self):
        self.assertFalse(validate_template(_tpl("sql_query", {**SQL, "expected_sql": "SELECT * FROM nope"}))["passed"])
        self.assertFalse(validate_template(_tpl("expression", {"expression": "zz", "variables": ["x"]}))["passed"])
