"""Guided mode and the assessment flow: Start, Submit, Results (smoke + gate)."""

from api.courses.models import (
    AssessmentAttempt,
    AssessmentQuestion,
    CardProgress,
    CourseAssessment,
    CourseEnrollment,
)
from api.courses.tests_guided_mode import GuidedModeTests


class GuidedAssessmentFlow(GuidedModeTests):
    def setUp(self):
        super().setUp()
        afields = {f.name for f in CourseAssessment._meta.get_fields()}
        self.assessment = CourseAssessment.objects.create(**{k: v for k, v in {
            "course": self.course, "is_active": True, "passing_score": 50, "max_attempts": 3,
            "time_limit_minutes": 0, "question_count": 1}.items() if k in afields})
        qfields = {f.name for f in AssessmentQuestion._meta.get_fields()}
        self.q = AssessmentQuestion.objects.create(**{k: v for k, v in {
            "assessment": self.assessment, "question_text": "What is 2+2?", "question_type": "multiple_choice",
            "options": [{"text": "3"}, {"text": "4"}], "correct_answer": 1, "is_active": True, "order": 1,
            "points": 1}.items() if k in qfields})
        self.base = f"/api/v1/courses/{self.course.slug}/assessment/"
        self.enrollment = CourseEnrollment.objects.get(user=self.learner, course=self.course)

    def reveal_all_without_completing(self):
        # knowledge cards count as done for progress_percentage when only revealed
        for card in self.cards:
            CardProgress.objects.update_or_create(enrollment=self.enrollment, card=card, defaults={"is_revealed": True})
        self.enrollment.update_progress()
        self.enrollment.refresh_from_db()
        self.assertEqual(float(self.enrollment.progress_percentage), 100.0)

    def test_start_is_refused_in_guided_mode_until_every_card_is_completed(self):
        self.reveal_all_without_completing()  # progress says 100%, but the cards are not completed
        r = self.client.post(self.base + "start/")
        self.assertEqual(r.status_code, 403, r.content)
        self.assertEqual(r.json()["code"], "cards_first")
        self.assertFalse(AssessmentAttempt.objects.filter(user=self.learner).exists())

    def test_submit_cannot_skip_the_gate_without_a_started_attempt(self):
        r = self.client.post(self.base + "submit/", {"attempt_id": 999999, "answers": {}}, format="json")
        self.assertEqual(r.status_code, 404)

    def test_start_submit_results_smoke_after_all_cards(self):
        for card in self.cards:
            self.assertEqual(self.complete(card).status_code, 200)
        start = self.client.post(self.base + "start/")
        self.assertIn(start.status_code, (200, 201), start.content)
        attempt_id = start.json().get("attempt_id") or start.json().get("id")
        self.assertTrue(attempt_id, start.content)
        submit = self.client.post(self.base + "submit/", {"attempt_id": attempt_id, "answers": {str(self.q.id): 1}}, format="json")
        self.assertEqual(submit.status_code, 200, submit.content)
        results = self.client.get(self.base + "results/")
        self.assertEqual(results.status_code, 200, results.content)

    def test_browse_mode_start_keeps_the_old_progress_rule(self):
        from api.courses.models import Course
        Course.objects.filter(pk=self.course.pk).update(learning_mode="browse")
        self.reveal_all_without_completing()
        start = self.client.post(self.base + "start/")
        self.assertIn(start.status_code, (200, 201), start.content)
