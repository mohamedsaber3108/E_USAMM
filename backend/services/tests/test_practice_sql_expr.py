"""P14 S2 T02 and T03: sql_query and expression graders and validator."""

import time
from types import SimpleNamespace
from unittest.mock import patch

from django.test import SimpleTestCase

import services.practice_sql_child as m  # the child's SQL rules, called in-process only by these tests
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
    "schema_text_ar": "الجدول emp(id, name, dept, pay) يضم الموظفين",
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

    def stops_fast(self, text, key):
        start = time.monotonic()
        res = sql(text)
        self.assertLess(time.monotonic() - start, 3.0, text)
        self.assertFalse(res["correct"], text)
        self.assertEqual(res["feedback_key"], key, text)

    def test_runaway_queries_stop_fast_with_a_time_out(self):
        self.stops_fast("WITH RECURSIVE r(n) AS (SELECT 1 UNION ALL SELECT n+1 FROM r) SELECT COUNT(*) FROM r", "sql_timeout")
        cte = "WITH RECURSIVE r(n) AS (SELECT 1 UNION ALL SELECT n+1 FROM r WHERE n<%d) " 
        self.stops_fast((cte % 300) + "SELECT COUNT(*) FROM r a, r b, r c", "sql_timeout")  # big cross join
        self.stops_fast((cte % 1000000) + "SELECT n FROM r ORDER BY n DESC", "sql_timeout")  # big sort

    def test_wall_clock_limit_stops_a_query_that_is_inside_the_step_budget(self):
        conn = m.connect(SQL["schema_sql"])
        try:
            with patch.object(m, "TIME_LIMIT_S", 0.0), patch.object(m, "MAX_STEPS", 10 ** 9):
                with self.assertRaises(m.SqlFault) as cm:
                    m.run(conn, "WITH RECURSIVE r(n) AS (SELECT 1 UNION ALL SELECT n+1 FROM r WHERE n<100000) SELECT COUNT(*) FROM r")
        finally:
            conn.close()
        self.assertEqual(cm.exception.kind, "timeout")

    def test_functions_that_make_big_data_are_refused(self):
        for text in (
            "SELECT zeroblob(1000000000)",
            "SELECT zeroblob(10)",
            "SELECT randomblob(10)",
            "SELECT zeroblob(50000), zeroblob(50000), zeroblob(50000), zeroblob(50000)",
            "SELECT fts3_tokenizer('simple')",
            "SELECT random()",
            "SELECT printf('%1000000d', 1)",
        ):
            self.assertEqual(sql(text)["feedback_key"], "sql_error", text)

    def test_big_result_is_stopped_by_bytes_not_only_rows(self):
        text = (
            "WITH RECURSIVE r(n, s) AS (SELECT 1, 'x' UNION ALL SELECT n+1, s || s FROM r WHERE n<17) "
            "SELECT s, s, s, s FROM r"
        )
        self.stops_fast(text, "sql_too_big")

    def test_too_many_columns_is_refused(self):
        cols = ", ".join(str(i) for i in range(21))
        self.assertEqual(sql("SELECT " + cols)["feedback_key"], "sql_error")

    def test_feedback_says_what_is_wrong_without_the_key(self):
        cases = {
            "SELECT dept FROM emp GROUP BY dept": "sql_columns",
            "SELECT dept, 1 FROM emp": "sql_too_many_rows",
            "SELECT dept, COUNT(*) FROM emp WHERE dept = 'IT' GROUP BY dept": "sql_too_few_rows",
            "SELECT dept, COUNT(pay) FROM emp GROUP BY dept": "sql_values",
        }
        for text, key in cases.items():
            res = sql(text)
            self.assertEqual(res["feedback_key"], key, text)
            self.assertEqual(res["per_part"], {"sql": False})

    def test_ordered_feedback_names_order_or_first_wrong_row(self):
        spec = {**SQL, "expected_sql": "SELECT name FROM emp ORDER BY id", "ordered": True}
        rev = grade_sql_query(spec, {"sql": "SELECT name FROM emp ORDER BY id DESC"})
        self.assertEqual(rev["feedback_key"], "sql_order")
        row = grade_sql_query(spec, {"sql": "SELECT CASE WHEN id = 3 THEN 'zz' ELSE name END FROM emp ORDER BY id"})
        self.assertEqual(row["feedback_key"], "sql_row")
        self.assertEqual(row["per_part"]["first_diff_row"], 3)
        self.assertNotIn("Cy", str(row))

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

    def test_random_points_catch_a_fake_that_matches_every_fixed_point(self):
        spec = {"expression": "x", "variables": ["x"]}
        roots = "*".join("(x-%s)" % r for r in (2, 3, -1.5, 0.5, 7, -4, 1.25, 5))
        fake = "x + " + roots
        self.assertTrue(grade_expression(spec, {}, {"expression": fake})["correct"])  # fixed points only
        self.assertFalse(grade_expression(spec, {}, {"expression": fake}, seed=12345)["correct"])
        self.assertTrue(grade_expression(spec, {}, {"expression": "x"}, seed=12345)["correct"])

    def test_comparisons_and_logic_are_refused(self):
        for text in ("x > 1", "3*x+4 == 3*x+4", "not x", "x and 1", "True", "'a'", "x < 2 < 3", "x if x else 1", "[x]"):
            res = expr(text, {"expression": "x", "variables": ["x"]}, {})
            self.assertFalse(res["correct"], text)
            self.assertEqual(res["feedback_key"], "bad_expression", text)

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

    def test_sql_template_needs_arabic_schema_text(self):
        spec = {k: v for k, v in SQL.items() if k != "schema_text_ar"}
        rep = validate_template(_tpl("sql_query", spec))
        self.assertFalse(rep["passed"])
        self.assertIn("schema_text_ar", " ".join(rep["failures"]))

    def test_bad_specs_fail_the_report(self):
        self.assertFalse(validate_template(_tpl("sql_query", {**SQL, "expected_sql": "SELECT * FROM nope"}))["passed"])
        self.assertFalse(validate_template(_tpl("expression", {"expression": "zz", "variables": ["x"]}))["passed"])
