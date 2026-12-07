"""P17 T7: beat complete endpoint and the attempt gate."""

from django.test import override_settings
from rest_framework.test import APIClient

from api.courses.models import CardBeatProgress, CardExperience, CardProgress, CourseEnrollment
from api.courses.tests_journey_service import JourneyServiceBase, User
from services.tests.test_scene_spec import make_spec


@override_settings(JOURNEY_V2_ENABLED=True, EXPERIENCE_ENGINE_ENABLED=True)
class BeatCompleteTests(JourneyServiceBase):
    def setUp(self):
        super().setUp()
        self.client = APIClient()
        self.client.force_authenticate(self.learner)
        self.exp = CardExperience.objects.create(card=self.a1, spec=make_spec(n_beats=3), status="published")

    def beat_url(self, card=None, i=0):
        card = card or self.a1
        return f"/api/v1/courses/{self.course.slug}/journey/card/{card.id}/beats/{i}/complete/"

    def attempt_url(self, card=None):
        card = card or self.a1
        return f"/api/v1/courses/{self.course.slug}/journey/card/{card.id}/attempt/"

    def test_anonymous_gets_401(self):
        self.assertEqual(APIClient().post(self.beat_url(), {}, format="json").status_code, 401)

    def test_flag_off_is_404_even_for_a_learner(self):
        with override_settings(EXPERIENCE_ENGINE_ENABLED=False):
            self.assertEqual(self.client.post(self.beat_url(), {}, format="json").status_code, 404)

    def test_journey_flag_off_is_404(self):
        with override_settings(JOURNEY_V2_ENABLED=False):
            self.assertEqual(self.client.post(self.beat_url(), {}, format="json").status_code, 404)

    def test_not_enrolled_is_403(self):
        other = User.objects.create_user(email="o@t.com", password="Str0ng-Test-Pass!42")
        client = APIClient()
        client.force_authenticate(other)
        self.assertEqual(client.post(self.beat_url(), {}, format="json").status_code, 403)

    def test_locked_lesson_is_423(self):
        CardExperience.objects.create(card=self.b1, spec=make_spec(), status="published")
        r = self.client.post(self.beat_url(self.b1), {}, format="json")
        self.assertEqual(r.status_code, 423)

    def test_card_without_published_scene_is_404(self):
        self.assertEqual(self.client.post(self.beat_url(self.a2), {}, format="json").status_code, 404)
        self.exp.status = "draft"
        self.exp.save()
        self.assertEqual(self.client.post(self.beat_url(), {}, format="json").status_code, 404)

    def test_index_out_of_range_is_400(self):
        for i in (3, 99):
            self.assertEqual(self.client.post(self.beat_url(i=i), {}, format="json").status_code, 400)
        self.assertEqual(CardBeatProgress.objects.count(), 0)

    def test_complete_is_idempotent_and_keeps_the_first_row(self):
        r1 = self.client.post(self.beat_url(i=1), {"interactions": {"replays": 1}}, format="json")
        r2 = self.client.post(self.beat_url(i=1), {"interactions": {"replays": 9}}, format="json")
        self.assertEqual((r1.status_code, r2.status_code), (200, 200))
        self.assertEqual(r2.json()["completed_beats"], [1])
        self.assertEqual(CardBeatProgress.objects.count(), 1)
        self.assertEqual(CardBeatProgress.objects.get().interactions, {"replays": 1})

    def test_body_rules(self):
        self.assertEqual(self.client.post(self.beat_url(), {"interactions": [1]}, format="json").status_code, 400)
        big = {"interactions": {"k": "x" * 4200}}
        self.assertIn(self.client.post(self.beat_url(), big, format="json").status_code, (400, 413))
        self.assertEqual(CardBeatProgress.objects.count(), 0)
        self.assertEqual(self.client.post(self.beat_url(), {}, format="json").status_code, 200)

    def test_beats_never_complete_the_card(self):
        for i in range(3):
            r = self.client.post(self.beat_url(i=i), {}, format="json")
        self.assertTrue(r.json()["all_beats_done"])
        self.assertFalse(CardProgress.objects.filter(enrollment=self.enrollment, card=self.a1, is_completed=True).exists())

    def test_attempt_before_the_last_beat_is_400(self):
        self.client.post(self.beat_url(i=0), {}, format="json")
        self.client.post(self.beat_url(i=1), {}, format="json")
        r = self.client.post(self.attempt_url(), {"answer": "completed"}, format="json")
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.json()["code"], "beats_incomplete")
        self.assertEqual(CardProgress.objects.filter(card=self.a1, is_completed=True).count(), 0)

    def test_attempt_after_all_beats_works(self):
        for i in range(3):
            self.client.post(self.beat_url(i=i), {}, format="json")
        r = self.client.post(self.attempt_url(), {"answer": "completed"}, format="json")
        self.assertEqual(r.status_code, 200)

    def test_another_learners_beats_do_not_count(self):
        other = User.objects.create_user(email="o2@t.com", password="Str0ng-Test-Pass!42")
        other_enrollment = CourseEnrollment.objects.create(user=other, course=self.course)
        for i in range(3):
            CardBeatProgress.objects.create(enrollment=other_enrollment, card=self.a1, beat_index=i)
        r = self.client.post(self.attempt_url(), {"answer": "completed"}, format="json")
        self.assertEqual(r.status_code, 400)

    def test_cards_without_a_scene_attempt_as_before(self):
        r = self.client.post(self.attempt_url(self.a2), {"answer": 1}, format="json")
        self.assertEqual(r.status_code, 200)

    def test_flag_off_attempt_ignores_the_scene(self):
        with override_settings(EXPERIENCE_ENGINE_ENABLED=False):
            r = self.client.post(self.attempt_url(), {"answer": "completed"}, format="json")
        self.assertEqual(r.status_code, 200)
