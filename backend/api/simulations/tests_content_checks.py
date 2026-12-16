"""H1 (P25 A5-T4): content checks. The Quality Bar call is replaced; richness and parity run for real."""
from unittest import mock

from django.test import SimpleTestCase

from api.simulations.engine.kinds import content_checks as cc

BAR = "api.simulations.engine.kinds.content_checks.qb.run_quality_bar"


def bar(status, reason=""):
    return {"mode": "warn", "overall": status, "would_block": False,
            "gates": [{"gate": 1, "name": "grounding_coverage", "status": status, "reason": reason, "details": {}}]}


def rich_card(cid):
    details = {
        "example": "A shop that restocks weekly.", "whyItMatters": "Stock-outs cost sales.",
        "commonMistake": "Ordering by habit.", "source": "Course text 3.2",
        "visualElements": {"type": "chart"},
    }
    return {
        "card_id": cid, "card_type": "quiz", "title": "Reorder point", "content": "Order when stock hits the line.",
        "title_ar": "نقطة إعادة الطلب", "content_ar": "اطلب عندما يصل المخزون إلى الخط.",
        "details": details, "details_ar": dict(details),
    }


def thin_card(cid):
    return {"card_id": cid, "card_type": "knowledge", "title": "Done", "content": "You finished.",
            "title_ar": "تم", "content_ar": "انتهيت."}


BRIEFING = {"en": {"title": "Shop", "objectives": ["a", "b"]}, "ar": {"title": "متجر", "objectives": ["أ", "ب"]}}


class ContentChecksTests(SimpleTestCase):
    def test_grounded_brief_passes(self):
        with mock.patch(BAR, return_value=bar("pass")):
            out = cc.check_scenario_content(object(), BRIEFING, [rich_card("b1")], [rich_card("d1")])
        self.assertTrue(out["ok"], out["findings"])
        self.assertEqual(out["findings"], [])

    def test_ungrounded_brief_fails(self):
        with mock.patch(BAR, return_value=bar("fail", "no knowledge card has a citation")):
            out = cc.check_scenario_content(object(), BRIEFING, [rich_card("b1")], [rich_card("d1")])
        self.assertFalse(out["ok"])
        self.assertEqual(out["checks"][0]["status"], cc.FAIL)
        self.assertIn("no knowledge card has a citation", out["findings"][0])

    def test_thin_debrief_fails_richness(self):
        res = cc.check_richness("debrief", [thin_card("d1")])
        self.assertEqual(res["status"], cc.FAIL)
        self.assertTrue(res["findings"])
        self.assertEqual(cc.check_richness("debrief", [rich_card("d1")])["status"], cc.PASS)

    def test_english_only_content_fails_parity(self):
        en_only = {"en": BRIEFING["en"], "ar": {}}
        self.assertEqual(cc.check_briefing_parity(en_only)["status"], cc.FAIL)
        card = thin_card("d1")
        card.update(title_ar="", content_ar="")
        self.assertEqual(cc.check_card_parity("debrief", [card])["status"], cc.FAIL)
        self.assertEqual(cc.check_briefing_parity(BRIEFING)["status"], cc.PASS)

    def test_unrun_checks_are_not_ok(self):
        with mock.patch(BAR, return_value=bar("not_run", "no active knowledge cards")):
            out = cc.check_scenario_content(object(), {}, [], [])
        self.assertFalse(out["ok"])
