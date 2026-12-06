"""R1.1 fix: learners never see expected_output; the server grades; client results are ignored."""

from unittest import mock

from django.test import override_settings

from api.practice.models import PracticeAttempt, PracticeProblem
from api.practice.tests import PracticeBase, ai_json, ai_returning, AI_CALL

SECRET = "ANSWER-KEY-42"


class ServerGradingTests(PracticeBase):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.p_exact = PracticeProblem.objects.create(
            title="Exact", prompt="Name the answer", problem_type="conceptual",
            expected_output=SECRET, xp_reward=10,
        )
        cls.p_code_key = PracticeProblem.objects.create(
            title="Code key", prompt="print it", problem_type="coding", language="python",
            expected_output=SECRET, xp_reward=10,
        )
        cls.staff = cls.other.__class__.objects.create_user("st@example.com", "pw-12345-xx", is_staff=True)

    def submit(self, problem, body):
        return self.client.post(f"/api/v1/practice/problems/{problem.id}/submit/", body, format="json")

    def test_learner_list_detail_history_have_no_expected_output(self):
        self.login()
        PracticeAttempt.objects.create(user=self.user, problem=self.p_exact, submission="x")
        for url in (
            "/api/v1/practice/problems/",
            f"/api/v1/practice/problems/{self.p_exact.id}/",
            f"/api/v1/practice/problems/{self.p_code_key.id}/",
            "/api/v1/practice/history/",
        ):
            r = self.client.get(url)
            self.assertEqual(r.status_code, 200)
            self.assertNotIn("expected_output", r.content.decode(), url)
            self.assertNotIn(SECRET, r.content.decode(), url)

    def test_anonymous_detail_has_no_expected_output(self):
        r = self.client.get(f"/api/v1/practice/problems/{self.p_exact.id}/")
        self.assertNotIn("expected_output", r.json())
        self.assertNotIn(SECRET, r.content.decode())

    def test_staff_detail_still_has_expected_output(self):
        self.login(self.staff)
        r = self.client.get(f"/api/v1/practice/problems/{self.p_exact.id}/")
        self.assertEqual(r.json()["expected_output"], SECRET)

    def test_correct_answer_graded_right_on_server(self):
        self.login()
        r = self.submit(self.p_exact, {"submission": "  answer-key-42 "})
        self.assertEqual(r.status_code, 201)
        body = r.json()
        self.assertTrue(body["passed"])
        self.assertEqual(body["score"], 100)
        self.assertEqual(body["graded_by"], "server")
        self.assertEqual(body["xp_awarded"], 10)
        self.assertNotIn(SECRET, r.content.decode())

    def test_wrong_answer_graded_wrong_on_server(self):
        self.login()
        r = self.submit(self.p_exact, {"submission": "something else"})
        body = r.json()
        self.assertFalse(body["passed"])
        self.assertEqual(body["score"], 0)
        self.assertEqual(body["xp_awarded"], 0)
        self.assertEqual(body["graded_by"], "server")

    def test_forged_client_result_is_ignored(self):
        self.login()
        r = self.submit(self.p_exact, {
            "submission": "wrong", "output": SECRET, "passed": True, "score": 100,
        })
        body = r.json()
        self.assertFalse(body["passed"])
        self.assertEqual(body["score"], 0)
        self.assertEqual(body["output"], "")

    def test_forged_passed_on_ai_graded_problem_is_ignored(self):
        self.login()
        with mock.patch(AI_CALL, ai_returning(ai_json(10))):
            r = self.submit(self.p_easy, {"submission": "x", "passed": True, "score": 100})
        self.assertFalse(r.json()["passed"])
        self.assertEqual(r.json()["score"], 10)

    def test_correct_answer_twice_gives_no_xp_the_second_time(self):
        self.login()
        first = self.submit(self.p_exact, {"submission": SECRET}).json()
        second = self.submit(self.p_exact, {"submission": SECRET}).json()
        self.assertEqual(first["xp_awarded"], 10)
        self.assertTrue(second["passed"])
        self.assertEqual(second["xp_awarded"], 0)

    def test_submission_over_5000_chars_is_400(self):
        self.login()
        ok = self.submit(self.p_exact, {"submission": "a" * 5000})
        self.assertEqual(ok.status_code, 201)
        r = self.submit(self.p_exact, {"submission": "a" * 5001})
        self.assertEqual(r.status_code, 400)
        self.assertEqual(PracticeAttempt.objects.filter(user=self.user).count(), 1)

    def test_submit_is_throttled_per_user(self):
        from django.core.cache import cache
        cache.clear()
        with override_settings(PRACTICE_SUBMIT_THROTTLE_RATE="3/min"):
            self.login()
            codes = [self.submit(self.p_exact, {"submission": "no"}).status_code for _ in range(5)]
            self.assertEqual(codes, [201, 201, 201, 429, 429])
            self.login(self.other)  # another user has their own counter
            self.assertEqual(self.submit(self.p_exact, {"submission": "no"}).status_code, 201)
        cache.clear()

    def test_coding_problem_is_ungraded_even_with_matching_output(self):
        self.login()
        fake = ai_returning(ai_json(100))
        with mock.patch(AI_CALL, fake):
            r = self.submit(self.p_code_key, {"submission": "print(1)", "output": SECRET, "passed": True})
        body = r.json()
        self.assertEqual(r.status_code, 201)
        self.assertFalse(body["passed"])
        self.assertTrue(body["evaluation"]["ungraded"])
        self.assertTrue(body["evaluation"]["practice_only"])
        self.assertEqual(body["xp_awarded"], 0)
        self.assertEqual(body["graded_by"], "server")
        fake.assert_not_called()  # learner code is never run or sent for grading
