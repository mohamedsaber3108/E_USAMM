"""T-29: personal bundles (user set) are visible and enrollable only by their owner."""
from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from .models import Course, CourseBundle, CourseEnrollment, CourseCategory, Domain

User = get_user_model()


class BundlePrivacyTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user(email="owner@example.com", password="pw12345678")
        self.other = User.objects.create_user(email="other@example.com", password="pw12345678")
        domain = Domain.objects.create(name="Technology", slug="technology", icon="x")
        category = CourseCategory.objects.create(name="Programming", slug="programming", domain=domain)
        course = Course.objects.create(
            title="C1", slug="c1", description="d", category=category,
            difficulty="beginner", duration_hours=1, instructor=self.owner,
        )
        self.official = CourseBundle.objects.create(
            title="Official", is_official=True, is_active=True, show_on_landing=True)
        self.personal = CourseBundle.objects.create(
            title="Mine", user=self.owner, is_official=False, is_active=True,
            learning_goal="private goal")
        self.official.courses.add(course)
        self.personal.courses.add(course)

    def detail(self, b):
        return self.client.get(f"/api/v1/bundles/{b.pk}/")

    def enroll(self, b):
        return self.client.post(f"/api/v1/bundles/{b.pk}/enroll/")

    def test_anonymous_gets_404_on_personal_detail(self):
        self.assertEqual(self.detail(self.personal).status_code, 404)

    def test_other_user_gets_404_on_personal_detail_and_enrol(self):
        self.client.force_authenticate(self.other)
        self.assertEqual(self.detail(self.personal).status_code, 404)
        self.assertEqual(self.enroll(self.personal).status_code, 404)

    def test_owner_gets_200_on_detail_and_enrol(self):
        self.client.force_authenticate(self.owner)
        self.assertEqual(self.detail(self.personal).status_code, 200)
        self.assertEqual(self.enroll(self.personal).status_code, 200)

    def test_official_bundle_works_for_everyone(self):
        self.assertEqual(self.detail(self.official).status_code, 200)
        self.client.force_authenticate(self.other)
        self.assertEqual(self.detail(self.official).status_code, 200)
        self.assertEqual(self.enroll(self.official).status_code, 200)

    def test_checkout_of_another_users_personal_bundle_is_404(self):
        from api.payments.models import Order
        self.client.force_authenticate(self.other)
        resp = self.client.post(
            "/api/v1/payments/checkout/",
            {"item_type": "bundle", "item_id": self.personal.pk}, format="json")
        self.assertEqual(resp.status_code, 404)
        self.assertEqual(Order.objects.count(), 0)
        self.assertFalse(CourseEnrollment.objects.filter(user=self.other).exists())

    def test_list_views_never_return_another_users_personal_bundle(self):
        self.client.force_authenticate(self.other)
        for name in ("bundles/", "bundles/landing/", "bundles/my-bundles/"):
            data = self.client.get(f"/api/v1/{name}").json()
            rows = data["results"] if isinstance(data, dict) and "results" in data else data
            self.assertNotIn(self.personal.pk, [r["id"] for r in rows], name)
