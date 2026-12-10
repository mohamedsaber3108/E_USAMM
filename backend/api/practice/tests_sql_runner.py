"""P14 S2 T01: learner SQL runs in a child process with real limits, never in the web process."""

import os
import subprocess
import sys
import tempfile
import time
from types import SimpleNamespace
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import SimpleTestCase, TestCase, override_settings
from rest_framework.test import APIClient

import services.practice_sql_child as child
import services.practice_sql_expr as expr
import services.practice_sql_runner as runner
from api.practice.models import ItemTemplate
from services.practice_sql_expr import SqlTemplateError, grade_sql_query
from services.practice_sql_runner import RunnerBusy, RunnerFault, run_queries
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
        with patch.object(runner.subprocess, "Popen", wraps=subprocess.Popen) as spy:
            grade_sql_query(SPEC, {"sql": "select 1"})
        self.assertEqual(spy.call_count, 1)
        args = spy.call_args[0][0]
        self.assertEqual(args[1:3], ["-I", "-S"])
        self.assertNotEqual(spy.call_args[1]["cwd"], os.getcwd())  # empty temp dir
        self.assertEqual(set(spy.call_args[1]["env"]), {"LANG", "PATH"})
        self.assertTrue(spy.call_args[1]["start_new_session"])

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
        out = b'{"schema":"ok"}\n{"kind":"ok","cols":1,"rows":[[["n",6.0]]]}\n'
        with patch.object(runner, "_spawn", return_value=(SimpleNamespace(returncode=3), out, False)):
            res = grade_sql_query(SPEC, {"sql": "select 1"})
        self.assertEqual(res["feedback_key"], "sql_too_big")

    def test_child_that_cannot_start_raises_runner_fault(self):
        with patch.object(runner.subprocess, "Popen", side_effect=OSError("no fork")):
            with self.assertRaises(RunnerFault):
                grade_sql_query(SPEC, {"sql": "select 1"})

    def test_child_sets_its_limits_and_cannot_fork(self):
        code = (
            "import os, resource, services.practice_sql_child as c; c._limits(256, 4);"
            "g = lambda n: resource.getrlimit(getattr(resource, n))[0];"
            "print(g('RLIMIT_AS'), g('RLIMIT_DATA'), g('RLIMIT_STACK'), g('RLIMIT_NPROC'), g('RLIMIT_FSIZE'));"
            "\ntry:\n    os.fork()\n    print('forked')\nexcept OSError:\n    print('no fork')"
        )
        out = subprocess.run([sys.executable, "-c", code], cwd=BACKEND, capture_output=True, text=True, timeout=60)
        mem = str(256 * 1024 * 1024)
        self.assertEqual(out.stdout.split("\n")[0], "%s %s %d 0 0" % (mem, mem, 8 * 1024 * 1024), out.stderr)
        if os.geteuid() != 0:  # RLIMIT_NPROC is not enforced for root
            self.assertIn("no fork", out.stdout)

    def test_timeout_kills_the_whole_process_group(self):
        with tempfile.TemporaryDirectory() as tmp:
            pidfile = os.path.join(tmp, "grandchild.pid")
            script = os.path.join(tmp, "fake_child.py")
            with open(script, "w") as f:
                f.write(
                    "import subprocess, sys, time\n"
                    "p = subprocess.Popen(['sleep', '60'])\n"
                    "open(%r, 'w').write(str(p.pid))\n"
                    "print('{\"schema\":\"ok\"}', flush=True)\n"
                    "time.sleep(60)\n" % pidfile
                )
            start = time.monotonic()
            with patch.object(runner, "CHILD", script):
                ok, results = run_queries("x", ["SELECT 1"], wall_s=2)
            self.assertLess(time.monotonic() - start, 8)
            self.assertTrue(ok)
            self.assertEqual(results[0].kind, "timeout")
            pid = int(open(pidfile).read())
            for _ in range(20):
                try:
                    state = open("/proc/%d/stat" % pid).read().rsplit(")", 1)[1].split()[0]
                except FileNotFoundError:
                    state = "gone"
                if state in ("gone", "Z"):
                    break
                time.sleep(0.1)
            self.assertIn(state, ("gone", "Z"), "the grandchild survived the time-out")

    def test_long_arabic_schema_fits_the_pipe(self):
        text = "ع" * 19000  # about 6 bytes a letter as ASCII escapes (over 100 KB), 2 bytes as UTF-8
        schema = "CREATE TABLE t(a TEXT); INSERT INTO t VALUES ('%s');" % text
        spec = {"schema_sql": schema, "expected_sql": "SELECT length(a) FROM t"}
        self.assertLessEqual(len(schema), 20000)
        self.assertTrue(grade_sql_query(spec, {"sql": "select length(a) from t"})["correct"])
        self.assertFalse(grade_sql_query(spec, {"sql": "select 1"})["correct"])

    def test_query_over_the_text_limit_is_an_error_not_a_crash(self):
        from services.practice_sql_expr import sql_rows

        self.assertIsNone(sql_rows(SPEC, "SELECT '" + "a" * 3000 + "'"))  # over SQLite's 2000-char limit
        self.assertIsNotNone(sql_rows(SPEC, "SELECT '" + "a" * 1500 + "'"))  # over 1000, under 2000: still runs

    def test_busy_when_all_slots_are_taken_and_free_again_after(self):
        with override_settings(PRACTICE_SQL_MAX_CONCURRENT=1):
            fd = runner._acquire_slot()
            try:
                with self.assertRaises(RunnerBusy):
                    grade_sql_query(SPEC, {"sql": "select 1"})
            finally:
                os.close(fd)
            self.assertTrue(grade_sql_query(SPEC, {"sql": "select sum(a) from t"})["correct"])

    def test_the_cap_follows_the_setting(self):
        with override_settings(PRACTICE_SQL_MAX_CONCURRENT=2):
            a, b = runner._acquire_slot(), runner._acquire_slot()
            try:
                with self.assertRaises(RunnerBusy):
                    runner._acquire_slot()
            finally:
                os.close(a)
                os.close(b)

    def test_validator_reports_a_busy_runner_instead_of_raising(self):
        from services import practice_validator as pv

        run = pv._Run()
        with patch.object(pv, "reference_result", side_effect=RunnerBusy()):
            pv._check_sql(run, {"schema_text_ar": "عربي"}, {"seed": 1})
        self.assertTrue(any(f.startswith("sql_runner:") for f in run.failures), run.failures)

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

    def fail_with(self, exc, lang="en"):
        from api.practice.models import PracticeAttemptV2

        inst = self.c.post("/api/v1/practice/v2/next/", {"template": "t-run"}, format="json").json()
        with patch("api.practice.views_v2.grade_sql_query", side_effect=exc):
            r = self.c.post(
                "/api/v1/practice/v2/instances/%d/attempt/" % inst["id"], {"submission": {"sql": "select 1"}},
                format="json", HTTP_ACCEPT_LANGUAGE=lang,
            )
        self.assertEqual(PracticeAttemptV2.objects.count(), 0)  # nothing is saved
        return r

    def test_runner_down_is_503_with_both_languages_and_nothing_is_saved(self):
        r = self.fail_with(RunnerFault("error"))
        self.assertEqual(r.status_code, 503)
        body = r.json()
        self.assertEqual(body["code"], "runner_unavailable")
        self.assertIn("not available", body["message"])
        self.assertIn("غير متاحة", body["detail_ar"])
        self.assertIn("غير متاحة", self.fail_with(RunnerFault("error"), "ar").json()["message"])

    def test_busy_is_503_with_retry_after_and_text(self):
        r = self.fail_with(RunnerBusy())
        self.assertEqual(r.status_code, 503)
        self.assertEqual(r.json()["code"], "runner_busy")
        self.assertEqual(r["Retry-After"], "2")
        self.assertIn("busy", r.json()["detail_en"])
        self.assertIn("مشغولة", r.json()["detail_ar"])

    def test_author_query_failure_says_the_question_failed_not_template_invalid(self):
        r = self.fail_with(SqlTemplateError("expected_sql does not run"))
        self.assertEqual(r.status_code, 422)
        self.assertEqual(r.json()["code"], "template_query_failed")
        self.assertIn("تعذّر", r.json()["detail_ar"])
