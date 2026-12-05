"""P09a: /admin/health/ shape and access. The page reads this shape."""

from unittest import mock

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase
from rest_framework.test import APIRequestFactory, force_authenticate

from api.admin_ai.views_ops import AdminSystemHealthView

User = get_user_model()


class HealthViewShape(TestCase):
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)
        self.staff = User.objects.create_user(email="s@t.com", password="pw12345!", is_staff=True)
        self.learner = User.objects.create_user(email="l@t.com", password="pw12345!")

    def _get(self, user):
        request = APIRequestFactory().get("/api/v1/admin/health/")
        if user:
            force_authenticate(request, user=user)
        return AdminSystemHealthView.as_view()(request)

    def test_staff_gets_every_check(self):
        response = self._get(self.staff)
        self.assertEqual(response.status_code, 200)
        for key in ("status", "timestamp", "database", "cache", "queue", "ai_probe"):
            self.assertIn(key, response.data)
        for key in ("database", "cache", "queue", "ai_probe"):
            self.assertIn("status", response.data[key])

    def test_non_staff_gets_403(self):
        self.assertEqual(self._get(self.learner).status_code, 403)

    def test_anonymous_is_refused(self):
        self.assertIn(self._get(None).status_code, (401, 403))

    def test_redis_down_is_a_failed_check_not_a_500(self):
        real_set = cache.set

        def failing_set(key, *args, **kwargs):
            if key == "admin_health_check":
                raise Exception("redis down")
            return real_set(key, *args, **kwargs)

        with mock.patch("django_rq.get_queue", side_effect=Exception("redis down")), \
                mock.patch("api.admin_ai.views_ops.cache.set", side_effect=failing_set), \
                self.assertLogs("api.admin_ai.views_ops", level="WARNING"):
            response = self._get(self.staff)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["queue"]["status"], "error")
        self.assertEqual(response.data["cache"]["status"], "error")
        self.assertEqual(response.data["status"], "degraded")
