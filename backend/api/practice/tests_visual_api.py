"""P14 S2 T04 and T06 through the learner API: inputs, server grading, no key, kill switch ON and OFF."""

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from api.practice.models import ItemTemplate
from services.practice_validator import validate_template

BASE = "/api/v1/practice/v2/"
SCHEMA = [{"name": "n", "kind": "int", "min": 10, "max": 90}]

SPECS = {
    "chart_read": {
        "chart": {"kind": "line", "labels": ["A", "B"], "series": [{"name": "S", "values": ["n", "n + 7"]}]},
        "expression": "n + 7", "unit": "kg",
    },
    "diagnosis_logs": {
        "log": "pool {n}/100", "correct": "Pool is full", "distractors": ["Disk full", "Bad DNS"],
    },
    "design_critique": {
        "regions": [
            {"id": "a", "label": "Top", "label_ar": "أعلى", "x": 0, "y": 0, "w": 100, "h": 20},
            {"id": "b", "label": "Button", "label_ar": "زر", "x": 10, "y": 30, "w": 30, "h": 10},
        ],
        "flawed": ["b"],
    },
}


def make(family):
    t = ItemTemplate(
        code="v-" + family.replace("_", "-"), family=family, title="T " + family, title_ar="عنوان",
        stem="Study this. n is {n}.", stem_ar="ادرس هذا. {n}", param_schema=SCHEMA, answer_spec=SPECS[family],
        hints=["Look again."], worked_solution="Done {n}.",
    )
    t.validation_report = validate_template(t)
    assert t.validation_report["passed"], t.validation_report["failures"]
    t.status = "published"
    t.save()
    return t


@override_settings(PRACTICE_V2_ENABLED=True)
class VisualFamiliesApiTests(TestCase):
    def setUp(self):
        cache.clear()
        self.user = get_user_model().objects.create_user(email="vis@example.com", password="pw-not-real-123")
        self.c = APIClient()
        self.c.force_authenticate(self.user)
        for fam in SPECS:
            make(fam)

    def start(self, family):
        r = self.c.post(BASE + "next/", {"template": "v-" + family.replace("_", "-")}, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        return r.json()

    def attempt(self, inst, submission):
        return self.c.post(BASE + "instances/%d/attempt/" % inst["id"], {"submission": submission}, format="json")

    def test_chart_read_shows_a_chart_and_grades_on_the_server(self):
        inst = self.start("chart_read")
        n = int(inst["stem"].split("n is ")[1].rstrip("."))
        inputs = inst["inputs"]
        self.assertEqual(inputs["type"], "number")
        self.assertTrue(inputs["has_unit"])
        self.assertEqual(inputs["chart"]["series"][0]["values"], [float(n), float(n + 7)])
        self.assertNotIn("expression", str(inst))
        bad = self.attempt(inst, {"value": str(n), "unit": "kg"})
        self.assertFalse(bad.json()["correct"])
        ok = self.attempt(inst, {"value": str(n + 7), "unit": "kg"})
        self.assertTrue(ok.json()["correct"])

    def test_diagnosis_logs_shows_the_log_and_hides_the_key(self):
        inst = self.start("diagnosis_logs")
        self.assertEqual(inst["inputs"]["type"], "single_choice")
        self.assertIn("/100", inst["inputs"]["log"])
        texts = [o["text"] for o in inst["inputs"]["options"]]
        self.assertEqual(sorted(texts), ["Bad DNS", "Disk full", "Pool is full"])
        right = [o["id"] for o in inst["inputs"]["options"] if o["text"] == "Pool is full"][0]
        self.assertNotIn("correct", str(inst["inputs"]).replace("correct_", ""))
        self.assertTrue(self.attempt(inst, {"choice": right}).json()["correct"])

    def test_design_critique_hides_the_flaw_and_grades_picks(self):
        inst = self.start("design_critique")
        self.assertEqual(inst["inputs"]["type"], "hotspots")
        self.assertEqual([r["id"] for r in inst["inputs"]["regions"]], ["a", "b"])
        self.assertNotIn("flawed", str(inst))
        miss = self.attempt(inst, {"selected": ["a"]}).json()
        self.assertFalse(miss["correct"])
        self.assertNotIn("worked_solution", miss)
        self.assertTrue(self.attempt(inst, {"selected": ["b"]}).json()["correct"])

    def test_design_critique_labels_follow_arabic(self):
        inst = self.c.post(BASE + "next/", {"template": "v-design-critique"}, format="json", HTTP_ACCEPT_LANGUAGE="ar").json()
        self.assertEqual(inst["inputs"]["regions"][0]["label"], "أعلى")

    def test_bad_submissions_are_400(self):
        inst = self.start("design_critique")
        for sub in ({"selected": []}, {"selected": ["zzz"]}, {"selected": "b"}):
            self.assertEqual(self.attempt(inst, sub).status_code, 400, sub)

    def test_switch_off_hides_every_visual_family(self):
        with override_settings(PRACTICE_V2_ENABLED=False):
            for fam in SPECS:
                r = self.c.post(BASE + "next/", {"template": "v-" + fam.replace("_", "-")}, format="json")
                self.assertEqual(r.status_code, 404, fam)
        self.assertEqual(self.c.get(BASE + "templates/").status_code, 200)
