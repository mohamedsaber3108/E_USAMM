"""EDU-SEC-15 follow-up: the admin health view never returns exception text."""

from unittest import mock

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase
from rest_framework.test import APIRequestFactory, force_authenticate

from api.admin_ai.views_ops import AdminSystemHealthView

User = get_user_model()
SECRET = "db.internal.example:5432 user=eusam password=not-a-real-secret"


class HealthViewHidesErrorText(TestCase):
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)
        self.staff = User.objects.create_user(email="h@t.com", password="pw12345!", is_staff=True)

    def _get(self):
        request = APIRequestFactory().get("/api/v1/admin/health/")
        force_authenticate(request, user=self.staff)
        return AdminSystemHealthView.as_view()(request)

    def _assert_hidden(self, response, key, detail):
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data[key], {"status": "error", "detail": detail})
        self.assertNotIn("not-a-real-secret", str(response.data))

    def test_database_error_text_stays_in_the_log(self):
        with mock.patch("api.admin_ai.views_ops.connection.ensure_connection", side_effect=Exception(SECRET)), \
                self.assertLogs("api.admin_ai.views_ops", level="WARNING") as logs:
            response = self._get()
        self._assert_hidden(response, "database", "database unavailable")
        self.assertEqual(response.data["status"], "unhealthy")
        self.assertIn("not-a-real-secret", "\n".join(logs.output))

    def test_cache_error_text_is_hidden(self):
        real_set = cache.set

        def failing_set(key, *args, **kwargs):
            if key == "admin_health_check":
                raise Exception(SECRET)
            return real_set(key, *args, **kwargs)

        with mock.patch("api.admin_ai.views_ops.cache.set", side_effect=failing_set), \
                self.assertLogs("api.admin_ai.views_ops", level="WARNING"):
            response = self._get()
        self._assert_hidden(response, "cache", "cache unavailable")

    def test_ai_probe_error_text_is_hidden(self):
        with mock.patch("services.ai_probe.get_last_probe", side_effect=Exception(SECRET)), \
                self.assertLogs("api.admin_ai.views_ops", level="WARNING"):
            response = self._get()
        self._assert_hidden(response, "ai_probe", "AI probe status unavailable")

    def test_queue_error_text_is_hidden(self):
        with mock.patch("django_rq.get_queue", side_effect=Exception(SECRET)), \
                self.assertLogs("api.admin_ai.views_ops", level="WARNING"):
            response = self._get()
        self._assert_hidden(response, "queue", "queue unavailable")
