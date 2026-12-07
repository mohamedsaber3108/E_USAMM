"""P12 T7: rq job lock and prune, admin read endpoint, synthetic block in admin health."""
from datetime import timedelta
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIRequestFactory, force_authenticate

from api.admin_ai.views_ops import AdminSystemHealthView
from api.admin_ai.views_synthetic import AdminSyntheticView

from . import tasks
from .models import SyntheticCheckRun

User = get_user_model()


def make_run(name="health", ok=True, age_days=0):
    with mock.patch("django.utils.timezone.now", return_value=timezone.now() - timedelta(days=age_days)):
        return SyntheticCheckRun.objects.create(check_name=name, ok=ok, http_status=200, duration_ms=5)


class JobLockTests(TestCase):
    def setUp(self):
        cache.delete(tasks.SYNTHETIC_LOCK_KEY)

    def tearDown(self):
        cache.delete(tasks.SYNTHETIC_LOCK_KEY)

    def test_second_run_is_blocked_by_lock(self):
        with mock.patch("api.core.synthetic.run_checks", return_value=[]) as run:
            first = tasks.run_synthetic_job()
            second = tasks.run_synthetic_job()
        self.assertEqual(first["status"], "ok")
        self.assertEqual(second, {"status": "skipped", "reason": "locked"})
        self.assertEqual(run.call_count, 1)

    def test_lock_is_released_when_the_run_fails(self):
        with mock.patch("api.core.synthetic.run_checks", side_effect=RuntimeError("boom")):
            with self.assertRaises(RuntimeError):
                tasks.run_synthetic_job()
        with mock.patch("api.core.synthetic.run_checks", return_value=[]) as run:
            self.assertEqual(tasks.run_synthetic_job()["status"], "ok")
        self.assertEqual(run.call_count, 1)

    def test_report_lists_failed_checks(self):
        rows = [make_run("health", True), make_run("bundles", False)]
        with mock.patch("api.core.synthetic.run_checks", return_value=rows):
            result = tasks.run_synthetic_job()
        self.assertEqual(result["failed"], ["bundles"])
        self.assertEqual(result["checks"], 2)


class PruneTests(TestCase):
    def test_prune_keeps_recent_rows_and_removes_old(self):
        old = make_run(age_days=31)
        edge = make_run(age_days=29)
        new = make_run()
        self.assertEqual(tasks.prune_synthetic_runs(), 1)
        left = set(SyntheticCheckRun.objects.values_list("id", flat=True))
        self.assertEqual(left, {edge.id, new.id})
        self.assertNotIn(old.id, left)

    def test_prune_empty_table(self):
        self.assertEqual(tasks.prune_synthetic_runs(), 0)

    def test_retention_env_is_used_and_bad_values_fall_back(self):
        make_run(age_days=10)
        with mock.patch.dict("os.environ", {"SYNTHETIC_RETENTION_DAYS": "5"}):
            self.assertEqual(tasks.prune_synthetic_runs(), 1)
        for bad in ("abc", "0", "-3", ""):
            with mock.patch.dict("os.environ", {"SYNTHETIC_RETENTION_DAYS": bad}):
                self.assertEqual(tasks._retention_days(), 30)

    def test_job_prunes_after_run(self):
        cache.delete(tasks.SYNTHETIC_LOCK_KEY)
        make_run(age_days=40)
        with mock.patch("api.core.synthetic.run_checks", return_value=[]):
            self.assertEqual(tasks.run_synthetic_job()["pruned"], 1)
        cache.delete(tasks.SYNTHETIC_LOCK_KEY)

    def test_skipped_run_does_not_prune(self):
        cache.set(tasks.SYNTHETIC_LOCK_KEY, "1", 60)
        make_run(age_days=40)
        self.assertEqual(tasks.run_synthetic_job()["status"], "skipped")
        self.assertEqual(SyntheticCheckRun.objects.count(), 1)
        cache.delete(tasks.SYNTHETIC_LOCK_KEY)


class SyntheticEndpointTests(TestCase):
    def setUp(self):
        self.factory = APIRequestFactory()
        self.staff = User.objects.create_user(email="s@t.com", password="pw12345!", is_staff=True)
        self.learner = User.objects.create_user(email="l@t.com", password="pw12345!")

    def get(self, user=None, view=AdminSyntheticView):
        request = self.factory.get("/api/v1/admin/synthetic/")
        if user:
            force_authenticate(request, user=user)
        return view.as_view()(request)

    def test_non_staff_gets_403(self):
        self.assertEqual(self.get(self.learner).status_code, 403)

    def test_anonymous_is_refused(self):
        self.assertIn(self.get().status_code, (401, 403))

    def test_empty_shape(self):
        response = self.get(self.staff)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data, {"runs": [], "last_per_check": {}})

    def test_shape_limit_and_last_per_check(self):
        for _ in range(55):
            make_run("health", True)
        make_run("bundles", False)
        make_run("bundles", True)
        response = self.get(self.staff)
        self.assertEqual(len(response.data["runs"]), 50)
        self.assertEqual(set(response.data["last_per_check"]), {"health", "bundles"})
        self.assertTrue(response.data["last_per_check"]["bundles"]["ok"])
        self.assertEqual(
            set(response.data["runs"][0]),
            {"id", "check_name", "ok", "http_status", "duration_ms", "detail", "release_sha", "created_at"},
        )
        self.assertGreater(response.data["runs"][0]["id"], response.data["runs"][-1]["id"])

    def test_url_is_routed(self):
        from django.urls import resolve, reverse
        self.assertEqual(resolve(reverse("admin_ai:admin-synthetic")).func.view_class, AdminSyntheticView)


class HealthSyntheticBlockTests(TestCase):
    def setUp(self):
        self.staff = User.objects.create_user(email="s@t.com", password="pw12345!", is_staff=True)

    def health(self):
        request = APIRequestFactory().get("/api/v1/admin/health/")
        force_authenticate(request, user=self.staff)
        return AdminSystemHealthView.as_view()(request)

    def test_block_with_no_runs(self):
        data = self.health().data
        self.assertEqual(data["synthetic"], {"last_run_at": None, "failing": []})
        for key in ("timestamp", "database", "cache", "queue", "ai_probe", "ai_usage", "model_gaps", "status"):
            self.assertIn(key, data)

    def test_block_lists_only_latest_failing(self):
        make_run("bundles", False, age_days=1)
        make_run("bundles", True)  # recovered, must not be listed
        make_run("health", False)
        block = self.health().data["synthetic"]
        self.assertEqual(block["failing"], ["health"])
        self.assertTrue(block["last_run_at"])

    def test_broken_summary_does_not_break_health(self):
        with mock.patch("api.admin_ai.views_synthetic.synthetic_summary", side_effect=RuntimeError("x")):
            response = self.health()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["synthetic"]["failing"], [])
