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

    def test_health_answers_200_many_times_from_one_address(self):
        client = APIClient(REMOTE_ADDR="127.0.0.1")
        self.assertEqual({client.get("/api/v1/health/").status_code for _ in range(120)}, {200})


@unittest.skipUnless(COMPOSE.exists(), "docker-compose.yml is outside the backend image")
class ComposeCommands(unittest.TestCase):
    def setUp(self):
        import yaml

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
