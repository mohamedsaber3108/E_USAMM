"""The quiz must end with a real plan made of published courses."""

from unittest import mock

from django.test import TestCase
from rest_framework.test import APIClient

from api.courses.models import Course, CourseCategory, CourseEnrollment
from api.onboarding.models import LearningPath
from api.users.models import User

ANSWERS = {"skill_level": "beginner", "domain_interest": "programming", "goal": "skill_upgrade", "hours_per_week": "7"}


class PathGenerationTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(email="path@example.com", password="Path-pass-1!")
        self.cat = CourseCategory.objects.create(name="Programming", slug="path-programming")
        self.client = APIClient()
        self.client.force_authenticate(self.user)

    def _course(self, slug, **kw):
        base = dict(title=slug, slug=slug, category=self.cat, status="published", difficulty="beginner",
                    duration_hours=7, instructor=self.user)
        return Course.objects.create(**{**base, **kw})

    def _submit(self):
        return self.client.post("/api/v1/onboarding/submit/", {"responses": ANSWERS}, format="json")

    def _titles(self, response):
        return [c["title"] for ph in response.json()["path"]["phases"] for c in ph["courses"]]

    def test_quiz_returns_a_plan_ordered_by_real_enrollments(self):
        self._course("quiet")
        CourseEnrollment.objects.create(user=self.user, course=self._course("popular"))
        response = self._submit()
        self.assertEqual(response.status_code, 201, response.content)
        self.assertEqual(self._titles(response), ["popular", "quiet"])
        self.assertEqual(response.json()["path"]["estimated_weeks"], 2)

    def test_unpublished_and_internal_courses_never_appear(self):
        self._course("draft", status="draft")
        self._course("internal", is_internal=True)
        response = self._submit()
        self.assertEqual(response.status_code, 201)
        self.assertEqual(self._titles(response), [])

    def test_failed_generation_keeps_the_current_plan(self):
        self._course("a")
        self.assertEqual(self._submit().status_code, 201)
        for url, body in (("submit/", {"responses": ANSWERS}), ("path/", {"action": "regenerate"})):
            with mock.patch("api.onboarding.quiz_views.generate_learning_path", side_effect=RuntimeError):
                self.assertEqual(self.client.post(f"/api/v1/onboarding/{url}", body, format="json").status_code, 500)
            self.assertEqual(LearningPath.objects.filter(user=self.user, is_active=True).count(), 1)

    def test_masar_suggestions_return_plain_data(self):
        self._course("a")
        response = self.client.get("/api/v1/ai-coach/suggestions/")
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(response.json()[0]["category"], "Programming")


class SimulationRecommendationTests(TestCase):
    def test_featured_simulation_is_serialised(self):
        from api.simulations.models import SimulationTemplate

        user = User.objects.create_user(email="rec@example.com", password="Rec-pass-1!")
        SimulationTemplate.objects.create(title="Shop", slug="shop", is_active=True, is_featured=True)
        client = APIClient()
        client.force_authenticate(user)
        response = client.get("/api/v1/simulations/recommendations/")
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(response.json()["recommendations"][0]["simulation"]["slug"], "shop")
