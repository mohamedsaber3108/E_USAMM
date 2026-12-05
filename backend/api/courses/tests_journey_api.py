"""P01 task 9: journey API statuses and the legacy-route regression."""

from django.test import override_settings
from rest_framework.test import APIClient

from api.courses.models import CardAttempt, CardProgress, LessonProgress
from api.courses.tests_journey_service import JourneyServiceBase, User


def url(slug, tail):
    return f"/api/v1/courses/{slug}/journey/{tail}"


@override_settings(JOURNEY_V2_ENABLED=True)
class JourneyApiTests(JourneyServiceBase):
    def setUp(self):
        super().setUp()
        self.client = APIClient()
        self.client.force_authenticate(self.learner)
        self.slug = self.course.slug

    def attempt(self, card, body=None, client=None):
        return (client or self.client).post(
            url(self.slug, f"card/{card.id}/attempt/"), body or {"answer": 1}, format="json"
        )

    def test_anonymous_is_401(self):
        r = APIClient().get(url(self.slug, "outline/"))
        self.assertEqual(r.status_code, 401)

    def test_not_enrolled_is_403_on_every_endpoint(self):
        other = User.objects.create_user(email="o@t.com", password="Str0ng-Test-Pass!42")
        c = APIClient()
        c.force_authenticate(other)
        self.assertEqual(c.get(url(self.slug, "outline/")).status_code, 403)
        self.assertEqual(c.get(url(self.slug, "next/")).status_code, 403)
        self.assertEqual(self.attempt(self.a1, client=c).status_code, 403)
        self.assertEqual(CardAttempt.objects.count(), 0)

    def test_v1_course_is_404(self):
        self.course.structure_version = 1
        self.course.save()
        self.assertEqual(self.client.get(url(self.slug, "outline/")).status_code, 404)
        self.assertEqual(self.client.get(url(self.slug, "next/")).status_code, 404)
        self.assertEqual(self.attempt(self.a1).status_code, 404)

    def test_unknown_course_is_404(self):
        self.assertEqual(self.client.get(url("nope", "outline/")).status_code, 404)

    def test_flag_off_is_404_for_users_and_401_for_anonymous(self):
        with override_settings(JOURNEY_V2_ENABLED=False):
            self.assertEqual(self.client.get(url(self.slug, "outline/")).status_code, 404)
            self.assertEqual(APIClient().get(url(self.slug, "outline/")).status_code, 401)
            self.assertEqual(self.attempt(self.a1).status_code, 404)

    def test_outline_and_next_are_get_only(self):
        for part in ("outline/", "next/"):
            self.assertEqual(self.client.post(url(self.slug, part), {}, format="json").status_code, 405)
            self.assertEqual(APIClient().post(url(self.slug, part), {}, format="json").status_code, 401)

    def test_outline_and_next(self):
        r = self.client.get(url(self.slug, "outline/"))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["next_card_id"], self.a1.id)
        self.assertEqual(r.json()["modules"][0]["lessons"][1]["status"], "locked")
        r = self.client.get(url(self.slug, "next/"))
        self.assertEqual((r.status_code, r.json()["card"]["id"]), (200, self.a1.id))

    def test_lesson_less_card_attempt_is_200_not_404(self):
        orphan = self.card("orphan", None, 9)
        self.assertEqual(self.attempt(orphan).status_code, 200)

    def test_locked_card_is_423_and_records_nothing(self):
        r = self.attempt(self.b1)
        self.assertEqual(r.status_code, 423)
        self.assertEqual(r.json()["code"], "lesson_locked")
        self.assertEqual(r.json()["reason"], "previous_lesson_incomplete")
        self.assertEqual(CardAttempt.objects.count(), 0)

    def test_attempt_records_and_recomputes_then_unlocks(self):
        r = self.attempt(self.a1, {})
        self.assertEqual(r.status_code, 200)
        r = self.attempt(self.a2, {"answer": 1, "time_spent_sec": 12})
        body = r.json()
        self.assertEqual((r.status_code, body["is_correct"], body["lesson"]["status"]), (200, True, "mastered"))
        self.assertEqual(body["next_card_id"], self.b1.id)
        self.assertEqual(CardAttempt.objects.filter(card=self.a2).count(), 1)
        cp = CardProgress.objects.get(card=self.a2)
        self.assertEqual((cp.attempts, cp.time_spent_sec, cp.first_attempt_correct), (1, 12, True))
        self.assertEqual(LessonProgress.objects.get(lesson=self.l1).status, "mastered")
        self.assertEqual(self.attempt(self.b1, {}).status_code, 200)  # lesson 2 now open
        self.enrollment.refresh_from_db()
        self.assertGreater(self.enrollment.cards_revealed, 0)

    def test_wrong_then_right_retry_keeps_history(self):
        self.attempt(self.a1, {})
        self.assertFalse(self.attempt(self.a2, {"answer": 0}).json()["is_correct"])
        self.assertTrue(self.attempt(self.a2, {"answer": 1}).json()["is_correct"])
        cp = CardProgress.objects.get(card=self.a2)
        self.assertEqual((cp.attempts, cp.first_attempt_correct, cp.is_correct), (2, False, True))
        self.assertEqual(CardAttempt.objects.filter(card=self.a2).count(), 2)

    def test_oversized_answer_is_400(self):
        r = self.attempt(self.a1, {"answer": "x" * (16 * 1024 + 1)})
        self.assertEqual(r.status_code, 400)
        self.assertEqual(CardAttempt.objects.count(), 0)

    def test_non_dict_body_is_400(self):
        for body in ("[1, 2]", '"text"', "5"):
            r = self.client.post(
                url(self.slug, f"card/{self.a1.id}/attempt/"), body, content_type="application/json"
            )
            self.assertEqual(r.status_code, 400, body)
        self.assertEqual(CardAttempt.objects.count(), 0)

    def test_body_over_cap_is_413_before_parsing(self):
        r = self.client.post(
            url(self.slug, f"card/{self.a1.id}/attempt/"),
            {"answer": "x" * (30 * 1024)}, format="json",
        )
        self.assertEqual(r.status_code, 413)
        self.assertEqual(CardAttempt.objects.count(), 0)

    def test_deeply_nested_answer_is_400_not_500(self):
        from unittest import mock
        from rest_framework.test import APIRequestFactory, force_authenticate
        from api.courses.views_journey import JourneyAttemptView
        depth = 5000  # parser stack overflows (the test client's middleware would too, so call the view)
        body = '{"answer": ' + "[" * depth + "]" * depth + "}"
        req = APIRequestFactory().post(
            url(self.slug, f"card/{self.a1.id}/attempt/"), body, content_type="application/json"
        )
        force_authenticate(req, self.learner)
        view = JourneyAttemptView.as_view()
        self.assertEqual(view(req, slug=self.slug, card_id=self.a1.id).status_code, 400)
        # json.dumps overflow on an answer the parser accepted
        with mock.patch("api.courses.views_journey.json") as fake:
            fake.dumps.side_effect = RecursionError
            self.assertEqual(self.attempt(self.a1).status_code, 400)
        self.assertEqual(CardAttempt.objects.count(), 0)

    def test_attempt_is_throttled_per_user(self):
        from django.core.cache import cache
        from unittest import mock
        from api.core.throttles import JourneyAttemptThrottle
        cache.clear()
        rates = {**JourneyAttemptThrottle.THROTTLE_RATES, "journey_attempt": "3/min"}
        with mock.patch.object(JourneyAttemptThrottle, "THROTTLE_RATES", rates):
            codes = [self.attempt(self.a1).status_code for _ in range(4)]
        cache.clear()
        self.assertEqual(codes, [200, 200, 200, 429])

    def test_inactive_lesson_card_is_404(self):
        self.l1.active = False
        self.l1.save()
        self.assertEqual(self.attempt(self.a1).status_code, 404)
        self.assertEqual(CardAttempt.objects.count(), 0)

    def test_inactive_module_card_is_404(self):
        self.module.active = False
        self.module.save()
        self.assertEqual(self.attempt(self.b1).status_code, 404)

    def test_two_attempts_in_a_row_keep_counts_right(self):
        self.assertEqual(self.attempt(self.a1, {"time_spent_sec": 5}).status_code, 200)
        r = self.attempt(self.a1, {"time_spent_sec": 7})
        self.assertEqual((r.status_code, r.json()["attempts"]), (200, 2))
        cp = CardProgress.objects.get(card=self.a1)
        self.assertEqual((cp.attempts, cp.time_spent_sec), (2, 12))
        self.assertEqual(CardAttempt.objects.filter(card=self.a1).count(), 2)
        self.assertEqual(CardProgress.objects.filter(card=self.a1).count(), 1)
        self.assertEqual(LessonProgress.objects.filter(lesson=self.l1).count(), 1)

    def test_progress_rows_are_unique_per_enrollment(self):
        from django.db import IntegrityError, transaction
        from api.courses.models import ModuleProgress
        self.attempt(self.a1)
        with self.assertRaises(IntegrityError), transaction.atomic():
            LessonProgress.objects.create(enrollment=self.enrollment, lesson=self.l1)
        with self.assertRaises(IntegrityError), transaction.atomic():
            ModuleProgress.objects.create(enrollment=self.enrollment, module=self.module)

    def test_outline_query_count_does_not_grow_with_lessons(self):
        from django.db import connection
        from django.test.utils import CaptureQueriesContext
        from api.courses.models import Lesson

        def count():
            with CaptureQueriesContext(connection) as ctx:
                self.assertEqual(self.client.get(url(self.slug, "outline/")).status_code, 200)
            # Count only the app's own SELECTs. The silk profiler middleware adds
            # its own inserts, updates, EXPLAINs and an occasional cleanup query.
            return len([
                q for q in ctx.captured_queries
                if q["sql"].startswith("SELECT") and "silk_" not in q["sql"]
            ])

        two = count()
        for i in range(3, 6):
            lesson = Lesson.objects.create(module=self.module, title=f"L{i}", position=i)
            self.card(f"x{i}", lesson, 10 + i)
        self.assertEqual(Lesson.objects.filter(module=self.module).count(), 5)
        self.assertEqual(count(), two)

    def test_v1_guided_lock_still_blocks(self):
        self.course.structure_version = 1
        self.course.learning_mode = "guided"
        self.course.save()
        for action in ("reveal", "complete"):
            r = self.client.post(f"/api/v1/cards/{self.b2.id}/{action}/", {"user_answer": "x"}, format="json")
            self.assertEqual(r.status_code, 403, action)
            self.assertEqual(r.json()["code"], "card_locked")

    def test_answer_at_limit_is_accepted(self):
        r = self.attempt(self.a1, {"answer": "x" * 1000})
        self.assertEqual(r.status_code, 200)

    def test_bad_quiz_answer_and_bad_numbers_are_400(self):
        self.attempt(self.a1, {})
        self.assertEqual(self.attempt(self.a2, {"answer": 9}).status_code, 400)
        self.assertEqual(self.attempt(self.a1, {"time_spent_sec": -1}).status_code, 400)

    def test_card_of_other_course_is_404(self):
        from api.courses.models import Card, Course
        other = Course.objects.create(
            title="O", slug="o", description="d", category=self.course.category, difficulty="beginner",
            duration_hours=1, instructor=self.teacher, status="published",
        )
        c = Card.objects.create(course=other, card_id="z", card_type="knowledge", title="z", content="c")
        self.assertEqual(self.attempt(c).status_code, 404)

    def full_mcq(self):
        self.a2.variant = "mcq"
        self.a2.details = {
            "options": ["A", "B", "C"], "correctAnswer": 1, "explanation": "because",
            "wrongAnswerExplanations": ["A is off", "C is off"],
        }
        self.a2.save()
        self.attempt(self.a1, {})

    def test_graded_correct_and_wrong_mcq(self):
        self.full_mcq()
        wrong = self.attempt(self.a2, {"answer": 0}).json()
        self.assertEqual((wrong["is_correct"], wrong["score"]), (False, 0.0))
        self.assertEqual(wrong["per_option_feedback"][0], {"option": 0, "selected": True, "feedback": "A is off"})
        self.assertIsNone(wrong["per_option_feedback"][1]["feedback"])
        self.assertEqual(wrong["next_step"]["type"], "retry")
        right = self.attempt(self.a2, {"answer": 1}).json()
        self.assertEqual((right["is_correct"], right["score"], right["feedback"]), (True, 1.0, "because"))
        self.assertEqual(right["next_step"]["type"], "continue")

    def test_explanation_and_arabic_texts_in_attempt_not_in_card_read(self):
        from services.card_public import public_card
        self.full_mcq()
        self.a2.details_ar = {
            "options": ["أ", "ب", "ج"], "correctAnswer": 1, "explanation": "لأن",
            "wrongAnswerExplanations": ["أ خطأ", "ج خطأ"],
        }
        self.a2.save()
        body = self.attempt(self.a2, {"answer": 0}).json()
        self.assertEqual(body["explanation"], "because")
        self.assertEqual(body["explanation_ar"], "لأن")
        self.assertEqual(body["per_option_feedback_ar"][0]["feedback"], "أ خطأ")
        pub = public_card(self.a2)
        for key in ("per_option_feedback", "per_option_feedback_ar", "explanation_ar", "next_step"):
            self.assertNotIn(key, pub)
        self.assertNotIn("أ خطأ", str(pub))
        no_ar = self.attempt(self.a1, {}).json()
        self.assertIsNone(no_ar["explanation_ar"])

    def test_arabic_is_null_without_details_ar(self):
        self.full_mcq()
        body = self.attempt(self.a2, {"answer": 1}).json()
        self.assertEqual((body["explanation"], body["explanation_ar"], body["per_option_feedback_ar"]),
                         ("because", None, None))

    def test_client_sent_correctness_is_ignored(self):
        self.full_mcq()
        r = self.attempt(self.a2, {"answer": 0, "correct": True, "is_correct": True, "score": 1})
        self.assertEqual((r.json()["is_correct"], r.json()["score"]), (False, 0.0))
        self.assertFalse(CardAttempt.objects.get(card=self.a2).is_correct)

    def test_old_keys_stay_and_result_is_stored(self):
        self.full_mcq()
        body = self.attempt(self.a2, {"answer": 1}).json()
        for key in ("card_id", "is_correct", "score", "feedback", "attempts", "lesson", "next_card_id"):
            self.assertIn(key, body)
        stored = CardAttempt.objects.get(card=self.a2).result
        self.assertEqual((stored["correct"], stored["score"]), (True, 1.0))
        self.assertEqual(stored["per_option_feedback"], body["per_option_feedback"])

    def test_ungraded_card_has_null_new_keys_and_no_result(self):
        body = self.attempt(self.a1, {}).json()
        self.assertEqual((body["per_option_feedback"], body["next_step"]), (None, None))
        self.assertIsNone(CardAttempt.objects.get(card=self.a1).result)

    def test_other_variant_answer_shape_and_bad_shape(self):
        self.a2.variant = "order_steps"
        self.a2.details = {"items": [{"id": "x", "text": "X"}, {"id": "y", "text": "Y"}], "correctOrder": ["x", "y"]}
        self.a2.save()
        self.attempt(self.a1, {})
        ok = self.attempt(self.a2, {"answer": ["x", "y"]})
        self.assertEqual((ok.status_code, ok.json()["is_correct"]), (200, True))
        self.assertEqual(self.attempt(self.a2, {"answer": ["x"]}).status_code, 400)

    def test_broken_details_ar_keeps_200_and_nulls_arabic(self):
        self.full_mcq()
        self.a2.details_ar = {"options": "x"}
        self.a2.save()
        r = self.attempt(self.a2, {"answer": 1})
        self.assertEqual(r.status_code, 200)
        body = r.json()
        self.assertTrue(body["is_correct"])
        self.assertEqual((body["explanation_ar"], body["per_option_feedback_ar"]), (None, None))

    def test_unexpected_grade_error_is_400_and_records_nothing(self):
        from unittest import mock
        self.full_mcq()
        before = CardAttempt.objects.count()
        with mock.patch("services.card_grading.grade", side_effect=KeyError("boom")):
            r = self.attempt(self.a2, {"answer": 1})
        self.assertEqual(r.status_code, 400)
        self.assertEqual(CardAttempt.objects.count(), before)
        self.assertFalse(CardProgress.objects.filter(card=self.a2).exists())

    def test_legacy_mcq_with_only_correct_answer_still_grades(self):
        self.attempt(self.a1, {})
        r = self.attempt(self.a2, {"answer": 1})
        self.assertEqual((r.status_code, r.json()["is_correct"]), (200, True))
        self.assertIsNone(r.json()["next_step"])
        self.assertFalse(self.attempt(self.a2, {"answer": 0}).json()["is_correct"])

    def test_invalid_details_on_non_mcq_is_400_and_records_nothing(self):
        self.a2.variant = "order_steps"
        self.a2.details = {"correctAnswer": 1}
        self.a2.save()
        self.attempt(self.a1, {})
        r = self.attempt(self.a2, {"answer": 1})
        self.assertEqual(r.status_code, 400)
        self.assertFalse(CardAttempt.objects.filter(card=self.a2).exists())

    def fill_blank_card(self, answers):
        self.a2.variant = "fill_blank"
        self.a2.details = {"template": "Pay {{b1}}", "answers": answers}
        self.a2.save()
        self.attempt(self.a1, {})

    def test_empty_fill_blank_answer_is_400_and_records_nothing(self):
        self.fill_blank_card({"b1": ["cash"]})
        for empty in ("", "   ", "\u0640"):
            r = self.attempt(self.a2, {"answer": {"b1": empty}})
            self.assertEqual(r.status_code, 400)
        self.assertFalse(CardAttempt.objects.filter(card=self.a2).exists())

    def test_old_english_fill_blank_still_grades_after_digit_normalisation(self):
        self.fill_blank_card({"b1": ["Plan 9", "cash"]})
        ok = self.attempt(self.a2, {"answer": {"b1": "  PLAN \u0669 "}})
        self.assertEqual((ok.status_code, ok.json()["is_correct"]), (200, True))
        bad = self.attempt(self.a2, {"answer": {"b1": "card"}})
        self.assertEqual((bad.status_code, bad.json()["is_correct"]), (200, False))

    def test_existing_card_reveal_route_still_works(self):
        r = self.client.post(f"/api/v1/cards/{self.a1.id}/reveal/")
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.json()["is_revealed"])
