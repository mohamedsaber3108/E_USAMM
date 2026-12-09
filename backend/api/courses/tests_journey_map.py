"""P17 T8: GET /courses/<slug>/journey/map/. Flags and lock reasons only, no card bodies."""

from django.db import connection
from django.test import override_settings
from django.test.utils import CaptureQueriesContext
from rest_framework.test import APIClient

from api.courses.models import CardProgress
from api.courses.tests_journey_api import url
from api.courses.tests_journey_service import JourneyServiceBase


@override_settings(JOURNEY_V2_ENABLED=True)
class JourneyMapTests(JourneyServiceBase):
    def setUp(self):
        super().setUp()
        self.client = APIClient()
        self.client.force_authenticate(self.learner)
        self.slug = self.course.slug

    def _map(self):
        return self.client.get(url(self.slug, "map/"))

    def test_locked_lesson_is_shown_locked_with_reason(self):
        data = self._map().json()
        self.assertEqual(data["navigation"], "sequential")
        by_id = {c["id"]: c for c in data["cards"]}
        self.assertEqual(len(by_id), 4)
        self.assertEqual(by_id[self.a1.id]["lesson_status"], "available")
        self.assertIsNone(by_id[self.a1.id]["locked_reason"])
        self.assertEqual(by_id[self.b1.id]["lesson_status"], "locked")
        self.assertEqual(by_id[self.b1.id]["locked_reason"], "previous_lesson_incomplete")

    def test_explored_and_completed_flags(self):
        self.done(self.a1)
        CardProgress.objects.create(enrollment=self.enrollment, card=self.a2, is_revealed=True, attempts=1)
        by_id = {c["id"]: c for c in self._map().json()["cards"]}
        self.assertEqual((by_id[self.a1.id]["completed"], by_id[self.a1.id]["explored"]), (True, False))
        self.assertEqual((by_id[self.a2.id]["completed"], by_id[self.a2.id]["explored"]), (False, True))
        self.assertEqual((by_id[self.b1.id]["completed"], by_id[self.b1.id]["explored"]), (False, False))

    def test_no_body_or_answer_text_in_payload(self):
        body = self._map().content.decode()
        self.assertNotIn("correctAnswer", body)
        self.assertNotIn('"content"', body)
        self.assertNotIn('"details"', body)

    def test_not_enrolled_is_403(self):
        self.enrollment.delete()
        self.assertEqual(self._map().status_code, 403)

    def test_anonymous_is_401_and_flag_off_is_404(self):
        self.assertIn(APIClient().get(url(self.slug, "map/")).status_code, (401, 403))
        with override_settings(JOURNEY_V2_ENABLED=False):
            self.assertEqual(self._map().status_code, 404)

    def test_query_count_does_not_grow_with_cards(self):
        def count():
            with CaptureQueriesContext(connection) as ctx:
                self.assertEqual(self._map().status_code, 200)
            return len(ctx.captured_queries)

        before = count()
        for i in range(5):
            self.card(f"x{i}", self.l2, 10 + i)
        self.assertEqual(count(), before)
