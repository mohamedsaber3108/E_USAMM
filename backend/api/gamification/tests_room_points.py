"""E4 (P21-A6-T1, T2): room points through XPRule and the live-class tracking feed.

Real events only: every point row and feed row below comes from a real join, answer or approval.
Flag ROOM_POINTS_ENABLED is off by default; auth comes before the flag on the feed route.
"""
from unittest import mock

from django.core.cache import cache
from django.test import override_settings

from api.access.models import Grant
from api.analytics.models import LearningEvent
from api.analytics.views_room import RoomFeedView
from api.core.models import AdminAuditLog
from api.decks.models import LiveResponse
from api.decks.tests_live import ON, PW, LiveBase, client
from api.decks.throttles import RoomFeedThrottle
from api.gamification import room_points
from api.gamification.models import RoomPoint, XPRule, XPTransaction
from api.users.models import User
from services.learner_data_registry import LEARNER_DATA

FEED = "/api/v1/analytics/room-feed/"
RP_ON = dict(ON, ROOM_POINTS_ENABLED=True)
EVENTS_ON = mock.patch("services.learning_events._enabled", return_value=True)


class Base(LiveBase):
    def setUp(self):
        super().setUp()
        cache.clear()
        XPRule.objects.create(verb="room.choice", xp=10)
        XPRule.objects.create(verb="room.text_approved", xp=5)

    def room(self):
        data = self.start()
        self.join(self.alice, data["code"])
        return data["id"]

    def answer(self, user, sid, card, choice=0):
        return client(user).post(f"/api/v1/decks/live/{sid}/respond/",
                                 {"kind": "choice", "card": card.pk, "choice": choice}, format="json")


@override_settings(**ON)
class FlagOffTests(Base):
    def test_nothing_is_written_while_the_flag_is_off(self):
        with EVENTS_ON:
            sid = self.room()
            self.assertEqual(self.answer(self.alice, sid, self.c1).status_code, 201)
        self.assertEqual(RoomPoint.objects.count(), 0)
        self.assertEqual(XPTransaction.objects.filter(source="room_points").count(), 0)
        self.assertEqual(LearningEvent.objects.count(), 0)

    def test_no_room_rule_is_seeded_by_migrations(self):
        XPRule.objects.all().delete()
        self.assertFalse(XPRule.objects.filter(verb__startswith="room.").exists())


@override_settings(**RP_ON)
class PointsTests(Base):
    def test_a_real_choice_pays_once_through_the_rule(self):
        sid = self.room()
        self.assertEqual(self.answer(self.alice, sid, self.c1).status_code, 201)
        self.assertEqual(self.answer(self.alice, sid, self.c1, choice=1).status_code, 201)  # changed mind
        row = RoomPoint.objects.get()
        self.assertEqual((row.user_id, row.points, row.kind), (self.alice.pk, 10, "choice"))
        tx = XPTransaction.objects.get(source="room_points")
        self.assertEqual((tx.amount, tx.source_id), (10, row.pk))
        from api.users.models import UserProfile

        self.assertEqual(UserProfile.objects.get(user=self.alice).total_xp, 10)

    def test_no_active_rule_means_no_points(self):
        XPRule.objects.filter(verb="room.choice").update(active=False)
        sid = self.room()
        self.answer(self.alice, sid, self.c1)
        self.assertEqual(RoomPoint.objects.count(), 0)
        self.assertEqual(XPTransaction.objects.filter(source="room_points").count(), 0)

    def test_a_rejected_answer_pays_nothing(self):
        sid = self.room()
        r = client(self.alice).post(f"/api/v1/decks/live/{sid}/respond/",
                                    {"kind": "choice", "card": self.c3.pk, "choice": 0}, format="json")
        self.assertEqual(r.status_code, 409)  # not the card on screen
        self.assertEqual(RoomPoint.objects.count(), 0)

    def test_text_pays_only_after_approval(self):
        sid = self.room()
        r = client(self.alice).post(f"/api/v1/decks/live/{sid}/respond/",
                                    {"kind": "text", "card": self.c1.pk, "text": "an idea"}, format="json")
        self.assertEqual(r.status_code, 201)
        self.assertEqual(RoomPoint.objects.count(), 0)
        rid = r.json()["id"]
        url = f"/api/v1/decks/live/{sid}/moderate/{rid}/"
        client(self.owner).post(url, {"action": "hide"}, format="json")
        self.assertEqual(RoomPoint.objects.count(), 0)
        client(self.owner).post(url, {"action": "approve"}, format="json")
        client(self.owner).post(url, {"action": "approve"}, format="json")  # twice: still one award
        row = RoomPoint.objects.get()
        self.assertEqual((row.user_id, row.points, row.kind), (self.alice.pk, 5, "text"))

    def test_session_cap(self):
        XPRule.objects.filter(verb="room.choice").update(xp=150)
        sid = self.room()
        self.answer(self.alice, sid, self.c1)
        self.go(sid, "advance")
        self.answer(self.alice, sid, self.c2)
        self.assertEqual(list(RoomPoint.objects.order_by("id").values_list("points", flat=True)), [150, 50])
        self.go(sid, "advance")
        self.answer(self.alice, sid, self.c3)
        self.assertEqual(RoomPoint.objects.count(), 2)  # capped at ROOM_SESSION_CAP

    def test_a_failure_in_points_never_breaks_the_answer(self):
        sid = self.room()
        with mock.patch("services.gamification_service.GamificationService.award_xp", side_effect=RuntimeError("x")):
            self.assertEqual(self.answer(self.alice, sid, self.c1).status_code, 201)
        self.assertEqual(LiveResponse.objects.count(), 1)

    def test_award_logs_no_person_data(self):
        with mock.patch("services.gamification_service.GamificationService.award_xp", side_effect=RuntimeError("alice@t.com")):
            with self.assertLogs("api.gamification.room_points", level="WARNING") as logs:
                room_points.award(self.alice, 1, 2, "choice")
        text = "\n".join(logs.output)
        self.assertIn("RuntimeError", text)
        self.assertNotIn("alice", text)


@override_settings(**RP_ON)
class FixRoundOneTests(Base):
    def test_a_host_earns_nothing_in_their_own_room(self):
        data = self.start()
        sid = data["id"]
        self.join(self.owner, data["code"])  # the presenter joins their own room
        with EVENTS_ON:
            self.assertEqual(self.answer(self.owner, sid, self.c1).status_code, 201)
        self.assertEqual(room_points.award(self.owner, sid, self.c1.pk, "choice"), 0)
        self.assertEqual(RoomPoint.objects.count(), 0)
        self.assertEqual(XPTransaction.objects.filter(source="room_points").count(), 0)
        self.assertEqual(LearningEvent.objects.filter(actor=self.owner).count(), 0)

    def test_a_host_gets_nothing_when_their_own_text_is_approved(self):
        data = self.start()
        sid = data["id"]
        self.join(self.owner, data["code"])
        r = client(self.owner).post(f"/api/v1/decks/live/{sid}/respond/",
                                    {"kind": "text", "card": self.c1.pk, "text": "mine"}, format="json")
        client(self.owner).post(f"/api/v1/decks/live/{sid}/moderate/{r.json()['id']}/", {"action": "approve"}, format="json")
        self.assertEqual(RoomPoint.objects.count(), 0)

    def test_the_award_takes_a_row_lock_before_reading_the_cap(self):
        from django.db.models.query import QuerySet

        sid = self.room()
        real = QuerySet.select_for_update
        seen = []

        def spy(qs, *a, **k):
            seen.append(qs.model)
            return real(qs, *a, **k)

        with mock.patch.object(QuerySet, "select_for_update", autospec=True, side_effect=spy):
            self.assertEqual(room_points.award(self.alice, sid, self.c1.pk, "choice"), 10)
        self.assertIn(User, seen)  # the learner's row is locked, so two awards at once run one after the other

    def test_the_cap_holds_when_awards_come_one_after_the_other_at_the_edge(self):
        XPRule.objects.filter(verb="room.choice").update(xp=150)
        sid = self.room()
        got = [room_points.award(self.alice, sid, pk, "choice") for pk in (self.c1.pk, self.c2.pk, self.c3.pk)]
        self.assertEqual(got, [150, 50, 0])
        self.assertEqual(sum(RoomPoint.objects.values_list("points", flat=True)), room_points.ROOM_SESSION_CAP)

    def test_points_text_has_english_and_arabic(self):
        sid = self.room()
        self.answer(self.alice, sid, self.c1)
        text = XPTransaction.objects.get(source="room_points").description
        self.assertIn("Live class points", text)
        self.assertIn("نقاط الحصة المباشرة", text)
        for label in room_points.FEED_LABELS.values():
            self.assertTrue(label["en"] and label["ar"])

    def test_approval_never_breaks_when_the_user_lookup_fails(self):
        from api.decks.models import LiveParticipant

        sid = self.room()
        r = client(self.alice).post(f"/api/v1/decks/live/{sid}/respond/",
                                    {"kind": "text", "card": self.c1.pk, "text": "idea"}, format="json")
        url = f"/api/v1/decks/live/{sid}/moderate/{r.json()['id']}/"
        with mock.patch.object(LiveParticipant, "user", new_callable=mock.PropertyMock, side_effect=RuntimeError("x")):
            resp = client(self.owner).post(url, {"action": "approve"}, format="json")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(LiveResponse.objects.get(pk=r.json()["id"]).status, "approved")
        self.assertEqual(RoomPoint.objects.count(), 0)

    def test_the_feed_needs_decks_and_the_live_flag_too(self):
        self.assertEqual(client(self.alice).get(FEED).status_code, 200)
        with override_settings(LIVE_REALTIME_ENABLED=False):
            self.assertEqual(client(self.alice).get(FEED).status_code, 404)
        with override_settings(DECKS_ENABLED=False):
            self.assertEqual(client(self.alice).get(FEED).status_code, 404)


@override_settings(**RP_ON)
class TrackingTests(Base):
    def test_join_and_answer_become_events(self):
        with EVENTS_ON:
            sid = self.room()
            self.answer(self.alice, sid, self.c1)
            self.answer(self.alice, sid, self.c1, choice=1)  # same card again: one row
        kinds = sorted(LearningEvent.objects.filter(actor=self.alice).values_list("verb", "object_type"))
        self.assertEqual(kinds, [("answered", "live_card"), ("attempted", "live_room")])

    def test_events_stay_off_with_the_learning_events_flag_off(self):
        sid = self.room()
        self.answer(self.alice, sid, self.c1)
        self.assertEqual(LearningEvent.objects.count(), 0)
        self.assertEqual(RoomPoint.objects.count(), 1)


@override_settings(**RP_ON)
class FeedTests(Base):
    def setUp(self):
        super().setUp()
        self.coded = User.objects.create_user(email="coded@t.com", password=PW, is_staff=True)
        Grant.objects.create(user=self.coded, code="analytics.report.view")
        self.plain = User.objects.create_user(email="plain@t.com", password=PW, is_staff=True)
        with EVENTS_ON:
            data = self.start()
            self.join(self.alice, data["code"])
            self.join(self.bob, data["code"])
            self.answer(self.alice, data["id"], self.c1)

    def get(self, who=None, **params):
        return client(who).get(FEED, params)

    def test_learner_sees_only_their_own_feed(self):
        body = self.get(self.alice).json()
        self.assertEqual(body["points_total"], 10)
        self.assertEqual([i["type"] for i in body["items"]], ["live_card", "live_room"])
        self.assertEqual(self.get(self.bob).json()["points_total"], 0)
        self.assertEqual(len(self.get(self.bob).json()["items"]), 1)

    def test_labels_in_english_and_arabic_and_no_person_data(self):
        r = self.get(self.alice)
        item = r.json()["items"][0]
        self.assertTrue(item["label"]["en"] and item["label"]["ar"])
        text = r.content.decode()
        for needle in ("alice", "@t.com", "Alice"):
            self.assertNotIn(needle, text)

    def test_learner_cannot_name_another_user(self):
        self.assertEqual(self.get(self.bob, user=self.alice.pk).status_code, 403)
        self.assertEqual(self.get(self.alice, user=self.alice.pk).status_code, 403)

    def test_staff_needs_the_named_permission(self):
        self.assertEqual(self.get(self.plain, user=self.alice.pk).status_code, 403)
        r = self.get(self.coded, user=self.alice.pk)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["points_total"], 10)
        self.assertTrue(AdminAuditLog.objects.filter(action="analytics.room_feed.view", object_id=str(self.alice.pk)).exists())
        self.assertEqual(self.get(self.coded, user=999999).status_code, 404)
        self.assertEqual(self.get(self.coded, user="abc").status_code, 400)

    def test_anonymous_is_refused(self):
        self.assertIn(self.get().status_code, (401, 403))

    def test_paging_is_bounded(self):
        r = self.get(self.alice, limit=1).json()
        self.assertEqual((len(r["items"]), r["next_offset"]), (1, 1))
        self.assertIsNone(self.get(self.alice, limit=1, offset=1).json()["next_offset"])
        for bad in ({"limit": 0}, {"limit": 51}, {"limit": "x"}, {"offset": 1001}, {"offset": -1}):
            self.assertEqual(self.get(self.alice, **bad).status_code, 400, bad)

    def test_throttle_is_set(self):
        self.assertIn(RoomFeedThrottle, RoomFeedView.throttle_classes)
        self.assertEqual(RoomFeedThrottle.fallback_rate, "30/min")


class FeedFlagTests(Base):
    def test_flag_off_is_404_but_sign_in_and_permission_come_first(self):
        coded = User.objects.create_user(email="c2@t.com", password=PW, is_staff=True)
        Grant.objects.create(user=coded, code="analytics.report.view")
        self.assertEqual(client(self.alice).get(FEED).status_code, 404)
        self.assertEqual(client(self.alice).get(FEED, {"user": self.bob.pk}).status_code, 403)
        self.assertEqual(client(coded).get(FEED, {"user": self.bob.pk}).status_code, 404)
        self.assertIn(client().get(FEED).status_code, (401, 403))


class RegistryTests(Base):
    def test_room_points_are_registered_as_learner_data(self):
        self.assertIn(("gamification.RoomPoint", "user"), LEARNER_DATA)
        self.assertEqual(RoomPoint._meta.get_field("user").remote_field.on_delete.__name__, "CASCADE")
