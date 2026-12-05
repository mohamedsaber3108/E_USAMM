"""Incident 2026-12-05: /api/v1/courses/ gave 500 because migrations courses 0111 and users 0009
were never applied, and /api/v1/health/ still said healthy. Health now shows commit and pending migrations."""

import os
from unittest import mock

from django.core.cache import cache
from django.db.migrations.recorder import MigrationRecorder
from django.test import TestCase
from rest_framework.test import APIClient


class HealthShowsCommitAndPendingMigrations(TestCase):
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)

    def get(self):
        return APIClient().get("/api/v1/health/")

    def test_nothing_pending_gives_zero_and_no_warning(self):
        r = self.get()
        self.assertEqual(r.status_code, 200)
        self.assertIs(r.data["migrations_pending"], False)
        self.assertNotIn("warnings", r.data)
        self.assertEqual(r.data["status"], "healthy")

    def test_an_unapplied_migration_is_counted_and_warned_but_stays_healthy(self):
        # Same state as production: courses 0111 and users 0009 not recorded as applied.
        MigrationRecorder.Migration.objects.filter(app="courses", name="0111_course_learning_mode").delete()
        MigrationRecorder.Migration.objects.filter(app="users", name="0009_user_sessions_valid_after").delete()
        r = self.get()
        self.assertEqual(r.status_code, 200)
        self.assertIs(r.data["migrations_pending"], True)
        self.assertNotIn("0111", str(r.data))
        self.assertEqual(r.data["warnings"], ["migrations_pending"])
        self.assertEqual(r.data["status"], "healthy")

    def test_a_failing_check_gives_null_not_500(self):
        with mock.patch("django.db.migrations.executor.MigrationExecutor", side_effect=Exception("boom")):
            r = self.get()
        self.assertEqual(r.status_code, 200)
        self.assertIsNone(r.data["migrations_pending"])
        self.assertNotIn("warnings", r.data)

    def test_commit_comes_from_env(self):
        with mock.patch.dict(os.environ, {"GIT_SHA": "abc1234def5678"}):
            self.assertEqual(self.get().data["commit"], "abc1234")

    def test_commit_is_unknown_without_env_or_file(self):
        env = {k: v for k, v in os.environ.items() if k != "GIT_SHA"}
        with mock.patch.dict(os.environ, env, clear=True), \
                mock.patch("api.core.views.open", side_effect=FileNotFoundError, create=True):
            self.assertEqual(self.get().data["commit"], "unknown")


class CoursesListWorksOnMigratedDb(TestCase):
    def test_courses_list_is_200_with_results(self):
        r = APIClient().get("/api/v1/courses/")
        self.assertEqual(r.status_code, 200)
        self.assertIn("results", r.json())
