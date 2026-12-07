"""P01 T12: pilot_journey command converts twice safely and the journey API then serves the course."""

from io import StringIO

from django.core.management import call_command
from django.test import override_settings
from rest_framework.test import APIClient

from api.courses.models import Card, CardExperience, CardProgress, CourseEnrollment
from api.courses.tests_journey_models import JourneyModelsBase, User

TYPES = ["knowledge", "knowledge", "quiz", "action", "discussion", "power"]


@override_settings(JOURNEY_V2_ENABLED=True)
class PilotJourneyTests(JourneyModelsBase):
    def setUp(self):
        super().setUp()
        for i in range(10):
            Card.objects.create(
                course=self.course, card_id=f"c{i}", card_type=TYPES[i % 6], title=f"T{i}",
                content=f"body {i}", order=i,
            )
        self.learner = User.objects.create_user(email="l@t.com", password="Str0ng-Test-Pass!42")
        self.enrollment = CourseEnrollment.objects.create(user=self.learner, course=self.course)
        CardProgress.objects.create(enrollment=self.enrollment, card=Card.objects.first(), is_completed=True)

    def run_cmd(self, *args):
        out = StringIO()
        call_command("pilot_journey", *args, stdout=out)
        return out.getvalue()

    def test_dry_run_changes_nothing(self):
        out = self.run_cmd("--slugs", "legacy", "nope")
        self.assertIn("legacy: would_convert", out)
        self.assertIn("nope: MISSING", out)
        self.course.refresh_from_db()
        self.assertEqual(self.course.structure_version, 1)

    def test_apply_twice_then_learn_api(self):
        first = self.run_cmd("--slugs", "legacy", "--apply")
        self.assertIn("SUMMARY|legacy|converted|v=2|cards=10|placed=10|published_scenes=0|scenes_visible=no", first)
        second = self.run_cmd("--slugs", "legacy", "--apply")
        self.assertIn("SUMMARY|legacy|already|v=2|cards=10|placed=10", second)
        self.assertEqual(CardProgress.objects.count(), 1)
        self.assertEqual(CourseEnrollment.objects.count(), 1)
        client = APIClient()
        client.force_authenticate(self.learner)
        res = client.get("/api/v1/courses/legacy/journey/outline/")
        self.assertEqual(res.status_code, 200)
        cards = [c for m in res.data["modules"] for lsn in m["lessons"] for c in lsn["cards"]]
        self.assertEqual(len(cards), 10)

    @override_settings(EXPERIENCE_ENGINE_ENABLED=True)
    def test_summary_counts_published_scenes_only_when_flag_on(self):
        card = Card.objects.filter(course=self.course).first()
        CardExperience.objects.create(card=card, spec={}, status=CardExperience.STATUS_PUBLISHED)
        out = self.run_cmd("--slugs", "legacy", "--apply")
        self.assertIn("published_scenes=1|scenes_visible=yes", out)
