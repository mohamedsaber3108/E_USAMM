"""P01 slice 1: structure_version and the journey flag. Legacy flows must not change."""

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from api.courses.journey_flag import journey_enabled
from api.courses.models import Card, Course, CourseCategory, CourseEnrollment, Domain

User = get_user_model()
PASSWORD = "Str0ng-Test-Pass!42"


class JourneyFoundationTests(TestCase):
    def setUp(self):
        domain = Domain.objects.create(name="Tech", slug="tech", icon="x")
        cat = CourseCategory.objects.create(name="Prog", slug="prog", domain=domain)
        self.teacher = User.objects.create_user(email="t@t.com", password=PASSWORD)
        self.course = Course.objects.create(
            title="Legacy", slug="legacy", description="d", category=cat, difficulty="beginner",
            duration_hours=1, instructor=self.teacher, status="published",
        )
        self.card = Card.objects.create(course=self.course, card_id="k1", card_type="knowledge",
                                        title="C1", content="c", order=1)

    def test_new_course_is_legacy_structure(self):
        self.assertEqual(self.course.structure_version, 1)

    def test_flag_off_by_default(self):
        self.course.structure_version = 2
        self.assertFalse(journey_enabled(self.course))

    @override_settings(JOURNEY_V2_ENABLED=True)
    def test_flag_on_needs_version_2(self):
        self.assertFalse(journey_enabled(self.course))
        self.course.structure_version = 2
        self.assertTrue(journey_enabled(self.course))

    @override_settings(JOURNEY_V2_ENABLED=True)
    def test_legacy_reveal_and_complete_unchanged(self):
        learner = User.objects.create_user(email="l@t.com", password=PASSWORD)
        CourseEnrollment.objects.create(user=learner, course=self.course)
        client = APIClient()
        client.force_authenticate(learner)
        self.assertEqual(client.post(f"/api/v1/cards/{self.card.id}/reveal/").status_code, 200)
        r = client.post(f"/api/v1/cards/{self.card.id}/complete/", {"user_answer": "x"}, format="json")
        self.assertEqual(r.status_code, 200)
