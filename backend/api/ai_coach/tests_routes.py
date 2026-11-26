"""
Route tests for the ai_coach app (T-07 slice 2). No network: every AI call is mocked.
The Masar suggestions route (GET /ai-coach/suggestions/) is covered by PR #5 and not repeated here.
"""

import unittest
from datetime import timedelta
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from api.ai_coach.models import (
    AIInsight, CoachSession, SmartNudge, StudySession, TutorSession, UserLearningPattern,
)
from api.courses.models import Card, Course, CourseCategory, CourseEnrollment

User = get_user_model()
BASE = "/api/v1/ai-coach/"
AI = "api.ai_coach.views.get_ai_service"
CTX = "api.ai_coach.views.get_ai_context_service"


def fake_ai(**methods):
    svc = mock.Mock()
    for name, value in methods.items():
        getattr(svc, name).return_value = value
    return svc


def fake_ctx():
    c = mock.Mock()
    c.get_coach_context.return_value = {"catalog": "x"}
    return c


class CoachBase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user("c1@example.com", "pw-12345-xx", first_name="A", last_name="B")
        cls.other = User.objects.create_user("c2@example.com", "pw-12345-xx", first_name="C", last_name="D")
        cat = CourseCategory.objects.create(name="Cat", slug="cat-t07b")
        cls.course = Course.objects.create(
            title="Alpha Course", slug="alpha-course", description="d", category=cat,
            duration_hours=1, instructor=cls.user, status="published")
        cls.course2 = Course.objects.create(
            title="Beta Course", slug="beta-course", description="d", category=cat,
            duration_hours=1, instructor=cls.user, status="published")
        cls.card = Card.objects.create(
            course=cls.course, card_id="k1", card_type="knowledge", title="K", content="CARD-BODY")

    def setUp(self):
        self.client = APIClient()
        # A client that returns a 500 response instead of re-raising, to detect crashes.
        self.crash_client = APIClient(raise_request_exception=False)

    def login(self, user=None):
        self.client.force_authenticate(user or self.user)
        self.crash_client.force_authenticate(user or self.user)

    def assert_denied(self, resp):
        self.assertIn(resp.status_code, (401, 403))


# ───────────────────────────── coach sessions ─────────────────────────────

class CoachSessionTests(CoachBase):
    url = BASE + "sessions/"

    def make(self, user=None, **kw):
        return CoachSession.objects.create(user=user or self.user, session_type="general", **kw)

    def test_no_auth_everywhere(self):
        s = self.make()
        for method, path in (
            ("get", self.url), ("post", self.url), ("get", f"{self.url}{s.id}/"),
            ("patch", f"{self.url}{s.id}/"), ("delete", f"{self.url}{s.id}/"),
            ("post", f"{self.url}{s.id}/message/"), ("get", self.url + "active/"),
            ("post", f"{self.url}{s.id}/close/"),
        ):
            self.assert_denied(getattr(self.client, method)(path, {}, format="json"))
        self.assertTrue(CoachSession.objects.filter(id=s.id, active=True).exists())

    def test_create(self):
        self.login()
        r = self.client.post(self.url, {"session_type": "career", "title": "T"}, format="json")
        self.assertEqual(r.status_code, 201)
        s = CoachSession.objects.get()
        self.assertEqual((s.user_id, s.session_type, s.title, s.active), (self.user.id, "career", "T", True))

    def test_create_links_course_and_ignores_unknown_ids(self):
        self.login()
        r = self.client.post(
            self.url, {"session_type": "learning", "course_id": self.course.id, "career_goal_id": 99999},
            format="json")
        self.assertEqual(r.status_code, 201)
        s = CoachSession.objects.get()
        self.assertEqual((s.course_id, s.career_goal_id), (self.course.id, None))

    def test_create_bad_input(self):
        self.login()
        for body in ({}, {"title": "no type"}, {"session_type": "x", "course_id": "abc"}):
            self.assertEqual(self.client.post(self.url, body, format="json").status_code, 400, body)
        self.assertEqual(CoachSession.objects.count(), 0)

    def test_list_only_mine(self):
        mine = self.make()
        self.make(user=self.other, title="THEIRS")
        self.login()
        r = self.client.get(self.url)
        self.assertEqual(r.status_code, 200)
        self.assertEqual([x["id"] for x in r.json()["results"]], [mine.id])
        self.assertNotIn("THEIRS", r.content.decode())

    def test_retrieve_mine_and_other_is_404(self):
        mine = self.make()
        theirs = self.make(user=self.other)
        self.login()
        self.assertEqual(self.client.get(f"{self.url}{mine.id}/").status_code, 200)
        self.assertEqual(self.client.get(f"{self.url}{theirs.id}/").status_code, 404)

    def test_update_mine(self):
        s = self.make(title="old")
        self.login()
        r = self.client.patch(f"{self.url}{s.id}/", {"title": "new"}, format="json")
        self.assertEqual(r.status_code, 200)
        s.refresh_from_db()
        self.assertEqual(s.title, "new")

    def test_cannot_update_or_delete_other_users_session(self):
        theirs = self.make(user=self.other, title="keep")
        self.login()
        self.assertEqual(self.client.patch(f"{self.url}{theirs.id}/", {"title": "x"}, format="json").status_code, 404)
        self.assertEqual(self.client.delete(f"{self.url}{theirs.id}/").status_code, 404)
        theirs.refresh_from_db()
        self.assertEqual(theirs.title, "keep")

    def test_delete_mine(self):
        s = self.make()
        self.login()
        self.assertEqual(self.client.delete(f"{self.url}{s.id}/").status_code, 204)
        self.assertFalse(CoachSession.objects.filter(id=s.id).exists())

    def test_message_stores_both_turns(self):
        s = self.make()
        self.login()
        ai = fake_ai(coach_respond_with_course_detection={"response": "Hello back"})
        with mock.patch(AI, return_value=ai), mock.patch(CTX, return_value=fake_ctx()):
            r = self.client.post(f"{self.url}{s.id}/message/", {"message": "Hi"}, format="json")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["message"], "Hello back")
        s.refresh_from_db()
        self.assertEqual([(m["role"], m["content"]) for m in s.messages],
                         [("user", "Hi"), ("assistant", "Hello back")])
        self.assertEqual(s.message_count, 2)
        kwargs = ai.coach_respond_with_course_detection.call_args.kwargs
        self.assertEqual(kwargs["user_message"], "Hi")
        self.assertEqual(kwargs["user"], self.user)

    def test_message_merges_client_context_over_server_context(self):
        s = self.make()
        self.login()
        ai = fake_ai(coach_respond_with_course_detection={"response": "ok"})
        with mock.patch(AI, return_value=ai), mock.patch(CTX, return_value=fake_ctx()):
            self.client.post(f"{self.url}{s.id}/message/", {"message": "Hi", "context": {"extra": 1}}, format="json")
        ctx = ai.coach_respond_with_course_detection.call_args.kwargs["context"]
        self.assertEqual((ctx["catalog"], ctx["extra"]), ("x", 1))

    def test_message_survives_context_service_failure(self):
        s = self.make()
        self.login()
        ai = fake_ai(coach_respond_with_course_detection={"response": "ok"})
        bad = mock.Mock()
        bad.get_coach_context.side_effect = RuntimeError("redis down")
        with mock.patch(AI, return_value=ai), mock.patch(CTX, return_value=bad):
            r = self.client.post(f"{self.url}{s.id}/message/", {"message": "Hi"}, format="json")
        self.assertEqual(r.status_code, 200)

    def test_message_bad_input_saves_nothing(self):
        s = self.make()
        self.login()
        for body in ({}, {"message": ""}, {"message": "x", "context": "notadict"}):
            with mock.patch(AI) as ai:
                r = self.client.post(f"{self.url}{s.id}/message/", body, format="json")
            self.assertEqual(r.status_code, 400, body)
            ai.assert_not_called()
        s.refresh_from_db()
        self.assertEqual(s.messages, [])

    def test_message_to_other_users_session_is_404_and_ai_not_called(self):
        theirs = self.make(user=self.other)
        self.login()
        with mock.patch(AI) as ai:
            r = self.client.post(f"{self.url}{theirs.id}/message/", {"message": "Hi"}, format="json")
        self.assertEqual(r.status_code, 404)
        ai.assert_not_called()
        theirs.refresh_from_db()
        self.assertEqual(theirs.messages, [])

    def test_active_lists_only_my_active(self):
        a = self.make()
        self.make(active=False)
        self.make(user=self.other)
        self.login()
        r = self.client.get(self.url + "active/")
        self.assertEqual([x["id"] for x in r.json()], [a.id])

    def test_close_sets_inactive(self):
        s = self.make()
        self.login()
        self.assertEqual(self.client.post(f"{self.url}{s.id}/close/").status_code, 200)
        s.refresh_from_db()
        self.assertFalse(s.active)

    def test_close_other_users_session_is_404(self):
        theirs = self.make(user=self.other)
        self.login()
        self.assertEqual(self.client.post(f"{self.url}{theirs.id}/close/").status_code, 404)
        theirs.refresh_from_db()
        self.assertTrue(theirs.active)


# ───────────────────────────── tutor sessions ─────────────────────────────

class TutorSessionTests(CoachBase):
    url = BASE + "tutor/"

    def make(self, user=None, **kw):
        return TutorSession.objects.create(user=user or self.user, course=self.course, **kw)

    def test_no_auth_everywhere(self):
        s = self.make()
        for method, path in (
            ("get", self.url), ("post", self.url), ("get", f"{self.url}{s.id}/"),
            ("patch", f"{self.url}{s.id}/"), ("delete", f"{self.url}{s.id}/"),
            ("post", f"{self.url}{s.id}/message/"), ("get", self.url + "active/"),
            ("post", f"{self.url}{s.id}/close/"),
        ):
            self.assert_denied(getattr(self.client, method)(path, {}, format="json"))

    def test_create_with_card(self):
        self.login()
        r = self.client.post(self.url, {"course_id": self.course.id, "card_id": self.card.id}, format="json")
        self.assertEqual(r.status_code, 201)
        s = TutorSession.objects.get()
        self.assertEqual((s.user_id, s.course_id, s.card_id), (self.user.id, self.course.id, self.card.id))

    def test_create_unknown_course_404_unknown_card_ignored(self):
        self.login()
        self.assertEqual(self.client.post(self.url, {"course_id": 99999}, format="json").status_code, 404)
        self.assertEqual(TutorSession.objects.count(), 0)
        r = self.client.post(self.url, {"course_id": self.course.id, "card_id": 99999}, format="json")
        self.assertEqual(r.status_code, 201)
        self.assertIsNone(TutorSession.objects.get().card_id)

    def test_create_bad_input(self):
        self.login()
        for body in ({}, {"course_id": "abc"}, {"course_id": None}):
            self.assertEqual(self.client.post(self.url, body, format="json").status_code, 400, body)

    def test_list_and_retrieve_only_mine(self):
        mine = self.make()
        theirs = self.make(user=self.other)
        self.login()
        r = self.client.get(self.url)
        self.assertEqual([x["id"] for x in r.json()["results"]], [mine.id])
        self.assertEqual(r.json()["results"][0]["course_title"], "Alpha Course")
        self.assertEqual(self.client.get(f"{self.url}{mine.id}/").status_code, 200)
        self.assertEqual(self.client.get(f"{self.url}{theirs.id}/").status_code, 404)

    def test_update_and_delete_mine_but_not_others(self):
        mine = self.make()
        theirs = self.make(user=self.other, current_topic="keep")
        self.login()
        r = self.client.patch(f"{self.url}{mine.id}/", {"current_topic": "loops"}, format="json")
        self.assertEqual(r.status_code, 200)
        mine.refresh_from_db()
        self.assertEqual(mine.current_topic, "loops")
        self.assertEqual(self.client.patch(f"{self.url}{theirs.id}/", {"current_topic": "x"}, format="json").status_code, 404)
        self.assertEqual(self.client.delete(f"{self.url}{theirs.id}/").status_code, 404)
        self.assertEqual(self.client.delete(f"{self.url}{mine.id}/").status_code, 204)
        self.assertTrue(TutorSession.objects.filter(id=theirs.id, current_topic="keep").exists())

    def test_message_uses_card_content_and_stores_turns(self):
        s = self.make(card=self.card)
        self.login()
        ai = fake_ai(tutor_respond="Here is help")
        with mock.patch(AI, return_value=ai):
            r = self.client.post(f"{self.url}{s.id}/message/", {"message": "Why?"}, format="json")
        self.assertEqual(r.status_code, 200)
        ai.tutor_respond.assert_called_once_with("CARD-BODY", "Why?")
        s.refresh_from_db()
        self.assertEqual([m["role"] for m in s.messages], ["user", "assistant"])
        self.assertEqual((s.messages[1]["content"], s.message_count), ("Here is help", 2))

    def test_message_can_switch_card_and_ignores_unknown_card(self):
        s = self.make()
        self.login()
        with mock.patch(AI, return_value=fake_ai(tutor_respond="ok")):
            self.client.post(f"{self.url}{s.id}/message/", {"message": "Q", "card_id": self.card.id}, format="json")
            s.refresh_from_db()
            self.assertEqual(s.card_id, self.card.id)
            r = self.client.post(f"{self.url}{s.id}/message/", {"message": "Q", "card_id": 99999}, format="json")
        self.assertEqual(r.status_code, 200)

    def test_message_bad_input(self):
        s = self.make()
        self.login()
        with mock.patch(AI) as ai:
            for body in ({}, {"message": ""}):
                self.assertEqual(self.client.post(f"{self.url}{s.id}/message/", body, format="json").status_code, 400)
        ai.assert_not_called()
        s.refresh_from_db()
        self.assertEqual(s.messages, [])

    def test_message_to_other_users_session_is_404(self):
        theirs = self.make(user=self.other)
        self.login()
        with mock.patch(AI) as ai:
            r = self.client.post(f"{self.url}{theirs.id}/message/", {"message": "hi"}, format="json")
        self.assertEqual(r.status_code, 404)
        ai.assert_not_called()

    def test_active_and_close(self):
        a = self.make()
        self.make(active=False)
        self.make(user=self.other)
        self.login()
        self.assertEqual([x["id"] for x in self.client.get(self.url + "active/").json()], [a.id])
        self.assertEqual(self.client.post(f"{self.url}{a.id}/close/").status_code, 200)
        a.refresh_from_db()
        self.assertFalse(a.active)

    def test_close_other_users_session_is_404(self):
        theirs = self.make(user=self.other)
        self.login()
        self.assertEqual(self.client.post(f"{self.url}{theirs.id}/close/").status_code, 404)
        theirs.refresh_from_db()
        self.assertTrue(theirs.active)


# ───────────────────────────── insights ─────────────────────────────

class InsightTests(CoachBase):
    url = BASE + "insights/"

    def make(self, user=None, **kw):
        kw.setdefault("insight_type", "gap")
        return AIInsight.objects.create(user=user or self.user, title=kw.pop("title", "t"), description="d", **kw)

    def test_no_auth_everywhere(self):
        i = self.make()
        for method, path in (
            ("get", self.url), ("get", f"{self.url}{i.id}/"), ("post", f"{self.url}{i.id}/dismiss/"),
            ("post", f"{self.url}{i.id}/action/"), ("get", self.url + "recommendations/"),
        ):
            self.assert_denied(getattr(self.client, method)(path))
        i.refresh_from_db()
        self.assertEqual((i.is_dismissed, i.is_actioned), (False, False))

    def test_list_only_mine_hides_dismissed_by_default(self):
        shown = self.make()
        hidden = self.make(is_dismissed=True)
        self.make(user=self.other, title="THEIRS")
        self.login()
        r = self.client.get(self.url)
        self.assertEqual([x["id"] for x in r.json()["results"]], [shown.id])
        self.assertNotIn("THEIRS", r.content.decode())
        r = self.client.get(self.url, {"include_dismissed": "true"})
        self.assertEqual({x["id"] for x in r.json()["results"]}, {shown.id, hidden.id})

    def test_filter_by_type(self):
        gap = self.make(insight_type="gap")
        self.make(insight_type="strength")
        self.login()
        r = self.client.get(self.url, {"insight_type": "gap"})
        self.assertEqual([x["id"] for x in r.json()["results"]], [gap.id])

    def test_retrieve_mine_other_404(self):
        mine = self.make()
        theirs = self.make(user=self.other)
        self.login()
        self.assertEqual(self.client.get(f"{self.url}{mine.id}/").status_code, 200)
        self.assertEqual(self.client.get(f"{self.url}{theirs.id}/").status_code, 404)

    def test_read_only_no_create_update_delete(self):
        mine = self.make()
        self.login()
        self.assertEqual(self.client.post(self.url, {"insight_type": "gap", "title": "x", "description": "y"},
                                          format="json").status_code, 405)
        self.assertEqual(self.client.patch(f"{self.url}{mine.id}/", {"title": "x"}, format="json").status_code, 405)
        self.assertEqual(self.client.delete(f"{self.url}{mine.id}/").status_code, 405)
        self.assertEqual(AIInsight.objects.count(), 1)

    def test_dismiss_and_action_change_state(self):
        i = self.make()
        j = self.make()
        self.login()
        self.assertEqual(self.client.post(f"{self.url}{i.id}/dismiss/").status_code, 200)
        self.assertEqual(self.client.post(f"{self.url}{j.id}/action/").status_code, 200)
        i.refresh_from_db()
        j.refresh_from_db()
        self.assertEqual((i.is_dismissed, i.is_actioned), (True, False))
        self.assertEqual((j.is_dismissed, j.is_actioned), (False, True))
        # A dismissed insight is hidden from the default queryset, so it can no longer be actioned.
        self.assertEqual(self.client.post(f"{self.url}{i.id}/action/").status_code, 404)

    def test_dismiss_and_action_on_other_users_insight_is_404(self):
        theirs = self.make(user=self.other)
        self.login()
        self.assertEqual(self.client.post(f"{self.url}{theirs.id}/dismiss/").status_code, 404)
        self.assertEqual(self.client.post(f"{self.url}{theirs.id}/action/").status_code, 404)
        theirs.refresh_from_db()
        self.assertEqual((theirs.is_dismissed, theirs.is_actioned), (False, False))

    def test_recommendations_only_mine_and_type_recommendation(self):
        rec = self.make(insight_type="recommendation")
        self.make(insight_type="gap")
        self.make(insight_type="recommendation", user=self.other)
        self.login()
        r = self.client.get(self.url + "recommendations/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual([x["id"] for x in r.json()], [rec.id])


# ───────────────────────────── stateless AI endpoints ─────────────────────────────

class AnalyzeTests(CoachBase):
    url = BASE + "analyze/"

    def test_no_auth(self):
        with mock.patch(AI) as ai:
            self.assert_denied(self.client.post(self.url, {"answers": [1]}, format="json"))
        ai.assert_not_called()

    def test_empty_answers_400(self):
        self.login()
        with mock.patch(AI) as ai:
            for body in ({}, {"answers": []}):
                self.assertEqual(self.client.post(self.url, body, format="json").status_code, 400)
        ai.assert_not_called()

    def test_success_returns_service_result(self):
        self.login()
        ai = fake_ai(analyze_assessment={"level": "intermediate"})
        with mock.patch(AI, return_value=ai):
            r = self.client.post(self.url, {"answers": [{"q": 1, "a": 2}]}, format="json")
        self.assertEqual((r.status_code, r.json()), (200, {"level": "intermediate"}))
        ai.analyze_assessment.assert_called_once_with([{"q": 1, "a": 2}])


class RecommendTests(CoachBase):
    url = BASE + "recommend/"

    def test_no_auth(self):
        self.assert_denied(self.client.post(self.url, {}, format="json"))

    def test_success_passes_fields_and_defaults(self):
        self.login()
        ai = fake_ai(recommend_path={"path": ["a"]})
        with mock.patch(AI, return_value=ai):
            r = self.client.post(self.url, {"profile": {"x": 1}, "career_goal": "dev"}, format="json")
        self.assertEqual((r.status_code, r.json()), (200, {"path": ["a"]}))
        ai.recommend_path.assert_called_once_with({"x": 1}, "dev", "intermediate")

    def test_empty_body_uses_defaults(self):
        self.login()
        ai = fake_ai(recommend_path={})
        with mock.patch(AI, return_value=ai):
            self.assertEqual(self.client.post(self.url, {}, format="json").status_code, 200)
        ai.recommend_path.assert_called_once_with({}, "", "intermediate")


class ChatTests(CoachBase):
    url = BASE + "chat/"

    def chat(self, response_text, body=None, **extra):
        ai = fake_ai(coach_respond_with_course_detection={"response": response_text})
        with mock.patch(AI, return_value=ai), mock.patch(CTX, return_value=fake_ctx()):
            r = self.client.post(self.url, body or {"message": "help me"}, format="json", **extra)
        return r, ai

    def test_no_auth(self):
        with mock.patch(AI) as ai:
            self.assert_denied(self.client.post(self.url, {"message": "x"}, format="json"))
        ai.assert_not_called()

    def test_empty_message_400(self):
        self.login()
        with mock.patch(AI) as ai:
            for body in ({}, {"message": ""}):
                self.assertEqual(self.client.post(self.url, body, format="json").status_code, 400)
        ai.assert_not_called()

    def test_plain_reply_enrols_nobody(self):
        self.login()
        r, ai = self.chat("Try learning to plan your week.")
        self.assertEqual(r.status_code, 200)
        body = r.json()
        self.assertEqual(body["response"], "Try learning to plan your week.")
        self.assertEqual((body["auto_enrolled"], body["bundle_created"], body["bundle_id"]), ([], False, None))
        self.assertEqual(CourseEnrollment.objects.count(), 0)
        kwargs = ai.coach_respond_with_course_detection.call_args.kwargs
        self.assertEqual((kwargs["user_message"], kwargs["user"]), ("help me", self.user))
        self.assertEqual(kwargs["context"], {"catalog": "x"})

    def test_course_request_fields_are_passed_through(self):
        self.login()
        ai = fake_ai(coach_respond_with_course_detection={
            "response": "r", "course_request_created": True, "course_request_message": "m",
            "course_request_message_ar": "م", "closest_matches": [{"id": 1}]})
        with mock.patch(AI, return_value=ai), mock.patch(CTX, return_value=fake_ctx()):
            body = self.client.post(self.url, {"message": "x"}, format="json").json()
        self.assertEqual((body["course_request_created"], body["course_request_message_ar"], body["closest_matches"]),
                         (True, "م", [{"id": 1}]))

    def test_one_course_mentioned_enrols_user_once(self):
        self.login()
        r, _ = self.chat("You should take Alpha Course first.")
        self.assertEqual([c["slug"] for c in r.json()["auto_enrolled"]], ["alpha-course"])
        e = CourseEnrollment.objects.get()
        self.assertEqual((e.user_id, e.course_id, e.status), (self.user.id, self.course.id, "active"))
        r2, _ = self.chat("Alpha Course again")
        self.assertEqual(r2.json()["auto_enrolled"], [])
        self.assertEqual(CourseEnrollment.objects.count(), 1)

    @unittest.expectedFailure
    def test_bug_two_courses_mentioned_bundle_enrolment_fails(self):
        # BUG: with 2+ courses in the reply, bundle.enroll_user_in_courses() raises
        # "Invalid field name(s) for model CourseEnrollment: 'source'". The view swallows it:
        # the chat answers 200 but bundle_created is False, nobody is enrolled, and an
        # orphan CourseBundle row is left behind.
        from api.courses.models import CourseBundle
        self.login()
        r, _ = self.chat("Take Alpha Course then Beta Course.", {"message": "path", "context": {"career_goal": "dev"}})
        self.assertLess(r.status_code, 500)  # a crash must not pass as the bug
        body = r.json()
        self.assertTrue(body["bundle_created"])
        bundle = CourseBundle.objects.get(id=body["bundle_id"])
        self.assertEqual((bundle.user_id, bundle.learning_goal), (self.user.id, "dev"))
        self.assertEqual(CourseEnrollment.objects.filter(user=self.user).count(), 2)

    def test_two_courses_mentioned_current_behaviour_answer_survives(self):
        self.login()
        r, _ = self.chat("Take Alpha Course then Beta Course.")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["response"], "Take Alpha Course then Beta Course.")

    def test_draft_course_in_reply_is_not_enrolled(self):
        self.login()
        Course.objects.filter(id=self.course.id).update(status="draft")
        r, _ = self.chat("Take Alpha Course")
        self.assertEqual(r.json()["auto_enrolled"], [])
        self.assertEqual(CourseEnrollment.objects.count(), 0)

    def test_context_service_failure_still_answers(self):
        self.login()
        bad = mock.Mock()
        bad.get_coach_context.side_effect = RuntimeError("down")
        ai = fake_ai(coach_respond_with_course_detection={"response": "fine"})
        with mock.patch(AI, return_value=ai), mock.patch(CTX, return_value=bad):
            r = self.client.post(self.url, {"message": "x", "context": {"a": 1}}, format="json")
        self.assertEqual(r.json()["response"], "fine")
        self.assertEqual(ai.coach_respond_with_course_detection.call_args.kwargs["context"], {"a": 1})


class HelpTests(CoachBase):
    url = BASE + "help/"

    def test_no_auth(self):
        with mock.patch(AI) as ai:
            self.assert_denied(self.client.post(self.url, {"question": "x"}, format="json"))
        ai.assert_not_called()

    def test_empty_question_400(self):
        self.login()
        for body in ({}, {"question": ""}, {"card_content": "only card"}):
            self.assertEqual(self.client.post(self.url, body, format="json").status_code, 400)

    def test_success(self):
        self.login()
        ai = fake_ai(tutor_respond="Answer")
        with mock.patch(AI, return_value=ai):
            r = self.client.post(self.url, {"question": "Q", "card_content": "C", "context": {"k": 1}}, format="json")
        self.assertEqual((r.status_code, r.json()), (200, {"response": "Answer"}))
        ai.tutor_respond.assert_called_once_with("C", "Q", {"k": 1})


class EvaluateTests(CoachBase):
    url = BASE + "evaluate/"

    def test_no_auth(self):
        with mock.patch(AI) as ai:
            self.assert_denied(self.client.post(self.url, {"submission": "x"}, format="json"))
        ai.assert_not_called()

    def test_empty_submission_400(self):
        self.login()
        for body in ({}, {"submission": ""}, {"instructions": "only"}):
            self.assertEqual(self.client.post(self.url, body, format="json").status_code, 400)

    def test_success(self):
        self.login()
        ai = fake_ai(evaluate_submission={"score": 88})
        with mock.patch(AI, return_value=ai):
            r = self.client.post(self.url, {"instructions": "I", "submission": "S", "rubric": {"r": 1}}, format="json")
        self.assertEqual((r.status_code, r.json()), (200, {"score": 88}))
        ai.evaluate_submission.assert_called_once_with("I", "S", {"r": 1})

    def test_suggestions_route_needs_auth(self):
        # Only the auth gate; the suggestion logic itself is tested in PR #5.
        self.assert_denied(self.client.get(BASE + "suggestions/"))


# ───────────────────────────── nudges ─────────────────────────────

class NudgeTests(CoachBase):
    url = BASE + "nudges/"

    def make(self, user=None, **kw):
        kw.setdefault("expires_at", timezone.now() + timedelta(days=1))
        kw.setdefault("nudge_type", "study_reminder")
        return SmartNudge.objects.create(
            user=user or self.user, title="t", title_ar="ت", message="m", message_ar="م", **kw)

    def test_no_auth_everywhere(self):
        n = self.make()
        for method, path in (
            ("get", self.url), ("post", self.url), ("get", f"{self.url}{n.id}/"),
            ("patch", f"{self.url}{n.id}/"), ("delete", f"{self.url}{n.id}/"),
            ("post", self.url + "generate/"), ("post", f"{self.url}{n.id}/dismiss/"),
            ("post", f"{self.url}{n.id}/action_taken/"), ("get", self.url + "active/"),
        ):
            self.assert_denied(getattr(self.client, method)(path, {}, format="json"))
        n.refresh_from_db()
        self.assertEqual((n.is_dismissed, n.is_actioned), (False, False))

    def test_list_only_mine_live_and_undismissed(self):
        live = self.make(priority=10)
        self.make(is_dismissed=True)
        self.make(expires_at=timezone.now() - timedelta(hours=1))
        self.make(user=self.other)
        self.login()
        r = self.client.get(self.url)
        self.assertEqual(r.status_code, 200)
        self.assertEqual([x["id"] for x in r.json()["results"]], [live.id])
        self.assertTrue(r.json()["results"][0]["is_active"])

    def test_list_orders_by_priority(self):
        low = self.make(priority=1)
        high = self.make(priority=90)
        self.login()
        ids = [x["id"] for x in self.client.get(self.url).json()["results"]]
        self.assertEqual(ids, [high.id, low.id])

    def test_retrieve_mine_other_404(self):
        mine = self.make()
        theirs = self.make(user=self.other)
        self.login()
        self.assertEqual(self.client.get(f"{self.url}{mine.id}/").status_code, 200)
        self.assertEqual(self.client.get(f"{self.url}{theirs.id}/").status_code, 404)

    def test_update_mine_but_not_others(self):
        mine = self.make()
        theirs = self.make(user=self.other, priority=5)
        self.login()
        self.assertEqual(self.client.patch(f"{self.url}{mine.id}/", {"priority": 77}, format="json").status_code, 200)
        mine.refresh_from_db()
        self.assertEqual(mine.priority, 77)
        self.assertEqual(self.client.patch(f"{self.url}{theirs.id}/", {"priority": 1}, format="json").status_code, 404)
        self.assertEqual(self.client.delete(f"{self.url}{theirs.id}/").status_code, 404)
        theirs.refresh_from_db()
        self.assertEqual(theirs.priority, 5)

    def test_delete_mine(self):
        mine = self.make()
        self.login()
        self.assertEqual(self.client.delete(f"{self.url}{mine.id}/").status_code, 204)
        self.assertFalse(SmartNudge.objects.filter(id=mine.id).exists())

    def test_dismiss_and_action_taken(self):
        n = self.make()
        self.login()
        self.assertEqual(self.client.post(f"{self.url}{n.id}/dismiss/").json(), {"status": "dismissed"})
        n2 = self.make()
        self.assertEqual(self.client.post(f"{self.url}{n2.id}/action_taken/").json(), {"status": "actioned"})
        n.refresh_from_db()
        n2.refresh_from_db()
        self.assertTrue(n.is_dismissed)
        self.assertTrue(n2.is_actioned)

    def test_dismiss_and_action_on_other_users_nudge_is_404(self):
        theirs = self.make(user=self.other)
        self.login()
        self.assertEqual(self.client.post(f"{self.url}{theirs.id}/dismiss/").status_code, 404)
        self.assertEqual(self.client.post(f"{self.url}{theirs.id}/action_taken/").status_code, 404)
        theirs.refresh_from_db()
        self.assertEqual((theirs.is_dismissed, theirs.is_actioned), (False, False))

    def test_active_returns_max_five_of_mine(self):
        for p in range(7):
            self.make(priority=p)
        self.make(user=self.other)
        self.login()
        r = self.client.get(self.url + "active/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["count"], 5)
        self.assertEqual(len(r.json()["nudges"]), 5)
        self.assertEqual([n["priority"] for n in r.json()["nudges"]], [6, 5, 4, 3, 2])

    def test_generate_uses_recent_cache_unless_forced(self):
        self.make()
        self.login()
        r = self.client.post(self.url + "generate/", {}, format="json")
        self.assertEqual(r.status_code, 200)
        self.assertFalse(r.json()["generated"])
        self.assertEqual(len(r.json()["nudges"]), 1)

    def test_generate_forced_calls_generator_and_returns_its_nudges(self):
        self.login()
        made = self.make(user=self.user)
        with mock.patch("api.ai_coach.nudge_views.NudgeGenerator") as gen:
            gen.return_value.generate_nudges.return_value = [made]
            r = self.client.post(self.url + "generate/", {"force_refresh": True, "limit": 2}, format="json")
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.json()["generated"])
        self.assertEqual(r.json()["message"], "Generated 1 new nudges")
        gen.assert_called_once_with(self.user)
        gen.return_value.generate_nudges.assert_called_once_with(limit=2)

    def test_generate_without_history_runs_real_generator_and_only_makes_my_nudges(self):
        self.login()
        r = self.client.post(self.url + "generate/", {"force_refresh": True}, format="json")
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.json()["generated"])
        self.assertLessEqual(len(r.json()["nudges"]), 3)
        self.assertFalse(SmartNudge.objects.exclude(user=self.user).exists())
        self.assertTrue(UserLearningPattern.objects.filter(user=self.user).exists())

    def test_generate_bad_limit_400(self):
        self.login()
        for body in ({"limit": 0}, {"limit": 11}, {"limit": "x"}, {"force_refresh": "maybe"}):
            self.assertEqual(self.client.post(self.url + "generate/", body, format="json").status_code, 400, body)

    @unittest.expectedFailure
    def test_bug_create_nudge_by_client_crashes(self):
        # BUG: POST /nudges/ is exposed by ModelViewSet but the serializer has no `user`;
        # save() hits a NOT NULL error -> HTTP 500. Should be 405/403 (nudges are system-made).
        self.login()
        body = {"nudge_type": "study_reminder", "title": "t", "title_ar": "ت", "message": "m", "message_ar": "م"}
        r = self.crash_client.post(self.url, body, format="json")
        self.assertLess(r.status_code, 500)  # a crash must not pass as the bug
        self.assertIn(r.status_code, (400, 403, 405))


# ───────────────────────────── analytics ─────────────────────────────

class AnalyticsTests(CoachBase):
    url = BASE + "analytics/"

    def test_no_auth_everywhere(self):
        for method, path in (
            ("get", self.url + "1/"), ("get", self.url + "study_history/"),
            ("post", self.url + "start_session/"), ("post", self.url + "end_session/"),
        ):
            self.assert_denied(getattr(self.client, method)(path, {}, format="json"))
        self.assertEqual(StudySession.objects.count(), 0)

    @unittest.expectedFailure
    def test_bug_pattern_retrieve_route_crashes(self):
        # BUG: LearningAnalyticsViewSet.retrieve(self, request) has no `pk` argument, but the router
        # only maps GET analytics/<pk>/ to it -> TypeError -> HTTP 500. The pattern endpoint is unreachable.
        self.login()
        r = self.crash_client.get(self.url + f"{self.user.id}/")
        self.assertLess(r.status_code, 500)  # a crash must not pass as the bug
        self.assertEqual(r.status_code, 200)

    def test_analytics_list_route_does_not_exist(self):
        self.login()
        self.assertEqual(self.client.get(self.url).status_code, 404)

    def test_start_session_creates_row_for_me(self):
        self.login()
        r = self.client.post(self.url + "start_session/", {"course_id": self.course.id}, format="json")
        self.assertEqual(r.status_code, 201)
        s = StudySession.objects.get()
        self.assertEqual((s.user_id, s.course_id, s.ended_at), (self.user.id, self.course.id, None))
        self.assertEqual(r.json()["course_title"], "Alpha Course")

    def test_start_session_without_course(self):
        self.login()
        r = self.client.post(self.url + "start_session/", {}, format="json")
        self.assertEqual(r.status_code, 201)
        self.assertIsNone(StudySession.objects.get().course_id)

    @unittest.expectedFailure
    def test_bug_start_session_non_numeric_course_id_crashes(self):
        # BUG: course_id is passed to the ORM without validation; "abc" raises ValueError -> HTTP 500, should be 400.
        self.login()
        r = self.crash_client.post(self.url + "start_session/", {"course_id": "abc"}, format="json")
        self.assertLess(r.status_code, 500)  # a crash must not pass as the bug
        self.assertEqual(r.status_code, 400)

    def test_end_session_saves_stats_and_updates_pattern(self):
        s = StudySession.objects.create(user=self.user, course=self.course)
        self.login()
        r = self.client.post(
            self.url + "end_session/",
            {"session_id": s.id, "cards_completed": 4, "quizzes_attempted": 2, "quizzes_passed": 1}, format="json")
        self.assertEqual(r.status_code, 200)
        s.refresh_from_db()
        self.assertIsNotNone(s.ended_at)
        self.assertEqual((s.cards_completed, s.quizzes_attempted, s.quizzes_passed), (4, 2, 1))
        p = UserLearningPattern.objects.get(user=self.user)
        self.assertEqual(p.study_sessions_count, 1)
        self.assertEqual(p.last_course_id, self.course.id)
        self.assertIsNotNone(p.last_study_date)

    def test_end_session_404_for_missing_other_users_or_already_ended(self):
        theirs = StudySession.objects.create(user=self.other)
        done = StudySession.objects.create(user=self.user, ended_at=timezone.now())
        self.login()
        for body in ({}, {"session_id": 99999}, {"session_id": theirs.id}, {"session_id": done.id}):
            self.assertEqual(self.client.post(self.url + "end_session/", body, format="json").status_code, 404, body)
        theirs.refresh_from_db()
        self.assertIsNone(theirs.ended_at)
        self.assertFalse(UserLearningPattern.objects.filter(user=self.other).exists())

    @unittest.expectedFailure
    def test_bug_end_session_non_numeric_id_crashes(self):
        # BUG: session_id "abc" goes straight into StudySession.objects.get(id=...) -> ValueError -> HTTP 500, should be 400/404.
        self.login()
        r = self.crash_client.post(self.url + "end_session/", {"session_id": "abc"}, format="json")
        self.assertLess(r.status_code, 500)  # a crash must not pass as the bug
        self.assertIn(r.status_code, (400, 404))

    def test_study_history_only_mine_within_window(self):
        mine = StudySession.objects.create(user=self.user)
        old = StudySession.objects.create(user=self.user)
        StudySession.objects.filter(id=old.id).update(started_at=timezone.now() - timedelta(days=30))
        StudySession.objects.create(user=self.other)
        self.login()
        r = self.client.get(self.url + "study_history/")
        self.assertEqual([x["id"] for x in r.json()], [mine.id])
        r = self.client.get(self.url + "study_history/", {"days": 60})
        self.assertEqual({x["id"] for x in r.json()}, {mine.id, old.id})

    @unittest.expectedFailure
    def test_bug_study_history_non_numeric_days_crashes(self):
        # BUG: int(request.query_params.get('days')) with "abc" -> ValueError -> HTTP 500, should be 400 or the default of 7.
        self.login()
        r = self.crash_client.get(self.url + "study_history/", {"days": "abc"})
        self.assertLess(r.status_code, 500)  # a crash must not pass as the bug
        self.assertIn(r.status_code, (200, 400))
