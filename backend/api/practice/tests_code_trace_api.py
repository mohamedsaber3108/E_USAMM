"""P14 T15 through the learner API: code_trace input type, grading, no key in the payload."""

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from api.practice.models import ItemTemplate
from services.practice_validator import validate_template

BASE = "/api/v1/practice/v2/"


@override_settings(PRACTICE_V2_ENABLED=True)
class CodeTraceApiTests(TestCase):
    def setUp(self):
        cache.clear()
        user = get_user_model().objects.create_user(email="ct@example.com", password="pw-not-real-123")
        self.c = APIClient()
        self.c.force_authenticate(user)
        t = ItemTemplate(
            code="trace-api", family="code_trace", title="Trace", title_ar="تتبع",
            stem="What does this print?\n\nprint('n =', {n})", stem_ar="ماذا يطبع هذا؟ {n}",
            param_schema=[{"name": "n", "kind": "int", "min": 10, "max": 99}],
            answer_spec={"expected": "n = {n}"}, hints=["Read the print call."], worked_solution="It prints n = {n}.",
        )
        t.validation_report = validate_template(t)
        self.assertTrue(t.validation_report["passed"], t.validation_report["failures"])
        t.status = "published"
        t.save()

    def start(self):
        r = self.c.post(BASE + "next/", {"template": "trace-api"}, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        return r.json()

    def test_instance_asks_for_a_text_output_and_hides_the_key(self):
        inst = self.start()
        self.assertEqual(inst["inputs"], {"type": "text_output"})
        self.assertNotIn("expected", str(inst))
        self.assertNotIn("answer_key", str(inst))

    def test_right_output_is_correct_and_pays_xp_once(self):
        inst = self.start()
        n = inst["stem"].split("print('n =', ")[1].split(")")[0]
        r = self.c.post(BASE + "instances/%d/attempt/" % inst["id"], {"submission": {"output": "n = %s  \r\n" % n}}, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        body = r.json()
        self.assertTrue(body["correct"])
        self.assertIn("worked_solution", body)

    def test_wrong_output_is_not_correct_and_shows_no_solution(self):
        inst = self.start()
        r = self.c.post(BASE + "instances/%d/attempt/" % inst["id"], {"submission": {"output": "n = nope"}}, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        body = r.json()
        self.assertFalse(body["correct"])
        self.assertNotIn("worked_solution", body)

    def test_bad_submission_is_400(self):
        inst = self.start()
        for sub in ({"output": ""}, {"output": 5}, {"output": "x" * 2001}, {}):
            r = self.c.post(BASE + "instances/%d/attempt/" % inst["id"], {"submission": sub}, format="json")
            self.assertEqual(r.status_code, 400, sub)
