"""EDU-O19-PRACTICE-STD: objective, skill, prerequisites, completion criteria, server-side pass score."""

from unittest import mock

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from api.practice.models import PracticeAttempt, PracticeProblem
from api.practice.tests import AI_CALL, ai_json, ai_returning

User = get_user_model()


class PracticeStandard(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(email="std@t.com", password="pw12345!")
        self.client = APIClient()
        self.client.force_authenticate(self.user)
        self.basics = PracticeProblem.objects.create(title="Basics", title_ar="أساسيات", prompt="p")
        self.problem = PracticeProblem.objects.create(
            title="Loops", prompt="Write a loop", objective="Write a for loop", objective_ar="اكتب حلقة",
            skill="loops", completion_criteria="Prints 1 to 10", completion_criteria_ar="يطبع 1 إلى 10",
            pass_score=75,
        )
        self.problem.prerequisites.add(self.basics, self.problem)  # self-link is ignored

    def detail(self, lang=None):
        headers = {"HTTP_ACCEPT_LANGUAGE": lang} if lang else {}
        return self.client.get(f"/api/v1/practice/problems/{self.problem.id}/", **headers).data

    def submit(self, ai_text):
        with mock.patch(AI_CALL, ai_returning(ai_text)):
            return self.client.post(f"/api/v1/practice/problems/{self.problem.id}/submit/",
                                    {"submission": "for i in range(10): print(i+1)"}, format="json")

    def test_detail_carries_the_standard_fields(self):
        d = self.detail()
        self.assertEqual((d["objective"], d["skill"], d["completion_criteria"], d["pass_score"]),
                         ("Write a for loop", "loops", "Prints 1 to 10", 75))
        self.assertEqual(d["prerequisites"], [{"id": self.basics.id, "title": "Basics", "passed": False}])

    def test_prerequisite_shows_passed_once_the_learner_passed_it(self):
        PracticeAttempt.objects.create(user=self.user, problem=self.basics, submission="x", score=90, passed=True)
        self.assertTrue(self.detail()["prerequisites"][0]["passed"])

    def test_the_server_decides_passed_from_pass_score_not_the_ai(self):
        r = self.submit(ai_json(70, passed=True))
        self.assertEqual(r.status_code, 201)
        self.assertFalse(PracticeAttempt.objects.get().passed)
        PracticeAttempt.objects.all().delete()
        self.submit(ai_json(75, passed=False))
        self.assertTrue(PracticeAttempt.objects.get().passed)

    def test_an_answer_that_could_not_be_evaluated_never_passes(self):
        self.problem.pass_score = 10
        self.problem.save()
        self.submit("no json here")
        self.assertFalse(PracticeAttempt.objects.get().passed)

    def test_the_evaluator_prompt_names_the_objective_completion_and_pass_score(self):
        fake = ai_returning(ai_json(80))
        with mock.patch(AI_CALL, fake):
            self.client.post(f"/api/v1/practice/problems/{self.problem.id}/submit/", {"submission": "x"}, format="json")
        prompt = fake.return_value._call_api.call_args.kwargs["prompt"]
        self.assertIn("Objective: Write a for loop", prompt)
        self.assertIn("Completion criteria: Prints 1 to 10", prompt)
        self.assertIn("score >= 75", prompt)

    def test_pass_score_defaults_to_60_and_is_bounded(self):
        from django.core.exceptions import ValidationError

        self.assertEqual(self.basics.pass_score, 60)
        self.basics.pass_score = 101
        with self.assertRaises(ValidationError):
            self.basics.full_clean()
