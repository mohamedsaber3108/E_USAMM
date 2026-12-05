"""Live findings 2026-12-02: Docker health check got 429; the worker ran outside the uv venv."""

import unittest
from pathlib import Path

from django.core.cache import cache
from django.test import TestCase
from rest_framework.test import APIClient

COMPOSE = Path(__file__).resolve().parents[3] / "docker-compose.yml"


class HealthCheckIsNotThrottled(TestCase):
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)

    def test_the_health_view_has_no_throttle(self):
        from django.urls import resolve

        view = resolve("/api/v1/health/").func
        self.assertEqual(list(view.cls.throttle_classes), [])

    def test_a_cache_error_shows_no_error_text(self):
        from unittest import mock

        with mock.patch("api.core.views.cache.set", side_effect=Exception("redis://:pw-not-real@cache-host:6379/0")), \
                self.assertLogs("api.core.views", level="WARNING"):
            r = APIClient().get("/api/v1/health/")
        self.assertEqual((r.status_code, r.data["cache"], r.data["status"]), (503, "error", "degraded"))
        self.assertNotIn("pw-not-real", str(r.data))

    def test_health_answers_200_many_times_from_one_address(self):
        client = APIClient(REMOTE_ADDR="127.0.0.1")
        self.assertEqual({client.get("/api/v1/health/").status_code for _ in range(120)}, {200})


try:
    import yaml
except ImportError:  # not a runtime dependency
    yaml = None


@unittest.skipUnless(COMPOSE.exists() and yaml, "needs docker-compose.yml (outside the image) and PyYAML")
class ComposeCommands(unittest.TestCase):
    def setUp(self):
        self.services = yaml.safe_load(COMPOSE.read_text())["services"]

    def test_the_worker_runs_inside_the_uv_venv(self):
        command = self.services["worker"]["command"]
        text = command if isinstance(command, str) else " ".join(command)
        self.assertTrue(text.startswith("uv run"), text)
        self.assertIn("manage.py rqworker default", text)

    def test_the_backend_health_check_calls_the_real_health_route(self):
        from django.urls import resolve

        test = self.services["backend"]["healthcheck"]["test"]
        url = next(part for part in test if part.startswith("http"))
        path = "/" + url.split("://", 1)[1].split("/", 1)[1]
        from api.core.views import health_check

        self.assertIs(resolve(path).func, health_check)
