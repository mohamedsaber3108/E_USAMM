"""P14 S2 T01: learner SQL runs in a child process with real limits, never in the web process."""

import os
import subprocess
import sys
import time
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import SimpleTestCase, TestCase, override_settings
from rest_framework.test import APIClient

import services.practice_sql_child as child
import services.practice_sql_expr as expr
import services.practice_sql_runner as runner
from api.practice.models import ItemTemplate
from services.practice_sql_expr import grade_sql_query
from services.practice_sql_runner import RunnerFault, run_queries
from services.practice_validator import validate_template

BACKEND = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SPEC = {
    "schema_sql": "CREATE TABLE t(a INTEGER); INSERT INTO t VALUES (1),(2),(3);",
    "expected_sql": "SELECT SUM(a) FROM t",
}


class RunnerLimitTests(SimpleTestCase):
    def test_normal_answers_still_grade(self):
        self.assertTrue(grade_sql_query(SPEC, {"sql": "select sum(a) from t"})["correct"])
        self.assertFalse(grade_sql_query(SPEC, {"sql": "select max(a) from t"})["correct"])

    def test_one_child_answers_both_queries(self):
        with patch.object(runner.subprocess, "run", wraps=subprocess.run) as spy:
            grade_sql_query(SPEC, {"sql": "select 1"})
        self.assertEqual(spy.call_count, 1)
        args = spy.call_args[0][0]
        self.assertEqual(args[1:3], ["-I", "-S"])
        self.assertNotEqual(spy.call_args[1]["cwd"], os.getcwd())  # empty temp dir
        self.assertEqual(set(spy.call_args[1]["env"]), {"LANG", "PATH"})

    def test_grading_never_uses_sqlite_in_this_process(self):
        with patch("sqlite3.connect", side_effect=AssertionError("web process used sqlite3")):
            self.assertTrue(grade_sql_query(SPEC, {"sql": "select sum(a) from t"})["correct"])

    def test_web_modules_do_not_import_sqlite3(self):
        code = "import sys; import services.practice_sql_expr, services.practice_sql_runner; print('sqlite3' in sys.modules)"
        out = subprocess.run([sys.executable, "-c", code], cwd=BACKEND, capture_output=True, text=True, timeout=60)
        self.assertEqual(out.stdout.strip(), "False", out.stderr)

    def test_memory_blow_up_is_killed_or_refused(self):
        # 30 doublings of a string would need about 1 GB; the child is capped at 64 MB.
        schema = (
            "CREATE TABLE t(s TEXT);"
            "WITH RECURSIVE r(n, s) AS (SELECT 1, 'x' UNION ALL SELECT n+1, s || s FROM r WHERE n < 30) "
            "INSERT INTO t SELECT s FROM r;"
        )
        start = time.monotonic()
        try:
            ok, _ = run_queries(schema, ["SELECT 1"], mem_mb=64)
            self.assertFalse(ok)  # sqlite reported out of memory
        except RunnerFault as fault:
            self.assertIn(fault.kind, ("too_big", "error"))
        self.assertLess(time.monotonic() - start, 5)

    def test_cpu_limit_kills_a_busy_child(self):
        busy = "WITH RECURSIVE r(n) AS (SELECT 1 UNION ALL SELECT n+1 FROM r WHERE n < 2000000000) SELECT COUNT(*) FROM r;"
        start = time.monotonic()
        with self.assertRaises(RunnerFault) as cm:
            run_queries(busy, ["SELECT 1"], cpu_s=1, wall_s=20)
        self.assertEqual(cm.exception.kind, "timeout")
        self.assertLess(time.monotonic() - start, 8)

    def test_wall_clock_timeout_kills_the_child(self):
        busy = "WITH RECURSIVE r(n) AS (SELECT 1 UNION ALL SELECT n+1 FROM r WHERE n < 2000000000) SELECT COUNT(*) FROM r;"
        start = time.monotonic()
        with self.assertRaises(RunnerFault) as cm:
            run_queries(busy, ["SELECT 1"], cpu_s=100, wall_s=1)
        self.assertEqual(cm.exception.kind, "timeout")
        self.assertLess(time.monotonic() - start, 5)

    def test_learner_query_limits_still_apply_inside_the_child(self):
        slow = "WITH RECURSIVE r(n) AS (SELECT 1 UNION ALL SELECT n+1 FROM r) SELECT COUNT(*) FROM r"
        self.assertEqual(grade_sql_query(SPEC, {"sql": slow})["feedback_key"], "sql_timeout")
        for text in ("SELECT zeroblob(1000000000)", "PRAGMA table_info(t)", "DELETE FROM t", "SELECT name FROM sqlite_master"):
            self.assertEqual(grade_sql_query(SPEC, {"sql": text})["feedback_key"], "sql_error", text)

    def test_child_that_dies_during_the_learner_query_is_a_learner_fault(self):
        # schema built, then the child is gone: the missing answer reads as too_big, not as a server error
        with patch.object(runner.subprocess, "run") as fake:
            fake.return_value = subprocess.CompletedProcess([], 3, stdout=b'{"schema":"ok"}\n{"kind":"ok","cols":1,"rows":[[["n",6.0]]]}\n', stderr=b"")
            res = grade_sql_query(SPEC, {"sql": "select 1"})
        self.assertEqual(res["feedback_key"], "sql_too_big")

    def test_child_that_cannot_start_raises_runner_fault(self):
        with patch.object(runner.subprocess, "run", side_effect=OSError("no fork")):
            with self.assertRaises(RunnerFault):
                grade_sql_query(SPEC, {"sql": "select 1"})

    def test_bad_schema_is_a_spec_error_not_a_fault(self):
        from services.practice_graders import GraderSpecError

        with self.assertRaises(GraderSpecError):
            grade_sql_query({**SPEC, "schema_sql": "NOT SQL"}, {"sql": "select 1"})

    def test_constants_match_between_web_and_child(self):
        self.assertEqual(expr.MAX_SQL_CHARS, child.MAX_SQL_CHARS)
        self.assertEqual(expr.MAX_SCHEMA_CHARS, child.MAX_SCHEMA_CHARS)


@override_settings(PRACTICE_V2_ENABLED=True)
class RunnerApiTests(TestCase):
    def setUp(self):
        cache.clear()
        user = get_user_model().objects.create_user(email="rn@example.com", password="pw-not-real-123")
        self.c = APIClient()
        self.c.force_authenticate(user)
        t = ItemTemplate(
            code="t-run", family="sql_query", title="Q", title_ar="س", stem="Stem {n}", stem_ar="سؤال {n}",
            param_schema=[{"name": "n", "kind": "int", "min": 2, "max": 99}],
            answer_spec={**SPEC, "schema_text": "t(a) {n}", "schema_text_ar": "الجدول t(a) فيه {n} صفوف"},
        )
        t.validation_report = validate_template(t)
        self.assertTrue(t.validation_report["passed"], t.validation_report["failures"])
        t.status = "published"
        t.save()

    def test_runner_down_is_503_and_nothing_is_saved(self):
        from api.practice.models import PracticeAttemptV2

        r = self.c.post("/api/v1/practice/v2/next/", {"template": "t-run"}, format="json")
        inst = r.json()
        with patch("api.practice.views_v2.grade_sql_query", side_effect=RunnerFault("error")):
            r = self.c.post("/api/v1/practice/v2/instances/%d/attempt/" % inst["id"], {"submission": {"sql": "select 1"}}, format="json")
        self.assertEqual(r.status_code, 503)
        self.assertEqual(r.json()["code"], "runner_unavailable")
        self.assertEqual(PracticeAttemptV2.objects.count(), 0)
