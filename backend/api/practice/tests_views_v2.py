import json

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from api.gamification.models import XPTransaction
from api.practice.models import ItemInstance, ItemTemplate, PracticeAttemptV2
from services.practice_graders import build_mcq_options

BASE = "/api/v1/practice/v2/"
BANNED_KEYS = {
    "answer_key", "answer_spec", "distractors", "tolerance", "expression", "seed",
    "validation_report", "labels", "shuffle",
}

TEMPLATES = {
    "mcq_param": dict(
        title="Pick", stem="Pick the answer {a}", stem_ar="اختر {a}",
        param_schema=[{"name": "a", "kind": "int", "min": 2, "max": 9}],
        answer_spec={"correct": "answer-{a}", "distractors": ["bad-one", "bad-two", "bad-{a}"]},
        hints=["First hint {a}", {"text": "Second hint"}],
        worked_solution="The answer is answer-{a}.",
    ),
    "multi_select": dict(
        title="Pick many", stem="Pick all {n}", stem_ar="اختر الكل {n}",
        param_schema=[{"name": "n", "kind": "int", "min": 1, "max": 3}],
        answer_spec={
            "options": ["a", "b", "c"], "correct": ["a", "c"],
            "labels": {"a": "Alpha {n}", "b": "Beta", "c": "Gamma"},
        },
        hints=["Look again"],
        worked_solution="A and C.",
    ),
    "numeric_calc": dict(
        title="Multiply", stem="{a} times {b}", stem_ar="{a} في {b}",
        param_schema=[{"name": "a", "kind": "int", "min": 2, "max": 9}, {"name": "b", "kind": "int", "min": 2, "max": 9}],
        answer_spec={"expression": "a*b", "tolerance": {"abs": 0}, "unit": "EGP"},
        hints=["Multiply"],
        worked_solution="{a} x {b}.",
    ),
}


def right_answer(inst):
    fam = inst.template.family
    if fam == "mcq_param":
        want = "answer-%s" % inst.params["a"]
        opt = [o for o in build_mcq_options(inst.answer_key, inst.params, inst.seed) if o["text"] == want][0]
        return {"choice": opt["id"]}
    if fam == "multi_select":
        return {"selected": ["a", "c"]}
    return {"value": inst.params["a"] * inst.params["b"], "unit": "EGP"}


def wrong_answer(inst):
    fam = inst.template.family
    if fam == "mcq_param":
        want = "bad-one"
        opt = [o for o in build_mcq_options(inst.answer_key, inst.params, inst.seed) if o["text"] == want][0]
        return {"choice": opt["id"]}
    if fam == "multi_select":
        return {"selected": ["b"]}
    return {"value": 10 ** 6, "unit": "EGP"}


def keys_in(obj):
    found = set()
    if isinstance(obj, dict):
        for k, v in obj.items():
            found.add(k)
            found |= keys_in(v)
    elif isinstance(obj, list):
        for v in obj:
            found |= keys_in(v)
    return found


@override_settings(PRACTICE_V2_ENABLED=True)
class PracticeV2ApiTests(TestCase):
    def setUp(self):
        cache.clear()
        User = get_user_model()
        self.user = User.objects.create_user(email="v2a@example.com", password="pw-not-real-123")
        self.other = User.objects.create_user(email="v2b@example.com", password="pw-not-real-123")
        for family, kw in TEMPLATES.items():
            ItemTemplate.objects.create(code="t-" + family.replace("_", "-"), family=family, status="published", **kw)
        ItemTemplate.objects.create(code="t-draft", family="numeric_calc", status="draft", title="D", stem="x")
        self.c = APIClient()
        self.c.force_authenticate(self.user)

    def test_anonymous_writes_are_refused_when_flag_on(self):
        # CI regression: the anonymous-write probe needs 401/403 here, not 404.
        anon = APIClient()
        for path in ("next/", "instances/1/attempt/", "instances/1/hint/", "instances/1/reveal/"):
            for method in ("post", "put", "patch", "delete"):
                r = getattr(anon, method)(BASE + path, {}, format="json")
                self.assertIn(r.status_code, (401, 403), (method, path, r.status_code))

    def code(self, family):
        return "t-" + family.replace("_", "-")

    def new(self, family, client=None):
        r = (client or self.c).post(BASE + "next/", {"template": self.code(family)}, format="json")
        self.assertIn(r.status_code, (200, 201), r.content)
        return r.json()

    def attempt(self, iid, body, key=None, client=None):
        headers = {"HTTP_IDEMPOTENCY_KEY": key} if key else {}
        return (client or self.c).post(BASE + "instances/%s/attempt/" % iid, {"submission": body}, format="json", **headers)

    def xp(self):
        return XPTransaction.objects.filter(user=self.user, source="practice_item").count()

    def test_templates_list_published_only_no_key(self):
        r = self.c.get(BASE + "templates/")
        self.assertEqual(r.status_code, 200)
        codes = {t["code"] for t in r.json()}
        self.assertEqual(codes, {self.code(f) for f in TEMPLATES})
        self.assertFalse(keys_in(r.json()) & BANNED_KEYS)

    def test_no_key_in_any_learner_response_each_family(self):
        for family in TEMPLATES:
            with self.subTest(family=family):
                data = self.new(family)
                iid = data["id"]
                detail = self.c.get(BASE + "instances/%s/" % iid).json()
                hint = self.c.post(BASE + "instances/%s/hint/" % iid).json()
                wrong = self.attempt(iid, wrong_answer(ItemInstance.objects.get(pk=iid))).json()
                for body in (data, detail, hint, wrong):
                    self.assertFalse(keys_in(body) & BANNED_KEYS, body)
                    self.assertNotIn("worked_solution", body)
                for opt in detail["inputs"].get("options", []):
                    self.assertEqual(set(opt), {"id", "text"})
                self.assertEqual(wrong["correct"], False)
                if family == "multi_select":
                    self.assertEqual(wrong["per_part"], {})
                self.assertEqual(wrong["xp_awarded"], 0)
                if family == "numeric_calc":
                    expected = str(ItemInstance.objects.get(pk=iid).params["a"] * ItemInstance.objects.get(pk=iid).params["b"])
                    self.assertNotIn('"%s"' % expected, json.dumps(detail["inputs"]))

    def test_other_users_instance_is_404(self):
        iid = self.new("numeric_calc")["id"]
        o = APIClient()
        o.force_authenticate(self.other)
        inst = ItemInstance.objects.get(pk=iid)
        self.assertEqual(o.get(BASE + "instances/%s/" % iid).status_code, 404)
        self.assertEqual(self.attempt(iid, right_answer(inst), client=o).status_code, 404)
        self.assertEqual(o.post(BASE + "instances/%s/hint/" % iid).status_code, 404)
        self.assertEqual(o.post(BASE + "instances/%s/reveal/" % iid).status_code, 404)

    def test_replay_same_key_same_result_one_xp(self):
        for family in TEMPLATES:
            with self.subTest(family=family):
                iid = self.new(family)["id"]
                body = right_answer(ItemInstance.objects.get(pk=iid))
                before = self.xp()
                first = self.attempt(iid, body, key="k-" + family)
                second = self.attempt(iid, body, key="k-" + family)
                self.assertEqual(first.status_code, 201)
                self.assertEqual(second.status_code, 200)
                self.assertEqual(first.json(), second.json())
                self.assertTrue(first.json()["correct"])
                self.assertGreater(first.json()["xp_awarded"], 0)
                self.assertEqual(self.xp(), before + 1)
                self.assertEqual(PracticeAttemptV2.objects.filter(user=self.user, idempotency_key="k-" + family).count(), 1)

    def test_key_reused_on_other_instance_is_409(self):
        a = self.new("numeric_calc")["id"]
        b = self.new("mcq_param")["id"]
        self.attempt(a, wrong_answer(ItemInstance.objects.get(pk=a)), key="same")
        r = self.attempt(b, wrong_answer(ItemInstance.objects.get(pk=b)), key="same")
        self.assertEqual(r.status_code, 409)

    def test_second_pass_pays_zero(self):
        iid = self.new("numeric_calc")["id"]
        body = right_answer(ItemInstance.objects.get(pk=iid))
        first = self.attempt(iid, body, key="p1").json()
        second = self.attempt(iid, body, key="p2").json()
        self.assertGreater(first["xp_awarded"], 0)
        self.assertEqual(second["xp_awarded"], 0)
        self.assertTrue(second["correct"])
        self.assertEqual(self.xp(), 1)

    def test_reveal_then_pass_pays_zero(self):
        iid = self.new("mcq_param")["id"]
        r = self.c.post(BASE + "instances/%s/reveal/" % iid)
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.json()["revealed"])
        res = self.attempt(iid, right_answer(ItemInstance.objects.get(pk=iid)), key="r1").json()
        self.assertTrue(res["correct"])
        self.assertEqual(res["xp_awarded"], 0)
        self.assertEqual(self.xp(), 0)

    def test_hint_costs_xp_and_runs_out(self):
        iid = self.new("mcq_param")["id"]
        h1 = self.c.post(BASE + "instances/%s/hint/" % iid).json()
        self.assertTrue(h1["hint"].startswith("First hint"))
        self.assertEqual(h1["hints_left"], 1)
        self.assertEqual(self.c.post(BASE + "instances/%s/hint/" % iid).json()["hint"], "Second hint")
        self.assertEqual(self.c.post(BASE + "instances/%s/hint/" % iid).status_code, 409)
        res = self.attempt(iid, right_answer(ItemInstance.objects.get(pk=iid)), key="h").json()
        self.assertEqual(res["hints_used"], 2)
        self.assertEqual(res["xp_awarded"], 5)

    def test_next_returns_open_instance_then_new_after_pass(self):
        first = self.new("numeric_calc")
        again = self.new("numeric_calc")
        self.assertEqual(first["id"], again["id"])
        self.attempt(first["id"], right_answer(ItemInstance.objects.get(pk=first["id"])), key="n1")
        nxt = self.new("numeric_calc")
        self.assertNotEqual(first["id"], nxt["id"])
        self.assertEqual(nxt["attempt_no"], 2)

    def test_next_refuses_unpublished_template(self):
        r = self.c.post(BASE + "next/", {"template": "t-draft"}, format="json")
        self.assertEqual(r.status_code, 404)

    def test_bad_submissions_are_400_and_not_stored(self):
        iid = self.new("numeric_calc")["id"]
        for body in ({}, {"value": ""}, {"value": "abc"}):
            r = self.attempt(iid, body, key="bad-%d" % len(body))
            self.assertEqual(r.status_code, 400, body)
        r = self.c.post(BASE + "instances/%s/attempt/" % iid, {"submission": "x"}, format="json")
        self.assertEqual(r.status_code, 400)
        self.assertFalse(PracticeAttemptV2.objects.filter(user=self.user, correct=True).exists())
        self.assertFalse(PracticeAttemptV2.objects.exclude(idempotency_key__startswith="state:").exists())

    def test_anonymous_is_401(self):
        iid = self.new("numeric_calc")["id"]
        anon = APIClient()
        for method, url in (
            ("get", BASE + "templates/"),
            ("post", BASE + "next/"),
            ("get", BASE + "instances/%s/" % iid),
            ("post", BASE + "instances/%s/attempt/" % iid),
            ("post", BASE + "instances/%s/hint/" % iid),
            ("post", BASE + "instances/%s/reveal/" % iid),
        ):
            self.assertEqual(getattr(anon, method)(url).status_code, 401, url)

    def test_legacy_urls_unchanged(self):
        self.assertEqual(self.c.get("/api/v1/practice/problems/").status_code, 200)
        self.assertEqual(self.c.get("/api/v1/practice/history/").status_code, 200)
        self.assertEqual(self.c.post("/api/v1/practice/problems/999999/submit/", {"submission": "x"}, format="json").status_code, 404)


class PracticeV2FlagOffTests(TestCase):
    def test_flag_off_is_404_for_everyone(self):
        user = get_user_model().objects.create_user(email="off@example.com", password="pw-not-real-123")
        tpl = ItemTemplate.objects.create(code="off", family="numeric_calc", status="published", title="T", stem="s")
        inst = ItemInstance.objects.create(template=tpl, user=user)
        signed, anon = APIClient(), APIClient()
        signed.force_authenticate(user)
        urls = [
            ("get", BASE + "templates/"), ("post", BASE + "next/"), ("get", BASE + "instances/%s/" % inst.pk),
            ("post", BASE + "instances/%s/attempt/" % inst.pk), ("post", BASE + "instances/%s/hint/" % inst.pk),
            ("post", BASE + "instances/%s/reveal/" % inst.pk),
        ]
        for client in (signed, anon):
            for method, url in urls:
                self.assertEqual(getattr(client, method)(url).status_code, 404, url)
