import copy
from types import SimpleNamespace

from django.test import SimpleTestCase

from services import card_grammar as cg


def good_spec():
    def beat(i, en, ar, **kw):
        b = {"id": f"b{i}", "block": "explainer_canvas", "text": {"en": en, "ar": ar},
             "ops": [{"op": "highlight", "target": "e0"}], "reveal": "auto"}
        b.update(kw)
        return b

    return {
        "elements": [
            {"id": "e0", "kind": "box", "x": 0, "y": 0, "style": "primary", "label": {"en": "Cache", "ar": "الذاكرة المؤقتة"}},
            {"id": "e1", "kind": "box", "x": 3, "y": 0, "style": "accent", "label": {"en": "Server", "ar": "الخادم"}},
        ],
        "beats": [
            beat(0, "Why is the page slow?", "لماذا الصفحة بطيئة؟"),
            beat(1, "Ask the cache first.", "اسأل الذاكرة المؤقتة أولا.", reveal="after_check",
                 check={"type": "predict", "prompt": {"en": "Hit or miss?", "ar": "إصابة أم فشل؟"}},
                 server={"check_key": "hit"}),
            beat(2, "A miss goes to the server.", "الفشل يذهب إلى الخادم."),
            beat(3, "A cache saves repeat work.", "الذاكرة المؤقتة توفر العمل المتكرر."),
        ],
    }


def rules(findings):
    return [f["rule"] for f in findings]


class GrammarTests(SimpleTestCase):
    def test_good_spec_has_no_findings(self):
        self.assertEqual(cg.check(good_spec()), [])

    def test_invalid_spec_gives_one_finding(self):
        self.assertEqual(rules(cg.check({"beats": []})), ["spec_invalid"])

    def test_words_per_beat_en_and_ar(self):
        s = good_spec()
        s["beats"][2]["text"]["en"] = " ".join(["word"] * 26)
        s["beats"][2]["text"]["ar"] = " ".join(["كلمة"] * 31)
        self.assertEqual(rules(cg.check(s)), ["words_per_beat", "words_per_beat"])
        s["beats"][2]["text"]["en"] = " ".join(["word"] * 25)
        s["beats"][2]["text"]["ar"] = " ".join(["كلمة"] * 30)
        self.assertEqual(cg.check(s), [])

    def test_hook_first(self):
        s = good_spec()
        s["beats"][0]["text"]["en"] = "Pages can be slow."
        self.assertEqual(rules(cg.check(s)), ["hook_first"])
        s["beats"][0]["reveal"] = "click"  # an active first beat is a hook too
        self.assertEqual(cg.check(s), [])

    def test_takeaway_last(self):
        s = good_spec()
        s["beats"][3]["block"] = "micro_check"
        self.assertEqual(rules(cg.check(s)), ["takeaway_last"])

    def test_active_moment_every_three_beats(self):
        s = good_spec()
        s["beats"][1].pop("check")
        s["beats"][1].pop("server")
        s["beats"][1]["reveal"] = "auto"
        # all four beats are passive now (beat 0 asks a question but is not active)
        self.assertEqual(rules(cg.check(s)), ["active_moment"])

    def test_alt_text(self):
        s = good_spec()
        s["elements"][0]["label"]["en"] = "e0"
        s["elements"][1]["label"]["ar"] = "123"
        self.assertEqual(rules(cg.check(s)), ["alt_text", "alt_text"])

    def test_glossary(self):
        s = good_spec()
        term = {"en": "cache", "ar": "الذاكرة المؤقتة", "ar_variants": ["الكاش"]}
        self.assertEqual(cg.check(s, [term]), [])
        s["beats"][1]["text"]["ar"] = "اسأل المخزن أولا."
        found = cg.check(s, [term])
        self.assertEqual(rules(found), ["glossary"])
        self.assertTrue(all(f["severity"] == "warn" for f in found))

    def test_input_not_changed(self):
        s = good_spec()
        before = copy.deepcopy(s)
        cg.check(s)
        self.assertEqual(s, before)


class CourseHookTests(SimpleTestCase):
    def test_cards_without_experience_are_skipped(self):
        self.assertEqual(cg.check_course_cards([SimpleNamespace(id=1)]), [])

    def test_draft_is_skipped_and_published_reports_card_id(self):
        bad = good_spec()
        bad["beats"][0]["text"]["en"] = "Pages can be slow."
        draft = SimpleNamespace(id=1, experience=SimpleNamespace(spec=bad, status="draft"))
        live = SimpleNamespace(id=2, experience=SimpleNamespace(spec=bad, status="published"))
        found = cg.check_course_cards([draft, live])
        self.assertEqual([(f["rule"], f["card_id"]) for f in found], [("hook_first", 2)])
