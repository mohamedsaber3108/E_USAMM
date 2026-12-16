"""P23 PR1: patterns, element registry, richness score, gate 11, report command."""

from io import StringIO

from django.core.management import call_command
from django.test import SimpleTestCase, TestCase, override_settings

from api.courses.models import Card
from services import card_elements as el
from services import card_patterns as pat
from services import card_richness as rich
from services import quality_bar as qb
from services.quality_assurance_service import get_quality_assurance_service
from services.tests.test_quality_bar import CourseFixtureMixin


def thin(card_id="k1"):
    return {"card_id": card_id, "card_type": "knowledge", "variant": "", "title": "Cache",
            "content": "A cache stores data.", "title_ar": "", "content_ar": "",
            "details": {}, "details_ar": {}}


def rich_card(card_id="k1"):
    return {
        "card_id": card_id, "card_type": "knowledge", "variant": "",
        "title": "A cache makes repeat reads cheap",
        "content": "For example, a shop keeps popular items at the front desk.",
        "title_ar": "الذاكرة المؤقتة تجعل القراءة المتكررة رخيصة",
        "content_ar": "مثال: متجر يضع الأشياء الشائعة عند المكتب.",
        "details": {"whyItMatters": "Used in every busy site.", "expertTip": "Set an expiry.",
                    "source": "Docs", "pattern": "scale_up_story",
                    "elements": ["scale_stepper", "metric_panel"]},
        "details_ar": {"whyItMatters": "تُستخدم في كل موقع مزدحم.", "expertTip": "حدد مدة انتهاء.",
                       "source": "مستندات", "pattern": "scale_up_story",
                       "elements": ["scale_stepper", "metric_panel"]},
        "has_citation": True,
    }


class PatternTest(SimpleTestCase):
    def test_24_patterns_with_en_and_ar_names(self):
        self.assertEqual(len(pat.PATTERNS), 24)
        for p in pat.PATTERNS.values():
            self.assertTrue(p.name_en.strip() and p.name_ar.strip() and p.beats and p.required, p.id)
            self.assertTrue(any("\u0600" <= ch <= "\u06ff" for ch in p.name_ar), p.id)

    def test_required_elements_are_registered(self):
        for p in pat.PATTERNS.values():
            for e in p.required + p.optional:
                self.assertTrue(el.is_known(e), f"{p.id}: {e}")

    def test_validate_pattern_use(self):
        self.assertEqual(pat.validate_pattern_use("scale_up_story", ["scale_stepper", "metric_panel"]), [])
        self.assertEqual(len(pat.validate_pattern_use("scale_up_story", ["scale_stepper"])), 1)
        self.assertEqual(len(pat.validate_pattern_use("nope", [])), 1)

    def test_variety_rule(self):
        ok = ["zoom_levels", "data_story", "zoom_levels", "mini_case", "find_the_error"]
        self.assertEqual(pat.check_variety(ok, ["what_if_slider"]), [])
        bad = pat.check_variety(["a", "a", "a"], [])
        self.assertEqual(len(bad), 3)


class ElementTest(SimpleTestCase):
    def good(self):
        pair = {"en": "x", "ar": "س"}
        return {"metrics": [{"label": pair, "values": ["1"]}], "alt": pair, "fallback": pair}

    def test_valid_element(self):
        self.assertEqual(el.validate_element("metric_panel", self.good()), [])

    def test_missing_param_alt_and_unknown_key(self):
        p = self.good()
        del p["metrics"]
        del p["alt"]
        p["extra"] = 1
        self.assertEqual(len(el.validate_element("metric_panel", p)), 3)

    def test_arabic_text_required(self):
        p = self.good()
        p["fallback"] = {"en": "x", "ar": ""}
        self.assertEqual(len(el.validate_element("metric_panel", p)), 1)

    def test_unknown_element(self):
        self.assertEqual(len(el.validate_element("zzz", {})), 1)

    def test_every_element_has_en_ar_names(self):
        for e in el.ELEMENTS_V2.values():
            self.assertTrue(e.name_en and e.name_ar)


class ScoreTest(SimpleTestCase):
    def test_thin_card_scores_low(self):
        s = rich.score_card(thin())
        self.assertLess(s["score"], rich.CARD_THRESHOLD)
        self.assertEqual(s["parts"]["visual"], 0)

    def test_rich_card_scores_high(self):
        quiz = {"card_id": "q1", "card_type": "quiz", "title": "t", "content": "c"}
        s = rich.score_card(rich_card(), [quiz])
        self.assertGreaterEqual(s["score"], rich.CARD_THRESHOLD)
        self.assertEqual(s["score"], 100)

    def test_active_moment_looks_ahead_two_cards_only(self):
        quiz = {"card_id": "q", "card_type": "quiz", "title": "t", "content": "c"}
        far = [thin("a"), thin("b"), quiz]
        near = [thin("a"), quiz]
        self.assertEqual(rich.score_card(thin(), far)["parts"]["active_moment"], 0)
        self.assertEqual(rich.score_card(thin(), near)["parts"]["active_moment"], 15)

    def test_decorative_image_is_not_a_visual(self):
        c = thin()
        c["details"] = {"visualElements": {"type": "image", "url": "x"}}
        self.assertEqual(rich.score_card(c)["parts"]["visual"], 0)
        c["details"] = {"visualElements": {"type": "diagram", "steps": []}}
        self.assertEqual(rich.score_card(c)["parts"]["visual"], 20)

    def test_en_ar_parity_costs_clarity(self):
        c = rich_card()
        self.assertEqual(rich.score_card(c)["parts"]["clarity"], 10)
        c["content_ar"] = ""
        self.assertEqual(rich.score_card(c)["parts"]["clarity"], 3)
        c = rich_card()
        c["details_ar"] = {"whyItMatters": "x"}
        self.assertEqual(rich.score_card(c)["parts"]["clarity"], 7)

    def test_lesson_average_threshold(self):
        quiz = {"card_id": "q", "card_type": "quiz", "title": "t", "content": "c"}
        good = rich.score_lesson([rich_card("a"), rich_card("b")])
        self.assertTrue(good["passes"])
        mixed = rich.score_lesson([rich_card("a"), thin("b"), quiz])
        self.assertFalse(mixed["passes"])


def _spec_card(card_id, data):
    beat = {"id": "b1", "block": "metric_panel", "text": {"en": "t", "ar": "ن"}, "ops": [], "reveal": "auto", "data": data}
    return {"card_id": card_id, "spec": {"elements": [], "beats": [beat]}}


class A11yMissingTest(SimpleTestCase):
    ALT = {"en": "A chart", "ar": "رسم"}

    def test_description_in_both_languages_is_clean(self):
        self.assertEqual(rich.a11y_missing(_spec_card("c", {"alt": self.ALT})), [])

    def test_missing_or_half_description_is_reported(self):
        self.assertEqual(rich.a11y_missing(_spec_card("c", {})), ["b1"])
        self.assertEqual(rich.a11y_missing(_spec_card("c", {"alt": {"en": "A chart", "ar": " "}})), ["b1"])

    def test_card_without_spec_or_with_plain_block_is_clean(self):
        self.assertEqual(rich.a11y_missing(thin()), [])
        plain = _spec_card("c", None)
        plain["spec"]["beats"][0]["block"] = "explainer_canvas"
        self.assertEqual(rich.a11y_missing(plain), [])

    def test_findings_are_warning_lines_and_do_not_change_the_score(self):
        bad, good = _spec_card("bad", {}), _spec_card("good", {"alt": self.ALT})
        result = rich.score_course_cards([bad, good])
        self.assertEqual([m["card_id"] for m in result["a11y_missing"]], ["bad"])
        lines = rich.a11y_findings(result)
        self.assertEqual(len(lines), 1)
        self.assertTrue(lines[0].startswith("Accessibility:"))
        self.assertEqual(rich.score_card(bad)["score"], rich.score_card(good)["score"])


class GateAndPublishTest(CourseFixtureMixin, TestCase):
    def test_gate_not_run_without_cards(self):
        self.assertEqual(qb.gate_11_richness(self._make(cards=0))["status"], "not_run")

    def test_thin_course_warns_by_default(self):
        gate = qb.gate_11_richness(self._make(cards=3))
        self.assertEqual(gate["status"], "warn")
        self.assertFalse(gate["details"]["blocking"])

    @override_settings(CARD_RICHNESS_BLOCKING=True)
    def test_thin_course_fails_when_blocking_on(self):
        self.assertEqual(qb.gate_11_richness(self._make(cards=3))["status"], "fail")

    def test_gate_11_is_registered_and_not_required(self):
        self.assertIn(11, qb._LIVE)
        self.assertNotIn(11, qb.REQUIRED_GATES)

    def _publish(self, course):
        return get_quality_assurance_service().validate_for_publishing(course)

    def test_report_only_does_not_block_publish(self):
        course = self._make(cards=3)
        result = self._publish(course)
        text = " ".join(result.get("warnings", []))
        self.assertIn("Card richness", text)
        self.assertFalse([i for i in result.get("blocking_issues", []) if "Card richness" in i])

    @override_settings(CARD_RICHNESS_BLOCKING=True)
    def test_blocking_on_adds_blocking_issues(self):
        result = self._publish(self._make(cards=3))
        self.assertTrue([i for i in result["blocking_issues"] if "Card richness" in i])

    def test_command_is_read_only_and_prints_scores(self):
        course = self._make(cards=3)
        before = list(Card.objects.filter(course=course).values_list("pk", "updated_at"))
        out = StringIO()
        call_command("richness_report", "--cards", stdout=out)
        text = out.getvalue()
        self.assertIn(f"course {course.pk}", text)
        self.assertIn("LOW", text)
        self.assertIn("blocking=off", text)
        self.assertEqual(before, list(Card.objects.filter(course=course).values_list("pk", "updated_at")))
