"""FE-23: GET /enrollments/my-courses/?order=recent lists the course opened last first."""

from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from api.courses.models import Course, CourseCategory, CourseEnrollment, Domain

User = get_user_model()


class MyEnrollmentsRecentOrder(TestCase):
    def setUp(self):
        domain = Domain.objects.create(name="Tech", slug="tech", icon="x")
        cat = CourseCategory.objects.create(name="Prog", slug="prog", domain=domain)
        teacher = User.objects.create_user(email="t@t.com", password="Str0ng-Test-Pass!42")
        self.user = User.objects.create_user(email="l@t.com", password="Str0ng-Test-Pass!42")
        now = timezone.now()
        self.ids = []
        for i, opened in enumerate([now - timedelta(days=3), now - timedelta(days=10), now - timedelta(hours=1)]):
            c = Course.objects.create(title=f"C{i}", slug=f"c{i}", description="d", category=cat,
                                      difficulty="beginner", duration_hours=1, instructor=teacher, status="published")
            e = CourseEnrollment.objects.create(user=self.user, course=c)
            CourseEnrollment.objects.filter(pk=e.pk).update(last_accessed_at=opened)
            self.ids.append(e.pk)
        self.client = APIClient()
        self.client.force_authenticate(self.user)

    def _ids(self, **params):
        r = self.client.get("/api/v1/enrollments/my-courses/", params)
        self.assertEqual(r.status_code, 200, r.content)
        data = r.json()
        rows = data["results"] if isinstance(data, dict) else data
        return [row["id"] for row in rows]

    def test_recent_puts_the_last_opened_first(self):
        self.assertEqual(self._ids(order="recent"), [self.ids[2], self.ids[0], self.ids[1]])

    def test_without_the_param_all_rows_still_come_back(self):
        self.assertEqual(sorted(self._ids()), sorted(self.ids))
