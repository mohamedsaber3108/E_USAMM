"""P14 S2 T02 and T03 through the learner API: sql_query and expression inputs, grading, no key in the payload."""

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from api.practice.models import ItemTemplate
from services.practice_validator import validate_template

BASE = "/api/v1/practice/v2/"

SPECS = {
    "sql_query": {
        "schema_sql": "CREATE TABLE t(a INTEGER); INSERT INTO t VALUES (1),(2),(3);",
        "expected_sql": "SELECT SUM(a) FROM t",
        "schema_text": "t(a) holds {n} rows to read",
        "schema_text_ar": "الجدول t(a) فيه {n} صفوف للقراءة",
    },
    "expression": {"expression": "n*x + 1", "variables": ["x"]},
}


@override_settings(PRACTICE_V2_ENABLED=True)
class SqlExprApiTests(TestCase):
    def setUp(self):
        cache.clear()
        user = get_user_model().objects.create_user(email="sq@example.com", password="pw-not-real-123")
        self.c = APIClient()
        self.c.force_authenticate(user)
        for family, spec in SPECS.items():
            t = ItemTemplate(
                code="t-" + family, family=family, title="Q", title_ar="س", stem="Stem {n}", stem_ar="سؤال {n}",
                param_schema=[{"name": "n", "kind": "int", "min": 2, "max": 99}], answer_spec=spec,
            )
            t.validation_report = validate_template(t)
            self.assertTrue(t.validation_report["passed"], t.validation_report["failures"])
            t.status = "published"
            t.save()

    def start(self, family):
        r = self.c.post(BASE + "next/", {"template": "t-" + family}, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        return r.json()

    def attempt(self, inst, sub):
        return self.c.post(BASE + "instances/%d/attempt/" % inst["id"], {"submission": sub}, format="json")

    def test_sql_input_shows_schema_text_and_hides_the_key(self):
        inst = self.start("sql_query")
        self.assertEqual(inst["inputs"]["type"], "sql_query")
        self.assertIn("rows to read", inst["inputs"]["schema"])
        self.assertNotIn("{n}", inst["inputs"]["schema"])
        for secret in ("INSERT", "expected_sql", "SUM(a)", "schema_sql"):
            self.assertNotIn(secret, str(inst))

    def test_sql_schema_text_follows_arabic(self):
        r = self.c.post(BASE + "next/", {"template": "t-sql_query"}, format="json", HTTP_ACCEPT_LANGUAGE="ar")
        self.assertIn("الجدول", r.json()["inputs"]["schema"])
        self.assertNotIn("{n}", r.json()["inputs"]["schema"])

    def test_sql_feedback_message_says_what_is_wrong_in_both_languages(self):
        inst = self.start("sql_query")
        body = self.attempt(inst, {"sql": "select a, a from t"}).json()
        self.assertEqual(body["feedback_key"], "sql_columns")
        self.assertIn("columns", body["message"])
        slow = self.attempt(
            inst, {"sql": "WITH RECURSIVE r(n) AS (SELECT 1 UNION ALL SELECT n+1 FROM r) SELECT COUNT(*) FROM r"}
        ).json()
        self.assertEqual(slow["feedback_key"], "sql_timeout")
        self.assertIn("too long", slow["message"])

    def test_sql_right_and_wrong_and_broken(self):
        inst = self.start("sql_query")
        ok = self.attempt(inst, {"sql": "select sum(a) from t"})
        self.assertEqual(ok.status_code, 201, ok.content)
        self.assertTrue(ok.json()["correct"])
        inst = self.start("sql_query")
        bad = self.attempt(inst, {"sql": "select max(a) from t"})
        self.assertFalse(bad.json()["correct"])
        self.assertNotIn("worked_solution", bad.json())
        broken = self.attempt(inst, {"sql": "delete from t"})
        self.assertEqual(broken.status_code, 201)
        self.assertEqual(broken.json()["feedback_key"], "sql_error")
        self.assertTrue(broken.json()["message"])

    def test_sql_bad_submission_is_400(self):
        inst = self.start("sql_query")
        for sub in ({"sql": ""}, {"sql": 5}, {"sql": "x" * 1001}, {}):
            self.assertEqual(self.attempt(inst, sub).status_code, 400, sub)

    def test_expression_input_lists_variables_and_grades(self):
        inst = self.start("expression")
        self.assertEqual(inst["inputs"], {"type": "expression", "variables": ["x"]})
        n = inst["stem"].split()[-1]
        good = self.attempt(inst, {"expression": "1 + x*%s" % n})
        self.assertEqual(good.status_code, 201, good.content)
        self.assertTrue(good.json()["correct"])
        wrong = self.attempt(self.start("expression"), {"expression": "x"})
        self.assertFalse(wrong.json()["correct"])
        self.assertEqual(self.attempt(inst, {"expression": "q+"}).json()["feedback_key"], "bad_expression")

    def test_expression_bad_submission_is_400(self):
        inst = self.start("expression")
        for sub in ({"expression": ""}, {"expression": 5}, {"expression": "x" * 301}, {}):
            self.assertEqual(self.attempt(inst, sub).status_code, 400, sub)
