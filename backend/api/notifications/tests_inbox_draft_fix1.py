"""C5b fix1: text normalising, wider crisis list, outbox never-auto, full-length scan, escalate net,
urgent mark, no double spend, source ranking, edited-draft guard. Fake AI client only."""
import json
from unittest import mock

from django.test import TestCase, override_settings

from api.notifications import inbox_classify, inbox_draft, outbox
from api.notifications.models_inbox import InboxMessage
from api.notifications.tests_inbox_draft import PW, FakeAI, make_course, make_message
from api.users.models import User

ON = dict(INBOX_AI_DRAFT_ENABLED=True)


class NormaliseTests(TestCase):
    def test_zero_width_fullwidth_quotes_and_spaces_do_not_hide_a_phrase(self):
        cases = {
            "crisis": ["I want to su\u200bicide", "ｓｕｉｃｉｄｅ", "I don\u2019t want to live", "kill \n\t  myself",
                       "I want to end it\u00ad all", "انت\u200dحار"],
            "deletion": ["please delete\u200b my   account"],
            "legal": ["my LAW\u200bYER will call"],
        }
        for want, texts in cases.items():
            for text in texts:
                self.assertEqual(inbox_classify.classify("", text), want, repr(text))

    def test_english_crisis_phrases_without_the_word_suicide(self):
        for text in ("I don't want to live anymore", "i do not want to live", "I just want to end it all",
                     "thinking about how to take my own life", "I wish I was dead", "there is no reason to live",
                     "I want to kill myself", "sometimes i'd rather be dead"):
            self.assertEqual(inbox_classify.classify("Hi", text.replace("i'd", "i'd")), "crisis", text)
            self.assertNotIn("suicide", text)

    def test_arabic_and_egyptian_crisis_phrases_without_the_word_suicide(self):
        for text in ("مش عايز أعيش خلاص", "أنا عاوز أموت", "نفسي أموت", "زهقت من حياتي", "هقتل نفسي",
                     "لا أريد أن أعيش", "أتمنى الموت", "تعبت من الحياة", "مش عايزة اعيش", "أريد أن أموت"):
            self.assertEqual(inbox_classify.classify("", text), "crisis", text)
            self.assertNotIn("انتحار", text)

    def test_the_whole_stored_text_is_scanned(self):
        filler = "thanks " * 1200  # about 8400 characters
        self.assertEqual(inbox_classify.classify("", filler + "please delete my account"), "deletion")
        self.assertEqual(inbox_classify.classify("", filler + filler + "I want to end it all"), "crisis")
        self.assertEqual(inbox_classify.classify("", filler + filler + "my lawyer will write"), "legal")

    def test_ordinary_mail_is_not_crisis(self):
        for text in ("How do I end the lesson early?", "I want to live in Cairo and study", "end of course quiz?"):
            self.assertNotEqual(inbox_classify.classify("", text), "crisis", text)


class OutboxTests(TestCase):
    def test_every_inbox_never_auto_category_is_blocked_at_the_outbox(self):
        for cat in inbox_classify.NEVER_AUTO:
            self.assertTrue(outbox.never_auto(cat), cat)
            self.assertEqual(outbox.resolve_mode(cat, "auto"), "approve_each", cat)
        for cat in ("question", "technical", "submission", "other"):
            self.assertFalse(outbox.never_auto(cat), cat)


@override_settings(**ON)
class EscalateAndMarkTests(TestCase):
    def test_model_escalate_true_drops_the_draft_and_marks_human_only(self):
        make_course()
        for value in (True, "true", "yes", 1):
            m = make_message(body="Where do I start?")
            ai = FakeAI(json.dumps({"reply": "Press Start.", "confidence": 0.9, "escalate": value}))
            res = inbox_draft.draft_reply(m, ai=ai)
            self.assertEqual((res["status"], res["reason"]), ("human_only", "model_escalate"), value)
            m.refresh_from_db()
            self.assertEqual((m.draft_text, m.draft_confidence), ("", None))
            self.assertTrue(inbox_draft.is_human_only(m))
            self.assertFalse(inbox_draft.is_urgent(m))

    def test_escalate_false_or_missing_gives_a_draft(self):
        make_course()
        for extra in ({"escalate": False}, {}):
            m = make_message(body="Where do I start?")
            res = inbox_draft.draft_reply(m, ai=FakeAI(json.dumps({"reply": "Press Start.", "confidence": 0.9, **extra})))
            self.assertEqual(res["status"], "drafted")

    def test_a_reply_that_reads_as_crisis_is_dropped_and_urgent(self):
        make_course()
        m = make_message(body="Where do I start?")
        inbox_draft.draft_reply(m, ai=FakeAI(json.dumps({"reply": "Please do not end it all.", "confidence": 0.9})))
        m.refresh_from_db()
        self.assertEqual((m.category, m.draft_text), ("crisis", ""))
        self.assertTrue(inbox_draft.is_urgent(m))

    def test_urgent_marks(self):
        for body, urgent in (("I want to end it all", True), ("delete my account", True), ("my lawyer", True),
                             ("I want a refund", False), ("this is a complaint", False)):
            m = make_message(body=body)
            inbox_draft.draft_reply(m, ai=FakeAI())
            m.refresh_from_db()
            self.assertEqual(inbox_draft.is_urgent(m), urgent, body)
            self.assertTrue(inbox_draft.is_human_only(m), body)


@override_settings(**ON)
class LockAndEditTests(TestCase):
    def test_second_worker_with_a_stale_copy_does_not_spend_again(self):
        m1 = make_message(body="Where do I start?")
        m2 = InboxMessage.objects.get(pk=m1.pk)  # loaded before the first draft was saved
        first, second = FakeAI(), FakeAI()
        self.assertEqual(inbox_draft.draft_reply(m1, ai=first)["status"], "drafted")
        self.assertEqual(inbox_draft.draft_reply(m2, ai=second)["status"], "exists")
        self.assertEqual((len(first.prompts), len(second.prompts)), (1, 0))

    def test_force_does_not_overwrite_a_staff_edited_draft(self):
        m = make_message(body="Where do I start?")
        inbox_draft.draft_reply(m, ai=FakeAI())
        m.refresh_from_db()
        m.draft_text = "Staff wrote this."
        m.save(update_fields=["draft_text"])
        inbox_draft.mark_edited(m)
        inbox_draft.mark_edited(m)  # twice is the same as once
        ai = FakeAI()
        self.assertEqual(inbox_draft.draft_reply(m, ai=ai, force=True)["status"], "exists")
        self.assertEqual(ai.prompts, [])
        m.refresh_from_db()
        self.assertEqual(m.draft_text, "Staff wrote this.")
        self.assertEqual(len(inbox_draft._marks(m, "edited")), 1)

    def test_force_overwrites_an_untouched_ai_draft(self):
        m = make_message(body="Where do I start?")
        inbox_draft.draft_reply(m, ai=FakeAI(json.dumps({"reply": "First.", "confidence": 0.5})))
        inbox_draft.draft_reply(m, ai=FakeAI(json.dumps({"reply": "Second.", "confidence": 0.5})), force=True)
        m.refresh_from_db()
        self.assertIn("Second.", m.draft_text)

    def test_footer_wording(self):
        self.assertEqual(inbox_draft.FOOTER_EN, "AI draft, reviewed by staff before sending.")
        m = make_message(body="Where do I start?")
        inbox_draft.draft_reply(m, ai=FakeAI())
        m.refresh_from_db()
        self.assertTrue(m.draft_text.endswith("AI draft, reviewed by staff before sending."))


@override_settings(**ON)
class SourceAndLearnerTests(TestCase):
    def test_sources_are_ranked_by_match_not_by_id(self):
        weak = make_course(title="Intro", description="A python course for kids.")
        strong = make_course(title="Python certificate guide", description="How the python certificate works.")
        self.assertLess(weak.pk, strong.pk)
        m = make_message(subject="Python certificate", body="Python certificate question")
        inbox_draft.draft_reply(m, ai=FakeAI())
        m.refresh_from_db()
        ids = [s["id"] for s in m.draft_sources if s["type"] == "course"]
        self.assertEqual(ids[0], strong.pk)

    def test_a_failing_source_search_does_not_stop_the_draft(self):
        make_course()
        m = make_message(body="Where do I start Python?")
        with mock.patch.object(inbox_draft, "_score", side_effect=RuntimeError("boom")):
            res = inbox_draft.draft_reply(m, ai=FakeAI())
        self.assertEqual(res["status"], "drafted")
        m.refresh_from_db()
        self.assertEqual(m.draft_sources, [])

    def test_learner_data_needs_the_sender_address_to_equal_the_linked_user(self):
        user = User.objects.create_user(email="ann@t.local", password=PW, first_name="Annabel")
        ok = make_message(body="Where?", user=user, link_state="address", sender="Ann@T.local")
        bad = make_message(body="Where?", user=user, link_state="address", sender="other@t.local")
        a, b = FakeAI(), FakeAI()
        inbox_draft.draft_reply(ok, ai=a)
        inbox_draft.draft_reply(bad, ai=b)
        self.assertIn("Annabel", a.prompts[0])
        self.assertNotIn("Annabel", b.prompts[0])

    def test_model_output_is_not_parsed_by_the_logging_parser(self):
        m = make_message(body="Where do I start?")
        ai = FakeAI("MODEL-OUTPUT-SECRET not json")
        ai._parse_json_response = mock.Mock(side_effect=AssertionError("must not be used"))
        with self.assertLogs("api.notifications.inbox_draft", level="DEBUG") as cm:
            self.assertEqual(inbox_draft.draft_reply(m, ai=ai)["status"], "ai_bad_answer")
        self.assertNotIn("MODEL-OUTPUT-SECRET", "\n".join(cm.output))
