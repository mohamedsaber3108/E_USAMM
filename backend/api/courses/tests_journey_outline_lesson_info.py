"""P01-S2-T01: the outline carries lesson time, summary and objectives for the start and end screens."""

from django.db import connection
from django.test import override_settings
from django.test.utils import CaptureQueriesContext
from rest_framework.test import APIClient

from api.courses.models import LearningObjective
from api.courses.tests_journey_api import url
from api.courses.tests_journey_service import JourneyServiceBase


@override_settings(JOURNEY_V2_ENABLED=True)
class OutlineLessonInfoTests(JourneyServiceBase):
    def setUp(self):
        super().setUp()
        self.client = APIClient()
        self.client.force_authenticate(self.learner)
        self.slug = self.course.slug

    def _outline(self):
        return self.client.get(url(self.slug, "outline/"))

    def test_flag_on_returns_lesson_info(self):
        self.l1.estimated_min = 7
        self.l1.summary = "Takeaway"
        self.l1.summary_ar = "خلاصة"
        self.l1.save()
        second = LearningObjective.objects.create(course=self.course, text="B", bloom_level="apply", order=2)
        first = LearningObjective.objects.create(course=self.course, text="A", text_ar="ا", bloom_level="remember", order=1)
        self.l1.objectives.add(second, first)
        lesson = self._outline().json()["modules"][0]["lessons"][0]
        self.assertEqual((lesson["estimated_min"], lesson["summary"], lesson["summary_ar"]), (7, "Takeaway", "خلاصة"))
        self.assertEqual(
            lesson["objectives"],
            [
                {"text": "A", "text_ar": "ا", "bloom_level": "remember"},
                {"text": "B", "text_ar": "", "bloom_level": "apply"},
            ],
        )

    def test_flag_off_is_404(self):
        with override_settings(JOURNEY_V2_ENABLED=False):
            self.assertEqual(self._outline().status_code, 404)

    def test_objectives_add_no_query_per_lesson(self):
        def count():
            with CaptureQueriesContext(connection) as ctx:
                self.assertEqual(self._outline().status_code, 200)
            return len([q for q in ctx.captured_queries if q["sql"].startswith("SELECT") and "silk_" not in q["sql"]])

        before = count()
        obj = LearningObjective.objects.create(course=self.course, text="X")
        self.l1.objectives.add(obj)
        self.l2.objectives.add(obj)
        self.assertEqual(count(), before)
