"""RQ-065 (P21-A5-T3/T4/T5, P21-A4-T3): live sessions, resync, moderation, 2 s poll fallback.

None of these tests needs the `channels` package: the poll path is the product when sockets are off.
Only LiveSessionConsumerTests needs channels and skips cleanly without it.
"""
import json
import unittest
from unittest import mock

from django.core.cache import cache
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from django.db import IntegrityError

from api.courses.models import Card, Course, CourseCategory, CourseEnrollment, Domain
from api.decks import live
from api.decks.models import Deck, DeckCard, LiveParticipant, LiveResponse, LiveSession
from api.users.models import User

try:
    import channels  # noqa: F401

    HAS_CHANNELS = True
except ImportError:
    HAS_CHANNELS = False

PW = "Str0ng-Test-Pass!42"
ON = dict(DECKS_ENABLED=True, LIVE_REALTIME_ENABLED=True)
SECRET_KEY_TEXT = "SECRET-ANSWER-KEY"


def client(user=None):
    c = APIClient()
    if user is not None:
        c.force_authenticate(user)
    return c


@override_settings(**ON)
class LiveBase(TestCase):
    def setUp(self):
        cache.clear()
        domain = Domain.objects.create(name="Tech", slug="tech", icon="x")
        cat = CourseCategory.objects.create(name="Prog", slug="prog", domain=domain)
        self.staff = User.objects.create_user(email="s@t.com", password=PW, is_staff=True)
        self.owner = User.objects.create_user(email="owner@t.com", password=PW)
        self.other_owner = User.objects.create_user(email="o2@t.com", password=PW)
        self.alice = User.objects.create_user(email="alice@t.com", password=PW, first_name="Alice")
        self.bob = User.objects.create_user(email="bob@t.com", password=PW, first_name="Bob")
        course = Course.objects.create(
            title="c", slug="c", description="d", category=cat, difficulty="beginner",
            duration_hours=1, instructor=self.staff, status="published",
        )
        self.c1 = Card.objects.create(course=course, card_id="a1", order=1, title="Q", content="x", card_type="quiz",
                                      details={"correctAnswer": 1, "options": ["a", "b"], "explanation": SECRET_KEY_TEXT})
        self.c2 = Card.objects.create(course=course, card_id="a2", order=2, title="B", content="y", card_type="knowledge")
        self.c3 = Card.objects.create(course=course, card_id="a3", order=3, title="C", content="z", card_type="knowledge")
        self.course = course
        for u in (self.alice, self.bob):
            CourseEnrollment.objects.create(user=u, course=course)
        self.deck = Deck.objects.create(title="L1", course=course, owner=self.owner, status=Deck.STATUS_PUBLISHED)
        for n, c in enumerate((self.c1, self.c2, self.c3)):
            DeckCard.objects.create(deck=self.deck, card=c, order=n, speaker_notes="PRIVATE NOTE")
        self.empty = Deck.objects.create(title="E", owner=self.owner, status=Deck.STATUS_PUBLISHED)

    def start(self, user=None):
        r = client(user or self.owner).post(f"/api/v1/decks/{self.deck.pk}/live/")
        self.assertEqual(r.status_code, 201, r.content)
        return r.json()

    def join(self, user, code):
        r = client(user).post("/api/v1/decks/live/join/", {"code": code}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        return r.json()

    def go(self, sid, action, user=None, **extra):
        return client(user or self.owner).post(f"/api/v1/decks/live/{sid}/control/", {"action": action, **extra}, format="json")

    def poll(self, user, sid, since=None):
        q = f"?since={since}" if since is not None else ""
        return client(user).get(f"/api/v1/decks/live/{sid}/poll/{q}")


class FlagTests(TestCase):
    def test_everything_is_404_when_either_flag_is_off(self):
        user = User.objects.create_user(email="u@t.com", password=PW, is_staff=True)
        for settings_ in (dict(DECKS_ENABLED=True, LIVE_REALTIME_ENABLED=False), dict(DECKS_ENABLED=False, LIVE_REALTIME_ENABLED=True), {}):
            with override_settings(**settings_):
                c = client(user)
                self.assertEqual(c.post("/api/v1/decks/1/live/").status_code, 404)
                self.assertEqual(c.post("/api/v1/decks/live/join/", {"code": "ABCDEFGH"}, format="json").status_code, 404)
                self.assertEqual(c.get("/api/v1/decks/live/1/poll/").status_code, 404)
                self.assertEqual(c.get("/api/v1/decks/live/1/presenter/").status_code, 404)


class StartAndJoinTests(LiveBase):
    def test_owner_and_staff_can_start_others_cannot(self):
        self.start(self.owner)
        self.start(self.staff)
        self.assertEqual(client(self.alice).post(f"/api/v1/decks/{self.deck.pk}/live/").status_code, 403)
        self.assertEqual(client(self.other_owner).post(f"/api/v1/decks/{self.deck.pk}/live/").status_code, 403)
        self.assertEqual(client().post(f"/api/v1/decks/{self.deck.pk}/live/").status_code, 401)

    def test_empty_deck_cannot_go_live(self):
        r = client(self.owner).post(f"/api/v1/decks/{self.empty.pk}/live/")
        self.assertEqual((r.status_code, r.json()["code"]), (400, "empty_deck"))

    def test_code_is_random_and_not_an_id(self):
        a, b = self.start(), self.start()
        for s in (a, b):
            self.assertEqual(len(s["code"]), live.CODE_LENGTH)
            self.assertTrue(set(s["code"]) <= set(live.CODE_ALPHABET))
            self.assertNotEqual(s["code"], str(s["id"]))
        self.assertNotEqual(a["code"], b["code"])

    def test_join_with_code_gives_a_number_not_a_name(self):
        s = self.start()
        j = self.join(self.alice, s["code"].lower())  # case and spacing do not matter
        self.assertEqual((j["session"], j["number"]), (s["id"], 1))
        self.assertEqual(self.join(self.alice, s["code"])["number"], 1)  # joining twice keeps the seat
        self.assertEqual(self.join(self.bob, f" {s['code']} ")["number"], 2)
        self.assertEqual(LiveParticipant.objects.filter(session_id=s["id"]).count(), 2)

    def test_join_needs_sign_in_and_a_real_code(self):
        s = self.start()
        self.assertEqual(client().post("/api/v1/decks/live/join/", {"code": s["code"]}, format="json").status_code, 401)
        for bad in ("", "x", "ZZZZZZZZ", None, 12345678, str(s["id"]), "A" * 200):
            r = client(self.alice).post("/api/v1/decks/live/join/", {"code": bad}, format="json")
            self.assertEqual(r.status_code, 404, bad)

    def test_join_is_rate_limited_per_user(self):
        from api.decks.throttles import LiveJoinThrottle

        rates = {**LiveJoinThrottle.THROTTLE_RATES, "live_join": "3/min"}
        with mock.patch.object(LiveJoinThrottle, "THROTTLE_RATES", rates):
            codes = [client(self.alice).post("/api/v1/decks/live/join/", {"code": "ZZZZZZZZ"}, format="json").status_code for _ in range(4)]
        self.assertEqual(codes, [404, 404, 404, 429])

    def test_full_session_refuses_new_people_not_returning_ones(self):
        s = self.start()
        self.join(self.alice, s["code"])
        with mock.patch.object(live, "MAX_PARTICIPANTS", 1):
            r = client(self.bob).post("/api/v1/decks/live/join/", {"code": s["code"]}, format="json")
            self.assertEqual((r.status_code, r.json()["code"]), (409, "full"))
            self.assertEqual(client(self.alice).post("/api/v1/decks/live/join/", {"code": s["code"]}, format="json").status_code, 200)

    def test_rotating_the_code_kills_the_old_one_and_keeps_seats(self):
        s = self.start()
        self.join(self.alice, s["code"])
        new = self.go(s["id"], "rotate_code").json()["code"]
        self.assertNotEqual(new, s["code"])
        r = client(self.bob).post("/api/v1/decks/live/join/", {"code": s["code"]}, format="json")
        self.assertEqual(r.status_code, 404)
        self.join(self.bob, new)
        self.assertEqual(self.poll(self.alice, s["id"]).status_code, 200)

    def test_ended_session_cannot_be_joined(self):
        s = self.start()
        self.go(s["id"], "end")
        self.assertEqual(client(self.alice).post("/api/v1/decks/live/join/", {"code": s["code"]}, format="json").status_code, 404)


class ControlTests(LiveBase):
    def test_advance_back_goto_are_clamped_and_bump_version(self):
        s = self.start()
        sid, v = s["id"], s["version"]
        for action, idx in (("advance", 1), ("advance", 2), ("advance", 2), ("back", 1)):
            r = self.go(sid, action).json()
            self.assertEqual(r["index"], idx)
        self.assertGreater(r["version"], v)
        self.assertEqual(self.go(sid, "goto", index=0).json()["index"], 0)
        for bad in (3, -1, "1", None, True):
            self.assertEqual(self.go(sid, "goto", index=bad).status_code, 400, bad)
        self.assertEqual(self.go(sid, "explode").status_code, 400)

    def test_only_the_presenter_or_staff_can_control(self):
        s = self.start()
        sid = s["id"]
        self.assertEqual(self.go(sid, "advance", user=self.other_owner).status_code, 403)
        self.assertEqual(self.go(sid, "advance", user=self.alice).status_code, 403)
        self.assertEqual(client().post(f"/api/v1/decks/live/{sid}/control/", {"action": "advance"}, format="json").status_code, 401)
        self.assertEqual(self.go(sid, "advance", user=self.staff).status_code, 200)
        self.assertEqual(client(self.alice).get(f"/api/v1/decks/live/{sid}/presenter/").status_code, 403)

    def test_ended_session_refuses_control(self):
        s = self.start()
        self.assertEqual(self.go(s["id"], "end").json()["status"], "ended")
        r = self.go(s["id"], "advance")
        self.assertEqual((r.status_code, r.json()["code"]), (409, "ended"))

    def test_control_works_with_no_channel_layer(self):
        s = self.start()
        with mock.patch("api.decks.live.logger"):
            self.assertEqual(self.go(s["id"], "advance").status_code, 200)

    def test_push_payload_has_no_personal_data_or_content(self):
        s = LiveSession.objects.create(deck=self.deck, presenter=self.owner, code="ABCDEFGH")
        self.assertEqual(set(live.push_payload(s)), {"type", "version", "index", "status"})


class PollTests(LiveBase):
    def setUp(self):
        super().setUp()
        self.s = self.start()
        self.join(self.alice, self.s["code"])

    def test_poll_returns_the_card_on_screen_without_notes_or_answer_key(self):
        r = self.poll(self.alice, self.s["id"])
        self.assertEqual(r.status_code, 200)
        body = r.json()
        self.assertEqual((body["index"], body["total"], body["status"], body["poll_ms"]), (0, 3, "open", 2000))
        self.assertEqual(body["card"]["id"], self.c1.pk)
        raw = json.dumps(body)
        for leaked in ("PRIVATE NOTE", "speaker_notes", "correctAnswer", SECRET_KEY_TEXT, "alice", "Alice", "@t.com", self.s["code"]):
            self.assertNotIn(leaked, raw)
        self.assertEqual(r["Cache-Control"], "no-store")

    def test_poll_follows_the_presenter_and_resyncs_from_any_version(self):
        sid = self.s["id"]
        v1 = self.poll(self.alice, sid).json()["version"]
        same = self.poll(self.alice, sid, since=v1).json()
        self.assertEqual((same["changed"], same["version"]), (False, v1))
        self.assertNotIn("card", same)
        self.go(sid, "advance")
        moved = self.poll(self.alice, sid, since=v1).json()
        self.assertTrue(moved["changed"])
        self.assertEqual(moved["card"]["id"], self.c2.pk)
        self.assertNotIn("card", self.poll(self.alice, sid, since=moved["version"]).json())
        # A phone that missed many changes, or sends junk, still gets the full state.
        self.go(sid, "goto", index=2)
        for since in (0, 999, "abc"):
            q = self.poll(self.alice, sid, since=since).json()
            self.assertTrue(q["changed"])
            self.assertEqual(q["card"]["id"], self.c3.pk)

    def test_poll_needs_a_joined_seat(self):
        sid = self.s["id"]
        self.assertEqual(self.poll(self.bob, sid).status_code, 404)
        self.assertEqual(self.poll(self.owner, sid).status_code, 404)  # even the presenter uses the presenter route
        self.assertEqual(client().get(f"/api/v1/decks/live/{sid}/poll/").status_code, 401)

    def test_ended_session_hides_the_card(self):
        self.go(self.s["id"], "end")
        body = self.poll(self.alice, self.s["id"]).json()
        self.assertEqual((body["status"], body["card"]), ("ended", None))

    def test_poll_is_rate_limited(self):
        from api.decks.throttles import LivePollThrottle

        rates = {**LivePollThrottle.THROTTLE_RATES, "live_poll": "2/min"}
        with mock.patch.object(LivePollThrottle, "THROTTLE_RATES", rates):
            codes = [self.poll(self.alice, self.s["id"]).status_code for _ in range(3)]
        self.assertEqual(codes, [200, 200, 429])

    def test_poll_does_not_grow_queries_with_responses(self):
        for i in range(5):
            u = User.objects.create_user(email=f"u{i}@t.com", password=PW)
            CourseEnrollment.objects.create(user=u, course=self.course)
            self.join(u, self.s["code"])
        cache.clear()
        with self.assertNumQueries(7):  # first phone: seat, deck, enrolment, count, card, texts, own choice
            self.poll(self.alice, self.s["id"])
        other = User.objects.get(email="u0@t.com")
        with self.assertNumQueries(4):  # next phone, same version: seat, deck, enrolment, own choice (rest cached)
            r = self.poll(other, self.s["id"])
        self.assertEqual(r.status_code, 200)
        v = r.json()["version"]
        with self.assertNumQueries(1):  # nothing changed and entitlement cached 10 s: the seat only
            self.poll(other, self.s["id"], since=v)

    def test_bad_since_never_gives_a_500(self):
        for since in ("9" * 5000, "١٢٣", "-1", "1.5", " 1", "1e3", "٣" * 10):
            r = client(self.alice).get(f"/api/v1/decks/live/{self.s['id']}/poll/", {"since": since})
            self.assertEqual(r.status_code, 200, since)
            self.assertTrue(r.json()["changed"], since)

    def test_cached_state_is_replaced_when_the_version_changes(self):
        sid = self.s["id"]
        self.assertEqual(self.poll(self.alice, sid).json()["card"]["id"], self.c1.pk)
        self.go(sid, "advance")
        self.assertEqual(self.poll(self.alice, sid).json()["card"]["id"], self.c2.pk)


class RespondTests(LiveBase):
    def setUp(self):
        super().setUp()
        self.s = self.start()
        self.sid = self.s["id"]
        self.join(self.alice, self.s["code"])
        self.join(self.bob, self.s["code"])

    def answer(self, user, **body):
        body.setdefault("card", self.c1.pk)
        return client(user).post(f"/api/v1/decks/live/{self.sid}/respond/", body, format="json")

    def test_choice_is_stored_once_per_person_and_can_change(self):
        self.assertEqual(self.answer(self.alice, kind="choice", choice=1).status_code, 201)
        self.assertEqual(self.answer(self.alice, kind="choice", choice=0).status_code, 201)
        self.answer(self.bob, kind="choice", choice=1)
        self.assertEqual(LiveResponse.objects.filter(kind="choice").count(), 2)
        self.assertEqual(self.poll(self.alice, self.sid).json()["my_choice"], 0)
        tally = client(self.owner).get(f"/api/v1/decks/live/{self.sid}/presenter/").json()["tally"]
        self.assertEqual(tally, {"0": 1, "1": 1})

    def test_bad_input_and_wrong_card_are_refused(self):
        for body in (dict(kind="choice", choice=-1), dict(kind="choice", choice=99), dict(kind="choice", choice="1"),
                     dict(kind="choice", choice=True), dict(kind="text", text=""), dict(kind="text", text="x" * 281),
                     dict(kind="text", text=12), dict(kind="video")):
            self.assertEqual(self.answer(self.alice, **body).status_code, 400, body)
        self.assertEqual(self.answer(self.alice, kind="choice", choice=1, card="1").status_code, 400)
        r = self.answer(self.alice, kind="choice", choice=1, card=self.c2.pk)
        self.assertEqual((r.status_code, r.json()["code"]), (409, "stale_card"))
        self.go(self.sid, "advance")
        self.assertEqual(self.answer(self.alice, kind="choice", choice=1).status_code, 409)  # old card

    def test_paused_and_ended_sessions_take_no_answers(self):
        self.go(self.sid, "pause")
        self.assertEqual(self.answer(self.alice, kind="choice", choice=1).status_code, 409)
        self.go(self.sid, "resume")
        self.assertEqual(self.answer(self.alice, kind="choice", choice=1).status_code, 201)
        self.go(self.sid, "end")
        self.assertEqual(self.answer(self.alice, kind="choice", choice=1).status_code, 409)

    def test_not_joined_cannot_answer(self):
        carol = User.objects.create_user(email="c@t.com", password=PW)
        self.assertEqual(self.answer(carol, kind="choice", choice=1).status_code, 404)
        self.assertEqual(client().post(f"/api/v1/decks/live/{self.sid}/respond/", {}, format="json").status_code, 401)

    def test_open_text_waits_for_the_presenter_and_shows_no_author(self):
        r = self.answer(self.alice, kind="text", text="  my idea\x00  ")
        self.assertEqual((r.status_code, r.json()["status"]), (201, "pending"))
        rid = r.json()["id"]
        self.assertEqual(self.poll(self.bob, self.sid).json()["approved_texts"], [])
        pending = client(self.owner).get(f"/api/v1/decks/live/{self.sid}/presenter/").json()["pending"]
        self.assertEqual(pending, [{"id": rid, "text": "my idea", "participant": 1}])
        self.assertEqual(client(self.alice).post(f"/api/v1/decks/live/{self.sid}/moderate/{rid}/", {"action": "approve"}, format="json").status_code, 403)
        self.assertEqual(self.poll(self.bob, self.sid).json()["approved_texts"], [])
        before = self.poll(self.bob, self.sid).json()["version"]
        ok = client(self.owner).post(f"/api/v1/decks/live/{self.sid}/moderate/{rid}/", {"action": "approve"}, format="json")
        self.assertEqual((ok.status_code, ok.json()["status"]), (200, "approved"))
        shown = self.poll(self.bob, self.sid, since=before).json()
        self.assertEqual(shown["approved_texts"], [{"id": rid, "text": "my idea"}])
        self.assertNotIn("alice", json.dumps(shown).lower())
        self.assertEqual(LiveResponse.objects.get(pk=rid).moderated_by_id, self.owner.pk)

    def test_hide_removes_text_and_bad_moderation_is_refused(self):
        rid = self.answer(self.alice, kind="text", text="hello").json()["id"]
        url = f"/api/v1/decks/live/{self.sid}/moderate/{rid}/"
        client(self.owner).post(url, {"action": "approve"}, format="json")
        client(self.staff).post(url, {"action": "hide"}, format="json")
        self.assertEqual(self.poll(self.bob, self.sid).json()["approved_texts"], [])
        self.assertEqual(client(self.owner).post(url, {"action": "delete"}, format="json").status_code, 400)
        self.assertEqual(client(self.owner).post(f"/api/v1/decks/live/{self.sid}/moderate/99999/", {"action": "hide"}, format="json").status_code, 404)

    def test_text_limit_per_card_and_rate_limit(self):
        for _ in range(live.MAX_TEXT_PER_CARD):
            self.assertEqual(self.answer(self.alice, kind="text", text="hi").status_code, 201)
        r = self.answer(self.alice, kind="text", text="hi")
        self.assertEqual((r.status_code, r.json()["code"]), (429, "too_many"))
        from api.decks.throttles import LiveRespondThrottle

        rates = {**LiveRespondThrottle.THROTTLE_RATES, "live_respond": "1/min"}
        with mock.patch.object(LiveRespondThrottle, "THROTTLE_RATES", rates):
            cache.clear()
            codes = [self.answer(self.bob, kind="choice", choice=0).status_code for _ in range(2)]
        self.assertEqual(codes, [201, 429])

    def test_moderation_cannot_reach_another_session(self):
        rid = self.answer(self.alice, kind="text", text="hello").json()["id"]
        s2 = LiveSession.objects.create(deck=self.deck, presenter=self.other_owner, code="QQQQQQQQ")
        r = client(self.other_owner).post(f"/api/v1/decks/live/{s2.pk}/moderate/{rid}/", {"action": "approve"}, format="json")
        self.assertEqual(r.status_code, 404)
        self.assertEqual(LiveResponse.objects.get(pk=rid).status, "pending")


class FixR1Tests(LiveBase):
    """Judge fixes, round 1."""

    def start_status(self, deck):
        return client(self.owner).post(f"/api/v1/decks/{deck.pk}/live/")

    def test_draft_deck_cannot_go_live(self):
        Deck.objects.filter(pk=self.deck.pk).update(status=Deck.STATUS_DRAFT)
        r = self.start_status(self.deck)
        self.assertEqual((r.status_code, r.json()["code"]), (409, "not_published"))
        self.assertEqual(LiveSession.objects.count(), 0)

    def test_unapproved_ai_deck_cannot_go_live_until_approved(self):
        Deck.objects.filter(pk=self.deck.pk).update(ai_generated=True)
        r = self.start_status(self.deck)
        self.assertEqual((r.status_code, r.json()["code"]), (409, "needs_approval"))
        Deck.objects.filter(pk=self.deck.pk).update(approved_by=self.staff)
        self.assertEqual(self.start_status(self.deck).status_code, 201)

    def test_staff_cannot_bypass_the_publish_rule_either(self):
        Deck.objects.filter(pk=self.deck.pk).update(status=Deck.STATUS_DRAFT)
        self.assertEqual(client(self.staff).post(f"/api/v1/decks/{self.deck.pk}/live/").status_code, 409)

    def test_learner_who_is_not_entitled_cannot_join_even_with_the_code(self):
        s = self.start()
        carol = User.objects.create_user(email="carol@t.com", password=PW)
        r = client(carol).post("/api/v1/decks/live/join/", {"code": s["code"]}, format="json")
        self.assertEqual((r.status_code, r.json()["code"]), (404, "not_found"))  # same answer as a wrong code
        self.assertFalse(LiveParticipant.objects.filter(user=carol).exists())
        CourseEnrollment.objects.filter(user=self.bob).update(status="dropped")
        self.assertEqual(client(self.bob).post("/api/v1/decks/live/join/", {"code": s["code"]}, format="json").status_code, 404)
        CourseEnrollment.objects.create(user=carol, course=self.course)
        self.assertEqual(client(carol).post("/api/v1/decks/live/join/", {"code": s["code"]}, format="json").status_code, 200)

    def test_staff_can_join_and_a_deck_without_course_or_program_is_staff_only(self):
        s = self.start()
        self.join(self.staff, s["code"])
        Deck.objects.filter(pk=self.deck.pk).update(course=None)
        s2 = self.start()
        self.assertEqual(client(self.alice).post("/api/v1/decks/live/join/", {"code": s2["code"]}, format="json").status_code, 404)
        self.join(self.staff, s2["code"])

    def test_json_list_or_scalar_body_is_400_not_500(self):
        s = self.start()
        sid = s["id"]
        self.join(self.alice, s["code"])
        urls = ["/api/v1/decks/live/join/", f"/api/v1/decks/live/{sid}/respond/",
                f"/api/v1/decks/live/{sid}/control/", f"/api/v1/decks/live/{sid}/moderate/1/"]
        for body in ([1, 2], "text", 5, [{"action": "end"}]):
            for url in urls:
                user = self.alice if "respond" in url or "join" in url else self.owner
                r = client(user).post(url, body, format="json")
                self.assertEqual(r.status_code, 400, (url, body))
        self.assertEqual(LiveSession.objects.get(pk=sid).status, "open")

    def test_join_ip_limit_fits_a_full_room_behind_one_network(self):
        from api.decks.throttles import LiveJoinIPThrottle, LiveJoinThrottle

        self.assertGreaterEqual(int(LiveJoinIPThrottle.fallback_rate.split("/")[0]), 600)
        self.assertEqual(LiveJoinThrottle.fallback_rate, "10/min")

    def test_moderating_an_ended_session_does_not_bump_the_version(self):
        s = self.start()
        self.join(self.alice, s["code"])
        rid = client(self.alice).post(f"/api/v1/decks/live/{s['id']}/respond/", {"card": self.c1.pk, "kind": "text", "text": "hi"}, format="json").json()["id"]
        self.go(s["id"], "end")
        v = LiveSession.objects.get(pk=s["id"]).version
        r = client(self.owner).post(f"/api/v1/decks/live/{s['id']}/moderate/{rid}/", {"action": "hide"}, format="json")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(LiveSession.objects.get(pk=s["id"]).version, v)

    def test_text_loses_bidi_and_zero_width_characters(self):
        s = self.start()
        p = LiveParticipant.objects.get(pk=self.join_and_pk(s))
        r = live.respond(p, "text", self.c1.pk, text="a\u202eb\u200bc\u2066d\ufeffe\u00adf  g")
        self.assertEqual(r.text, "abcdef  g")
        with self.assertRaises(live.LiveError):
            live.respond(p, "text", self.c1.pk, text="\u200b\u202e  ")

    def join_and_pk(self, s):
        self.join(self.alice, s["code"])
        return LiveParticipant.objects.get(session_id=s["id"], user=self.alice).pk

    def test_arabic_and_persian_joiners_survive_but_dangerous_characters_do_not(self):
        s = self.start()
        p = LiveParticipant.objects.get(pk=self.join_and_pk(s))
        arabic = "می\u200cخواهم\u200f مرحبا\u200d بالعالم\u200e"  # ZWNJ, RLM, ZWJ, LRM
        self.assertEqual(live.respond(p, "text", self.c1.pk, text=arabic).text, arabic)
        mixed = live.respond(p, "text", self.c1.pk, text="a\u200bb\u202ec\u2066d\u2069e می\u200cخواهم").text
        self.assertEqual(mixed, "abcde می\u200cخواهم")

    def test_poll_rechecks_entitlement_and_says_class_is_gone(self):
        s = self.start()
        self.join(self.bob, s["code"])
        self.assertEqual(self.poll(self.bob, s["id"]).status_code, 200)
        CourseEnrollment.objects.filter(user=self.bob).update(status="dropped")
        self.assertEqual(self.poll(self.bob, s["id"]).status_code, 200)  # the answer is reused for 10 s
        cache.clear()  # the 10 s are over
        r = self.poll(self.bob, s["id"])
        self.assertEqual((r.status_code, r.json()["code"]), (404, "not_found"))
        r = client(self.bob).post(f"/api/v1/decks/live/{s['id']}/respond/", {"card": self.c1.pk, "kind": "text", "text": "x"}, format="json")
        self.assertEqual(r.status_code, 404)
        self.assertEqual(LiveResponse.objects.filter(participant__user=self.bob).count(), 0)
        self.assertEqual(self.poll(self.alice, s["id"]).status_code, 404)  # alice never joined: still 404, not 200
        self.join(self.alice, s["code"])
        self.assertEqual(self.poll(self.alice, s["id"]).status_code, 200)

    def test_double_tap_race_on_the_choice_constraint_is_not_a_500(self):
        s = self.start()
        p = LiveParticipant.objects.get(pk=self.join_and_pk(s))
        real = LiveResponse.objects.update_or_create
        calls = {"n": 0}

        def flaky(*a, **kw):
            calls["n"] += 1
            if calls["n"] == 1:
                raise IntegrityError("duplicate")
            return real(*a, **kw)

        with mock.patch.object(type(LiveResponse.objects), "update_or_create", side_effect=flaky):
            self.assertEqual(live.respond(p, "choice", self.c1.pk, choice=1).choice, 1)
        with mock.patch.object(type(LiveResponse.objects), "update_or_create", side_effect=IntegrityError("dup")):
            with self.assertRaises(live.LiveError) as ctx:
                live.respond(p, "choice", self.c1.pk, choice=1)
        self.assertEqual((ctx.exception.status, ctx.exception.code), (409, "busy"))


@unittest.skipUnless(HAS_CHANNELS, "channels is not installed: skipping the websocket consumer test")
class LiveSessionConsumerTests(LiveBase):
    @override_settings(CHANNEL_LAYERS={"default": {"BACKEND": "channels.layers.InMemoryChannelLayer"}})
    def test_seat_rules_and_push(self):
        import asyncio

        from channels.testing import WebsocketCommunicator

        from api.decks.consumers import LiveSessionConsumer

        s = self.start()
        self.join(self.alice, s["code"])

        async def run(user):
            comm = WebsocketCommunicator(LiveSessionConsumer.as_asgi(), f"/ws/live/session/{s['id']}/")
            comm.scope["user"] = user
            comm.scope["url_route"] = {"kwargs": {"sid": s["id"]}}
            ok, _ = await comm.connect()
            if ok:
                first = json.loads(await comm.receive_from())
                await comm.disconnect()
                return first
            return None

        self.assertEqual(set(asyncio.run(run(self.alice))), {"type", "version", "index", "status"})
        self.assertIsNone(asyncio.run(run(self.bob)))  # not joined
