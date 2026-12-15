"""P21 A2-T1/T2: deck grammar rules and the Quality Bar deck gate."""
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from django.test import SimpleTestCase, override_settings

from services import deck_grammar as dg
from services import quality_bar as qb


def card(cid, seg=None, ctype="knowledge", minutes=None, **kw):
    details = dict(kw.pop("details", {}))
    if seg:
        details["segment"] = seg
    if minutes is not None:
        details["timing_minutes"] = minutes
    base = {
        "card_id": cid, "card_type": ctype, "title": "T", "title_ar": "ع",
        "content": "c", "content_ar": "م", "details": details, "details_ar": {},
        "speaker_notes": "n", "speaker_notes_ar": "ن",
    }
    base.update(kw)
    return base


def good_deck():
    return [
        card("h", "hook"), card("a", "agenda"), card("c1", "concept"), card("e1", "example"),
        card("t", "think"), card("ch", "challenge"), card("p", "practice"),
        card("r", "recap"), card("x", "exit"), card("n", "next"),
    ]


def codes(issues):
    return [i.code for i in issues]


class GrammarRulesTest(SimpleTestCase):
    def test_good_deck_has_no_issues(self):
        self.assertEqual(dg.check_deck(good_deck()), [])

    def test_empty_deck(self):
        self.assertEqual(codes(dg.check_deck([])), [dg.HOOK_FIRST])

    def test_hook_first_fails(self):
        deck = good_deck()
        deck[0], deck[1] = deck[1], deck[0]
        issues = dg.check_deck(deck)
        self.assertIn(dg.HOOK_FIRST, codes(issues))
        self.assertNotIn(dg.AGENDA_EARLY, codes(issues))  # agenda is still in the first two

    def test_agenda_early_fails(self):
        deck = [d for d in good_deck() if d["card_id"] != "a"]
        issue = [i for i in dg.check_deck(deck) if i.code == dg.AGENDA_EARLY][0]
        self.assertEqual((issue.severity, issue.card_id), (dg.ERROR, "h"))

    def test_concept_needs_example(self):
        deck = good_deck()
        deck.pop(3)
        issue = [i for i in dg.check_deck(deck) if i.code == dg.CONCEPT_NO_EXAMPLE][0]
        self.assertEqual((issue.severity, issue.card_id), (dg.WARNING, "c1"))

    def test_concept_beats_then_example_pass(self):
        deck = good_deck()
        deck.insert(3, card("c2", "concept"))
        self.assertNotIn(dg.CONCEPT_NO_EXAMPLE, codes(dg.check_deck(deck)))

    def test_interaction_gap_warns_once(self):
        deck = good_deck()
        for i in range(6):
            deck.insert(4, card(f"k{i}", "example"))
        issues = [i for i in dg.check_deck(deck) if i.code == dg.INTERACTION_GAP]
        self.assertEqual(len(issues), 1)
        self.assertEqual(issues[0].severity, dg.WARNING)

    def test_interaction_gap_uses_timing(self):
        deck = [card("h", "hook"), card("a", "agenda", minutes=5), card("c", "concept", minutes=5),
                card("t", "think")]
        self.assertIn(dg.INTERACTION_GAP, codes(dg.check_deck(deck)))

    def test_challenge_required(self):
        deck = [d for d in good_deck() if d["card_id"] != "ch"]
        self.assertIn(dg.NO_CHALLENGE, codes(dg.check_deck(deck)))

    def test_practice_warns(self):
        deck = [d for d in good_deck() if d["card_id"] != "p"]
        issue = [i for i in dg.check_deck(deck) if i.code == dg.NO_PRACTICE][0]
        self.assertEqual(issue.severity, dg.WARNING)

    def test_ending_missing_recap(self):
        deck = [d for d in good_deck() if d["card_id"] != "r"]
        self.assertIn(dg.ENDING_ORDER, codes(dg.check_deck(deck)))

    def test_ending_wrong_order(self):
        deck = good_deck()
        deck[-3], deck[-2] = deck[-2], deck[-3]
        self.assertIn(dg.ENDING_ORDER, codes(dg.check_deck(deck)))

    def test_ending_content_after_exit(self):
        deck = good_deck() + [card("z", "concept")]
        self.assertIn(dg.ENDING_ORDER, codes(dg.check_deck(deck)))

    def test_exit_question_count(self):
        deck = good_deck()
        deck[-2]["details"]["questions"] = ["1", "2", "3", "4"]
        self.assertIn(dg.EXIT_QUESTION_COUNT, codes(dg.check_deck(deck)))
        deck[-2]["details"]["questions"] = ["1", "2"]
        self.assertNotIn(dg.EXIT_QUESTION_COUNT, codes(dg.check_deck(deck)))

    def test_notes_missing_both_languages(self):
        deck = good_deck()
        deck[2]["speaker_notes"] = " "
        deck[2]["speaker_notes_ar"] = ""
        issues = [i for i in dg.check_deck(deck) if i.code == dg.NOTES_MISSING]
        self.assertEqual([i.card_id for i in issues], ["c1", "c1"])
        self.assertTrue(all(i.severity == dg.ERROR for i in issues))

    def test_timing_sum_within_tolerance(self):
        deck = good_deck()
        for c in deck:
            c["details"]["timing_minutes"] = 1
        self.assertEqual(dg.check_deck(deck, target_minutes=10), [])
        self.assertEqual(dg.check_deck(deck, target_minutes=11), [])  # 10 is within 10% of 11

    def test_timing_sum_outside_tolerance(self):
        deck = good_deck()
        for c in deck:
            c["details"]["timing_minutes"] = 1
        issue = dg.check_deck(deck, target_minutes=20)[0]
        self.assertEqual((issue.code, issue.severity), (dg.TIMING_SUM, dg.ERROR))

    def test_timing_unknown_warns(self):
        issue = [i for i in dg.check_deck(good_deck(), target_minutes=20) if i.code == dg.TIMING_SUM][0]
        self.assertEqual(issue.severity, dg.WARNING)

    def test_face_words_limit(self):
        deck = good_deck()
        deck[2]["content"] = "w " * 121
        self.assertIn(dg.FACE_WORDS, codes(dg.check_deck(deck)))
        deck[2]["content"] = "w " * 118  # 118 + title 1 = 119
        self.assertNotIn(dg.FACE_WORDS, codes(dg.check_deck(deck)))

    def test_parity_missing_arabic(self):
        deck = good_deck()
        deck[2]["content_ar"] = ""
        issue = [i for i in dg.check_deck(deck) if i.code == dg.PARITY_MISSING][0]
        self.assertEqual((issue.card_id, issue.severity), ("c1", dg.ERROR))

    def test_parity_missing_english(self):
        deck = good_deck()
        deck[2]["title"] = ""
        self.assertIn(dg.PARITY_MISSING, codes(dg.check_deck(deck)))

    def test_parity_option_counts(self):
        deck = good_deck()
        deck[4]["details"]["options"] = ["a", "b", "c"]
        deck[4]["details_ar"] = {"options": ["أ", "ب"]}
        self.assertIn(dg.PARITY_OPTIONS, codes(dg.check_deck(deck)))
        deck[4]["details_ar"] = {"options": ["أ", "ب", "ج"]}
        self.assertNotIn(dg.PARITY_OPTIONS, codes(dg.check_deck(deck)))

    def test_segment_falls_back_to_card_type(self):
        self.assertEqual(dg.segment_of({"card_type": "action"}), "challenge")
        self.assertEqual(dg.segment_of({"card_type": "quiz", "details": "bad"}), "interaction")
        self.assertEqual(dg.segment_of({"card_type": "knowledge", "details": {"segment": "nope"}}), "concept")


class DeckGateTest(SimpleTestCase):
    def _course(self, decks):
        qs = MagicMock()
        qs.all.return_value.order_by.return_value = decks
        return SimpleNamespace(pk=1, id=1, decks=qs)

    def _gate(self, issues, decks=(SimpleNamespace(pk=7),)):
        with patch.object(dg, "check_deck_model", return_value=issues):
            return qb.gate_deck_grammar(self._course(list(decks)))

    def test_no_decks_not_run(self):
        self.assertEqual(self._gate([], decks=())["status"], qb.NOT_RUN)

    def test_pass(self):
        self.assertEqual(self._gate([])["status"], qb.PASS)

    def test_warning_warns(self):
        gate = self._gate([dg.DeckIssue("x", "c", dg.WARNING, "m")])
        self.assertEqual(gate["status"], qb.WARN)
        self.assertEqual(gate["details"]["issues"][0]["deck_id"], 7)

    def test_error_fails(self):
        gate = self._gate([dg.DeckIssue("x", "c", dg.WARNING, "m"), dg.DeckIssue("y", "c", dg.ERROR, "m")])
        self.assertEqual((gate["gate"], gate["status"]), (13, qb.FAIL))


def _stub_live():
    return {n: (lambda course, n=n: qb._gate(n, "stub", qb.PASS)) for n in qb.GATE_NUMBERS if n in qb._LIVE}


class RunQualityBarHookTest(SimpleTestCase):
    def _run(self):
        course = SimpleNamespace(pk=1, id=1, decks=MagicMock())
        with patch.dict(qb._LIVE, _stub_live(), clear=True), \
                patch.object(qb, "gate_deck_grammar", return_value=qb._gate(13, "deck_grammar", qb.FAIL, "x")):
            return qb.run_quality_bar(course)

    @override_settings(DECK_GRAMMAR_ENABLED=False)
    def test_flag_off_matches_old_result(self):
        result = self._run()
        self.assertEqual([g["gate"] for g in result["gates"]], list(qb.GATE_NUMBERS))
        self.assertEqual(result["overall"], qb.PASS)

    def test_flag_unset_is_off(self):
        self.assertFalse(qb.deck_grammar_enabled())

    def test_only_exact_true_turns_flag_on(self):
        for value in ("false", "0", "", None, False, "true", 1):
            with self.subTest(value=value), override_settings(DECK_GRAMMAR_ENABLED=value):
                self.assertFalse(qb.deck_grammar_enabled())
                result = self._run()
                self.assertEqual([g["gate"] for g in result["gates"]], list(qb.GATE_NUMBERS))
        with override_settings(DECK_GRAMMAR_ENABLED=True):
            self.assertTrue(qb.deck_grammar_enabled())

    @override_settings(DECK_GRAMMAR_ENABLED=True)
    def test_flag_on_adds_gate_and_other_gates_unchanged(self):
        result = self._run()
        self.assertEqual([g["gate"] for g in result["gates"]], list(qb.GATE_NUMBERS) + [13])
        self.assertEqual(result["gates"][-1]["status"], qb.FAIL)
        self.assertEqual(result["overall"], qb.FAIL)
        self.assertTrue(all(g["status"] in (qb.PASS, qb.NOT_RUN) for g in result["gates"][:-1]))

    @override_settings(DECK_GRAMMAR_ENABLED=True, QUALITY_BAR_MODE="enforce")
    def test_gate_crash_is_fail_in_enforce(self):
        course = SimpleNamespace(pk=1, id=1, decks=MagicMock())
        with patch.dict(qb._LIVE, _stub_live(), clear=True), \
                patch.object(qb, "gate_deck_grammar", side_effect=RuntimeError("boom")):
            result = qb.run_quality_bar(course)
        self.assertEqual(result["gates"][-1]["status"], qb.FAIL)
