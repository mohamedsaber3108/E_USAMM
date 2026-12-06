"""Incident 2026-12-05: /api/v1/courses/ gave 500 because migrations courses 0111 and users 0009
were never applied, and /api/v1/health/ still said healthy. Health now shows commit and pending migrations."""

import os
import tempfile
from unittest import mock

from django.core.cache import cache
from django.db.migrations.recorder import MigrationRecorder
from django.test import TestCase, override_settings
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

    def test_commit_comes_from_env_when_no_file_sha(self):
        with mock.patch("api.core.views._STARTUP_FILE_SHA", ""), \
                mock.patch.dict(os.environ, {"GIT_SHA": "abc1234def5678"}):
            self.assertEqual(self.get().data["commit"], "abc1234")

    def test_commit_is_unknown_without_env_or_file(self):
        env = {k: v for k, v in os.environ.items() if k != "GIT_SHA"}
        with mock.patch("api.core.views._STARTUP_FILE_SHA", ""), \
                mock.patch.dict(os.environ, env, clear=True):
            self.assertEqual(self.get().data["commit"], "unknown")

    def test_commit_comes_from_file_sha_and_wins_over_env(self):
        with mock.patch("api.core.views._STARTUP_FILE_SHA", "1111111222222"), \
                mock.patch.dict(os.environ, {"GIT_SHA": "abc1234def5678"}):
            self.assertEqual(self.get().data["commit"], "1111111")

    def test_file_is_read_from_base_dir(self):
        from api.core import views
        with tempfile.TemporaryDirectory() as d:
            with override_settings(BASE_DIR=d):
                self.assertEqual(views._read_git_sha_file(), "")  # file missing
                with open(os.path.join(d, ".git_sha"), "w") as f:
                    f.write("deadbeefcafe\n")
                self.assertEqual(views._read_git_sha_file(), "deadbeefcafe")

    def test_file_changed_after_start_is_not_reread(self):
        # The value is cached at start: changing the file later does not change the answer.
        with tempfile.TemporaryDirectory() as d, override_settings(BASE_DIR=d):
            with open(os.path.join(d, ".git_sha"), "w") as f:
                f.write("0000000aaaa\n")
            self.assertEqual(self.get().data["commit"], self.get().data["commit"])
            before = self.get().data["commit"]
            with open(os.path.join(d, ".git_sha"), "w") as f:
                f.write("9999999bbbb\n")
            self.assertEqual(self.get().data["commit"], before)


class CoursesListWorksOnMigratedDb(TestCase):
    def test_courses_list_is_200_with_results(self):
        r = APIClient().get("/api/v1/courses/")
        self.assertEqual(r.status_code, 200)
        self.assertIn("results", r.json())
