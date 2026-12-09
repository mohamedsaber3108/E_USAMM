import copy
import json
from pathlib import Path

from django.test import SimpleTestCase

from services import card_elements as ce
from services import scene_spec as ss
from services.card_public import strip_server_only
from services.tests.test_scene_spec import make_spec


def P(en, ar):
    return {"en": en, "ar": ar}


ALT = {"alt": P("Alt", "بديل"), "fallback": P("Fallback", "احتياطي")}

VALID = {
    "metric_panel": {"metrics": [{"label": P("Latency", "التأخير"), "values": ["200", "80"], "unit": "ms"}]},
    "toggle_compare": {"variants": [{"label": P("A", "أ"), "text": P("Slow", "بطيء")},
                                    {"label": P("B", "ب"), "text": P("Fast", "سريع")}]},
    "layered_zoom": {"levels": [{"title": P("Co", "ش"), "text": P("All", "كل")}]},
    "timeline_scrub": {"events": [{"when": "1990", "title": P("Start", "بداية")}]},
    "tradeoff_matrix": {"criteria": [{"label": P("Cost", "تكلفة"), "weight": 2}, {"label": P("Speed", "سرعة"), "weight": 3}],
                        "options": [{"label": P("A", "أ"), "scores": [1, 2]}, {"label": P("B", "ب"), "scores": [3, 4]}]},
    "annotated_chart": {"data": [{"label": P("Jan", "يناير"), "value": 3}, {"label": P("Feb", "فبراير"), "value": 6}],
                        "annotations": [{"at": 1, "text": P("Doubled", "تضاعف")}]},
    "persona_card": {"persona": P("Salma", "سلمى"), "goals": [P("Save", "وفر")], "pains": [P("Slow", "بطء")]},
    "conversation_sim": {"turns": [{"who": "them", "text": P("Hi", "مرحبا")}, {"who": "you", "text": P("Hello", "أهلا")}]},
    "document_annotate": {"document": P("Pay in 30 days", "ادفع خلال 30 يوما"),
                          "notes": [{"mark": P("30 days", "30 يوما"), "text": P("Short", "قصير")}]},
    "source_note": {"source": "WHO 2023"},
    "expert_tip": {"text": P("Tip", "نصيحة")},
    "common_mistake": {"text": P("Mistake", "خطأ")},
    "scale_stepper": {"levels": [{"label": P("1 user", "مستخدم"), "text": P("One box", "خادم واحد")},
                                 {"label": P("1M users", "مليون"), "text": P("Many boxes", "خوادم كثيرة")}]},
    "failure_injector": {"components": [{"label": P("DB", "قاعدة"), "effect": P("No saves", "لا حفظ")},
                                        {"label": P("Cache", "ذاكرة"), "effect": P("Slower", "أبطأ")}]},
    "decision_tree": {"nodes": [{"id": "a", "text": P("Is it urgent?", "عاجل؟"), "yes": "b", "no": "c"},
                                {"id": "b", "text": P("Do it now", "افعل الآن")},
                                {"id": "c", "text": P("Plan it", "خطط")}]},
    "framework_builder": {"pieces": [{"label": P("Plan", "خطة"), "text": P("Decide", "قرر")},
                                     {"label": P("Do", "نفذ"), "text": P("Act", "تصرف")},
                                     {"label": P("Check", "راجع"), "text": P("Measure", "قس")}]},
    "self_explanation": {"prompt": P("Explain it in your words", "اشرح بكلماتك")},
    "confidence_slider": {"prompt": P("How sure are you?", "ما مدى ثقتك؟")},
    "code_trace_stepper": {"steps": [{"code": "x = 1", "note": P("Set x", "عيّن س")},
                                     {"code": "if x < 2: x += 1", "note": P("Add one", "أضف واحدا")}]},
}


LIVE = {
    "live_poll": {"question": P("Which is faster?", "أيهما أسرع؟"),
                  "options": [P("Cache", "ذاكرة"), P("Disk", "قرص")]},
    "live_quiz": {"question": P("2 + 2?", "٢ + ٢؟"), "options": [P("3", "٣"), P("4", "٤")]},
    "live_word_cloud": {"prompt": P("One word for risk", "كلمة للمخاطرة")},
    "live_qa": {"prompt": P("Ask the speaker", "اسأل المحاضر")},
}


def spec_with(block, data):
    spec = make_spec()
    spec["beats"][0]["block"] = block
    spec["beats"][0]["data"] = {**data, **ALT}
    return spec


class RegistryTests(SimpleTestCase):
    def test_first_batch_matches_scene_blocks_and_has_samples(self):
        batches = set(ce.FIRST_BATCH) | set(ce.SECOND_BATCH)
        self.assertEqual(batches | set(ce.LIVE_BATCH), set(ss.DATA_BLOCKS))
        self.assertEqual(set(VALID), batches)
        self.assertEqual(set(LIVE), set(ce.LIVE_BATCH))
        self.assertEqual((len(ce.FIRST_BATCH), len(ce.SECOND_BATCH)), (12, 7))
        self.assertFalse(set(ce.FIRST_BATCH) & set(ce.SECOND_BATCH))
        self.assertTrue(ss.DATA_BLOCKS <= ss.BLOCKS and batches <= set(ce.ELEMENTS_V2))

    def test_frontend_registry_file_equals_scene_blocks(self):
        path = Path(__file__).resolve().parents[3] / "frontend/src/components/cards/experience/blocks/registry.json"
        if not path.exists():  # the backend image has no frontend folder
            self.skipTest("frontend registry.json not in this checkout")
        self.assertEqual(set(json.loads(path.read_text(encoding="utf-8"))["blocks"]), set(ss.BLOCKS))


class ElementValidationTests(SimpleTestCase):
    def test_every_first_batch_sample_is_valid_in_a_scene(self):
        for block, data in VALID.items():
            with self.subTest(block=block):
                self.assertEqual(ss.validate_scene_spec(spec_with(block, data)), [])
                self.assertEqual(ce.validate_element(block, {**data, **ALT}), [])

    def test_learner_view_keeps_data(self):
        spec = spec_with("expert_tip", VALID["expert_tip"])
        self.assertEqual(strip_server_only(spec)["beats"][0]["data"]["text"], P("Tip", "نصيحة"))

    def test_missing_data_alt_or_fallback_fails(self):
        for block in VALID:
            spec = make_spec()
            spec["beats"][0]["block"] = block
            self.assertTrue(ss.validate_scene_spec(spec), block)
            bad = spec_with(block, VALID[block])
            del bad["beats"][0]["data"]["alt"]
            self.assertTrue(any("alt" in e for e in ss.validate_scene_spec(bad)), block)

    def test_data_on_a_plain_block_fails(self):
        spec = make_spec()
        spec["beats"][0]["data"] = {"x": 1}
        self.assertTrue(any("only element blocks" in e for e in ss.validate_scene_spec(spec)))

    def test_markup_and_urls_are_rejected_in_items(self):
        for block, path in [("metric_panel", ("metrics", 0, "values", 0)), ("source_note", ("source",)),
                            ("conversation_sim", ("turns", 0, "text", "en")), ("persona_card", ("goals", 0, "ar"))]:
            data = copy.deepcopy(VALID[block])
            node = data
            for key in path[:-1]:
                node = node[key]
            node[path[-1]] = "<b>x</b>"
            with self.subTest(block=block):
                self.assertTrue(ce.validate_element(block, {**data, **ALT}))

    def test_unknown_item_key_wrong_type_and_size_fail(self):
        data = copy.deepcopy(VALID["metric_panel"])
        data["metrics"][0]["extra"] = 1
        self.assertTrue(any("unknown key" in e for e in ce.validate_element("metric_panel", {**data, **ALT})))
        data = copy.deepcopy(VALID["annotated_chart"])
        data["data"][0]["value"] = True
        self.assertTrue(ce.validate_element("annotated_chart", {**data, **ALT}))
        data["data"][0]["value"] = float("nan")
        self.assertTrue(ce.validate_element("annotated_chart", {**data, **ALT}))
        data = copy.deepcopy(VALID["toggle_compare"])
        data["variants"] = data["variants"][:1]
        self.assertTrue(any("2 to 4" in e for e in ce.validate_element("toggle_compare", {**data, **ALT})))

    def test_cross_checks(self):
        cases = {
            "tradeoff_matrix": lambda d: d["options"][0]["scores"].append(1),
            "annotated_chart": lambda d: d["annotations"][0].update(at=5),
            "conversation_sim": lambda d: d["turns"][0].update(who="bot"),
            "document_annotate": lambda d: d["notes"][0]["mark"].update(en="never in the text"),
            "decision_tree": lambda d: d["nodes"][1].update(yes="a", no="c"),
        }
        for block, mutate in cases.items():
            data = copy.deepcopy(VALID[block])
            mutate(data)
            with self.subTest(block=block):
                self.assertTrue(ce.validate_element(block, {**data, **ALT}))

    def test_second_batch_edge_cases(self):
        def bad(block, mutate):
            data = copy.deepcopy(VALID[block])
            mutate(data)
            return ce.validate_element(block, {**data, **ALT})

        self.assertTrue(bad("decision_tree", lambda d: d["nodes"][0].pop("no")))
        self.assertTrue(bad("decision_tree", lambda d: d["nodes"][0].update(yes="zzz")))
        self.assertTrue(bad("decision_tree", lambda d: d["nodes"][2].update(id="b")))
        self.assertTrue(bad("code_trace_stepper", lambda d: d["steps"][0].update(code="a\nb")))
        self.assertTrue(bad("code_trace_stepper", lambda d: d["steps"][0].update(code="x" * 121)))
        self.assertTrue(bad("framework_builder", lambda d: d["pieces"].pop()))
        self.assertTrue(bad("scale_stepper", lambda d: d["levels"].pop()))
        self.assertTrue(bad("failure_injector", lambda d: d["components"][0].update(effect="<b>x</b>")))
        self.assertTrue(bad("self_explanation", lambda d: d.update(prompt={"en": "x", "ar": ""})))
        self.assertTrue(bad("confidence_slider", lambda d: d.update(extra=1)))

    def test_unknown_block_is_still_rejected(self):
        spec = make_spec()
        spec["beats"][0]["block"] = "gantt_3d"
        self.assertTrue(ss.validate_scene_spec(spec))


def live_spec(block, data):
    spec = spec_with(block, data)
    if block == "live_quiz":
        spec["beats"][0]["check"] = {"type": "mcq", "prompt": P("Pick one", "اختر")}
        spec["beats"][0]["server"] = {"check_key": 1}
    return spec


class LiveBlockTests(SimpleTestCase):
    def test_every_live_sample_is_valid_in_a_scene(self):
        for block, data in LIVE.items():
            with self.subTest(block=block):
                self.assertEqual(ss.validate_scene_spec(live_spec(block, data)), [])
                self.assertEqual(ce.validate_element(block, {**data, **ALT}), [])

    def test_quiz_needs_a_check_and_its_key_never_reaches_the_learner(self):
        spec = spec_with("live_quiz", LIVE["live_quiz"])
        self.assertTrue(any("live_quiz needs a check" in e for e in ss.validate_scene_spec(spec)))
        shown = ss.learner_view(live_spec("live_quiz", LIVE["live_quiz"]))
        self.assertNotIn("server", shown["beats"][0])

    def test_bad_live_data_fails(self):
        def bad(block, mutate):
            data = copy.deepcopy(LIVE[block])
            mutate(data)
            return ce.validate_element(block, {**data, **ALT})

        self.assertTrue(bad("live_poll", lambda d: d["options"].pop()))
        self.assertTrue(bad("live_poll", lambda d: d["options"].extend([P("x", "س")] * 5)))
        self.assertTrue(bad("live_poll", lambda d: d["options"].__setitem__(0, P("<b>x</b>", "س"))))
        self.assertTrue(bad("live_quiz", lambda d: d.update(correct=1)))
        self.assertTrue(bad("live_quiz", lambda d: d["options"][0].update(extra="x")))
        self.assertTrue(bad("live_word_cloud", lambda d: d.update(prompt={"en": "x", "ar": ""})))
        self.assertTrue(bad("live_qa", lambda d: d.update(answers=[])))
