"""Route tests for the practice app (T-07 slice 2). No network: the AI call is mocked."""

import json
import unittest
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from api.gamification.models import XPTransaction
from api.practice.models import PracticeAttempt, PracticeProblem
from api.users.models import UserProfile

User = get_user_model()

AI_CALL = "api.practice.views.get_ai_service"


def ai_returning(text):
    """A fake AI service whose _call_api returns `text`."""
    svc = mock.Mock()
    svc._call_api.return_value = text
    return mock.Mock(return_value=svc)


def ai_json(score, passed=None):
    body = {"score": score, "feedback": "ok", "strengths": ["s"], "improvements": ["i"]}
    if passed is not None:
        body["passed"] = passed
    return json.dumps(body)


class PracticeBase(TestCase):
    @classmethod
    def setUpTestData(cls):
        PracticeProblem.objects.all().delete()  # drop migration seed data
        cls.user = User.objects.create_user("p1@example.com", "pw-12345-xx", first_name="A", last_name="B")
        cls.other = User.objects.create_user("p2@example.com", "pw-12345-xx", first_name="C", last_name="D")
        cls.p_easy = PracticeProblem.objects.create(
            title="Easy one", title_ar="سهل", prompt="Explain X", prompt_ar="اشرح",
            difficulty="beginner", problem_type="written", xp_reward=20,
            solution="SECRET-SOLUTION", evaluation_guidance="SECRET-GUIDE",
        )
        cls.p_code = PracticeProblem.objects.create(
            title="Code one", prompt="Write loop", difficulty="advanced",
            problem_type="coding", language="python", xp_reward=10,
        )
        cls.p_off = PracticeProblem.objects.create(title="Hidden", prompt="n/a", is_active=False)

    def setUp(self):
        self.client = APIClient()

    def login(self, user=None):
        self.client.force_authenticate(user or self.user)


class ProblemListTests(PracticeBase):
    url = "/api/v1/practice/problems/"

    def ids(self, resp):
        data = resp.json()
        rows = data["results"] if isinstance(data, dict) else data
        return {r["id"] for r in rows}

    def test_anonymous_can_list_active_only(self):
        r = self.client.get(self.url)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(self.ids(r), {self.p_easy.id, self.p_code.id})

    def test_list_hides_solution_and_guidance(self):
        r = self.client.get(self.url)
        self.assertNotIn("SECRET", r.content.decode())

    def test_filter_difficulty_and_type_and_language(self):
        self.assertEqual(self.ids(self.client.get(self.url, {"difficulty": "advanced"})), {self.p_code.id})
        self.assertEqual(self.ids(self.client.get(self.url, {"problem_type": "written"})), {self.p_easy.id})
        self.assertEqual(self.ids(self.client.get(self.url, {"language": "python"})), {self.p_code.id})

    def test_search_matches_english_and_arabic_title(self):
        self.assertEqual(self.ids(self.client.get(self.url, {"search": "Easy"})), {self.p_easy.id})
        self.assertEqual(self.ids(self.client.get(self.url, {"search": "سهل"})), {self.p_easy.id})
        self.assertEqual(self.ids(self.client.get(self.url, {"search": "zzz-none"})), set())

    def test_bad_filter_values_return_empty_not_error(self):
        self.assertEqual(self.ids(self.client.get(self.url, {"difficulty": "nope"})), set())

    def test_unknown_domain_id_gives_empty_list(self):
        r = self.client.get(self.url, {"domain": "9999"})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(self.ids(r), set())

    def test_arabic_title_when_lang_ar(self):
        r = self.client.get(self.url, {"lang": "ar"})
        titles = {row["id"]: row["title"] for row in r.json()["results"]}
        self.assertEqual(titles[self.p_easy.id], "سهل")
        self.assertEqual(titles[self.p_code.id], "Code one")  # no Arabic title: falls back

    def test_arabic_from_accept_language_header(self):
        r = self.client.get(self.url, HTTP_ACCEPT_LANGUAGE="ar-EG")
        titles = {row["id"]: row["title"] for row in r.json()["results"]}
        self.assertEqual(titles[self.p_easy.id], "سهل")

    def test_bug_domain_filter_non_numeric(self):
        # BUG: ?domain=abc raises ValueError in get_queryset (domain_id=params["domain"]) -> HTTP 500, not 400/empty list.
        c = APIClient(raise_request_exception=False)
        r = c.get(self.url, {"domain": "abc"})
        self.assertLess(r.status_code, 500)  # a crash must not pass as the bug
        self.assertIn(r.status_code, (200, 400))


class ProblemDetailTests(PracticeBase):
    def url(self, pk):
        return f"/api/v1/practice/problems/{pk}/"

    def test_anonymous_gets_detail(self):
        r = self.client.get(self.url(self.p_easy.id))
        self.assertEqual(r.status_code, 200)
        body = r.json()
        self.assertEqual(body["id"], self.p_easy.id)
        self.assertEqual(body["prompt"], "Explain X")
        self.assertNotIn("SECRET", r.content.decode())
        self.assertNotIn("solution", body)

    def test_arabic_prompt(self):
        r = self.client.get(self.url(self.p_easy.id), {"lang": "ar"})
        self.assertEqual(r.json()["prompt"], "اشرح")
        self.assertEqual(r.json()["title"], "سهل")

    def test_coding_detail_has_language(self):
        r = self.client.get(self.url(self.p_code.id))
        self.assertEqual(r.json()["language"], "python")

    def test_inactive_is_404(self):
        self.assertEqual(self.client.get(self.url(self.p_off.id)).status_code, 404)

    def test_missing_is_404(self):
        self.assertEqual(self.client.get(self.url(999999)).status_code, 404)


class SubmitTests(PracticeBase):
    def url(self, pk):
        return f"/api/v1/practice/problems/{pk}/submit/"

    def test_no_auth_is_401_and_nothing_saved(self):
        r = self.client.post(self.url(self.p_easy.id), {"submission": "x"}, format="json")
        self.assertIn(r.status_code, (401, 403))
        self.assertEqual(PracticeAttempt.objects.count(), 0)

    def test_empty_submission_is_400(self):
        self.login()
        for body in ({}, {"submission": ""}, {"submission": "   "}, {"submission": None}):
            r = self.client.post(self.url(self.p_easy.id), body, format="json")
            self.assertEqual(r.status_code, 400, body)
        self.assertEqual(PracticeAttempt.objects.count(), 0)

    def test_unknown_problem_is_404(self):
        self.login()
        r = self.client.post(self.url(999999), {"submission": "x"}, format="json")
        self.assertEqual(r.status_code, 404)
        self.assertEqual(PracticeAttempt.objects.count(), 0)

    def test_inactive_problem_is_404(self):
        self.login()
        r = self.client.post(self.url(self.p_off.id), {"submission": "x"}, format="json")
        self.assertEqual(r.status_code, 404)

    def test_passing_attempt_saves_row_and_awards_scaled_xp(self):
        self.login()
        with mock.patch(AI_CALL, ai_returning(ai_json(80))):
            r = self.client.post(
                self.url(self.p_easy.id), {"submission": " my answer ", "output": "out"}, format="json"
            )
        self.assertEqual(r.status_code, 201)
        a = PracticeAttempt.objects.get()
        self.assertEqual((a.user_id, a.problem_id), (self.user.id, self.p_easy.id))
        self.assertEqual(a.submission, "my answer")  # trimmed
        self.assertEqual(a.output, "")  # client output is ignored
        self.assertEqual(a.score, 80)
        self.assertTrue(a.passed)
        self.assertEqual(a.xp_awarded, 16)  # round(20 * 80 / 100)
        self.assertEqual(r.json()["xp_awarded"], 16)
        self.assertEqual(UserProfile.objects.get(user=self.user).total_xp, 16)
        tx = XPTransaction.objects.get(user=self.user)
        self.assertEqual((tx.amount, tx.source, tx.source_id), (16, "practice_problem", a.id))

    def test_failing_attempt_gives_no_xp(self):
        self.login()
        with mock.patch(AI_CALL, ai_returning(ai_json(30))):
            r = self.client.post(self.url(self.p_easy.id), {"submission": "bad"}, format="json")
        self.assertEqual(r.status_code, 201)
        a = PracticeAttempt.objects.get()
        self.assertFalse(a.passed)
        self.assertEqual(a.score, 30)
        self.assertEqual(a.xp_awarded, 0)
        self.assertFalse(XPTransaction.objects.filter(user=self.user).exists())

    def test_minimum_xp_is_one(self):
        self.login()
        low = PracticeProblem.objects.create(title="t", prompt="p", xp_reward=1)
        with mock.patch(AI_CALL, ai_returning(ai_json(60))):
            self.client.post(self.url(low.id), {"submission": "ok"}, format="json")
        self.assertEqual(PracticeAttempt.objects.get().xp_awarded, 1)

    def test_ai_prompt_includes_problem_and_output_but_not_solution(self):
        self.login()
        fake = ai_returning(ai_json(70))
        with mock.patch(AI_CALL, fake):
            self.client.post(
                self.url(self.p_easy.id), {"submission": "ANSWER", "output": "PRINTED"}, format="json"
            )
        prompt = fake.return_value._call_api.call_args.kwargs["prompt"]
        self.assertIn("Explain X", prompt)
        self.assertIn("ANSWER", prompt)
        self.assertNotIn("PRINTED", prompt)  # client-reported output never reaches the grader
        self.assertNotIn("SECRET-SOLUTION", prompt)
        self.assertIn("Respond in English.", prompt)

    def test_arabic_request_asks_for_arabic(self):
        self.login()
        fake = ai_returning(ai_json(70))
        with mock.patch(AI_CALL, fake):
            self.client.post(self.url(self.p_easy.id) + "?lang=ar", {"submission": "x"}, format="json")
        self.assertIn("Respond in Arabic.", fake.return_value._call_api.call_args.kwargs["prompt"])

    def test_ai_failure_saves_neutral_failed_attempt(self):
        self.login()
        svc = mock.Mock()
        svc._call_api.side_effect = RuntimeError("bedrock down")
        with mock.patch(AI_CALL, mock.Mock(return_value=svc)):
            r = self.client.post(self.url(self.p_easy.id), {"submission": "x"}, format="json")
        self.assertEqual(r.status_code, 201)
        a = PracticeAttempt.objects.get()
        self.assertEqual((a.score, a.passed, a.xp_awarded), (50, False, 0))
        self.assertIn("could not be fully evaluated", a.feedback)

    def test_ai_failure_in_arabic_gives_arabic_feedback(self):
        self.login()
        svc = mock.Mock()
        svc._call_api.side_effect = RuntimeError("down")
        with mock.patch(AI_CALL, mock.Mock(return_value=svc)):
            self.client.post(self.url(self.p_easy.id) + "?lang=ar", {"submission": "x"}, format="json")
        self.assertIn("تعذّر", PracticeAttempt.objects.get().feedback)

    def test_non_json_ai_reply_is_stored_as_failed(self):
        self.login()
        with mock.patch(AI_CALL, ai_returning("just words, no json")):
            r = self.client.post(self.url(self.p_easy.id), {"submission": "x"}, format="json")
        self.assertEqual(r.status_code, 201)
        a = PracticeAttempt.objects.get()
        self.assertEqual((a.score, a.passed), (50, False))
        self.assertEqual(a.feedback, "just words, no json")

    def test_gamification_error_does_not_break_submit(self):
        self.login()
        boom = mock.Mock()
        boom.award_xp.side_effect = RuntimeError("xp down")
        with mock.patch(AI_CALL, ai_returning(ai_json(90))), mock.patch(
            "api.practice.views.get_gamification_service", return_value=boom
        ):
            r = self.client.post(self.url(self.p_easy.id), {"submission": "x"}, format="json")
        self.assertEqual(r.status_code, 201)
        a = PracticeAttempt.objects.get()
        self.assertTrue(a.passed)
        self.assertEqual(a.xp_awarded, 0)

    def test_score_is_clamped_to_0_100(self):
        self.login()
        with mock.patch(AI_CALL, ai_returning(ai_json(500))):
            self.client.post(self.url(self.p_easy.id), {"submission": "x"}, format="json")
        self.assertEqual(PracticeAttempt.objects.get().score, 100)

    def test_json_fence_in_ai_reply_is_parsed(self):
        self.login()
        with mock.patch(AI_CALL, ai_returning("```json\n" + ai_json(75) + "\n```")):
            self.client.post(self.url(self.p_easy.id), {"submission": "x"}, format="json")
        self.assertEqual(PracticeAttempt.objects.get().score, 75)

    def test_ai_says_passed_true_with_low_score_does_not_pass(self):
        # EDU-O19-PRACTICE-STD: the server decides from pass_score (default 60); the AI flag is ignored.
        self.login()
        with mock.patch(AI_CALL, ai_returning(ai_json(10, passed=True))):
            self.client.post(self.url(self.p_easy.id), {"submission": "x"}, format="json")
        a = PracticeAttempt.objects.get()
        self.assertEqual((a.score, a.passed), (10, False))

    def test_non_numeric_ai_score_falls_back_to_50(self):
        self.login()
        with mock.patch(AI_CALL, ai_returning('{"score": "high"}')):
            r = self.client.post(self.url(self.p_easy.id), {"submission": "x"}, format="json")
        self.assertEqual(r.status_code, 201)
        self.assertEqual(PracticeAttempt.objects.get().score, 50)

    def test_submit_by_two_users_is_isolated(self):
        with mock.patch(AI_CALL, ai_returning(ai_json(80))):
            self.login(self.user)
            self.client.post(self.url(self.p_easy.id), {"submission": "mine"}, format="json")
            self.login(self.other)
            self.client.post(self.url(self.p_easy.id), {"submission": "theirs"}, format="json")
        self.assertEqual(PracticeAttempt.objects.filter(user=self.user).count(), 1)
        self.assertEqual(PracticeAttempt.objects.filter(user=self.other).count(), 1)
        self.assertEqual(UserProfile.objects.get(user=self.other).total_xp, 16)


class HistoryTests(PracticeBase):
    url = "/api/v1/practice/history/"

    def test_no_auth_is_401(self):
        self.assertIn(self.client.get(self.url).status_code, (401, 403))

    def test_only_own_attempts_are_listed(self):
        mine = PracticeAttempt.objects.create(user=self.user, problem=self.p_easy, submission="m", score=70)
        PracticeAttempt.objects.create(user=self.other, problem=self.p_easy, submission="THEIRS", score=90)
        self.login()
        r = self.client.get(self.url)
        self.assertEqual(r.status_code, 200)
        rows = r.json()["results"]
        self.assertEqual([x["id"] for x in rows], [mine.id])
        self.assertNotIn("THEIRS", r.content.decode())

    def test_empty_history(self):
        self.login()
        self.assertEqual(self.client.get(self.url).json()["results"], [])

    def test_newest_first(self):
        a = PracticeAttempt.objects.create(user=self.user, problem=self.p_easy, submission="1")
        b = PracticeAttempt.objects.create(user=self.user, problem=self.p_code, submission="2")
        self.login()
        ids = [x["id"] for x in self.client.get(self.url).json()["results"]]
        self.assertEqual(ids, [b.id, a.id])
