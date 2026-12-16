"""AR3: per-user saved language (language_set marker), API validation, owner command."""

import importlib
import os
from io import StringIO
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase
from rest_framework.test import APIClient

User = get_user_model()
USER_URL = "/api/v1/auth/user/"


def _client(user):
    c = APIClient()
    c.force_authenticate(user)
    return c


class LanguageApiTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(email="l1@t.local", password="pw12345!x")

    def test_default_not_set(self):
        r = _client(self.user).get(USER_URL)
        self.assertEqual(r.data["profile"]["language"], "en")
        self.assertIs(r.data["profile"]["language_set"], False)

    def test_patch_ar_saves_and_marks_set(self):
        r = _client(self.user).patch(USER_URL, {"profile": {"language": "ar"}}, format="json")
        self.assertEqual(r.status_code, 200)
        self.user.profile.refresh_from_db()
        self.assertEqual(self.user.profile.language, "ar")
        self.assertTrue(self.user.profile.language_set)

    def test_patch_other_field_does_not_mark_set(self):
        _client(self.user).patch(USER_URL, {"profile": {"timezone": "Africa/Cairo"}}, format="json")
        self.user.profile.refresh_from_db()
        self.assertFalse(self.user.profile.language_set)

    def test_invalid_language_rejected(self):
        for bad in ("fr", "arabic", "", "EN"):
            r = _client(self.user).patch(USER_URL, {"profile": {"language": bad}}, format="json")
            self.assertEqual(r.status_code, 400, bad)
        self.user.profile.refresh_from_db()
        self.assertFalse(self.user.profile.language_set)

    def test_language_set_cannot_be_forced(self):
        _client(self.user).patch(USER_URL, {"profile": {"language_set": True}}, format="json")
        self.user.profile.refresh_from_db()
        self.assertFalse(self.user.profile.language_set)

    def test_user_changes_only_own_language(self):
        other = User.objects.create_user(email="l2@t.local", password="pw12345!x")
        _client(self.user).patch(USER_URL, {"id": other.id, "profile": {"language": "ar"}}, format="json")
        other.profile.refresh_from_db()
        self.assertEqual(other.profile.language, "en")
        self.assertFalse(other.profile.language_set)

    def test_anonymous_cannot_change(self):
        r = APIClient().patch(USER_URL, {"profile": {"language": "ar"}}, format="json")
        self.assertIn(r.status_code, (401, 403))


class LanguageMigrationTests(TestCase):
    def test_migration_is_additive_only(self):
        mod = importlib.import_module("api.users.migrations.0019_userprofile_language_set")
        ops = mod.Migration.operations
        self.assertEqual(len(ops), 1)
        self.assertEqual(type(ops[0]).__name__, "AddField")
        self.assertEqual(ops[0].field.default, False)
        self.assertEqual(mod.Migration.dependencies, [("users", "0018_staffsession")])


class SetAccountLanguageCommandTests(TestCase):
    ENV = "AR3_TEST_ACCOUNT_EMAIL"

    def setUp(self):
        self.user = User.objects.create_user(email="owner@t.local", password="pw12345!x")

    def _run(self, *args):
        out = StringIO()
        call_command("set_account_language", *args, stdout=out)
        return out.getvalue()

    def test_sets_arabic_from_env_name_and_hides_email(self):
        with mock.patch.dict(os.environ, {self.ENV: "OWNER@t.local"}):
            out = self._run("--email-env", self.ENV)
        self.user.profile.refresh_from_db()
        self.assertEqual(self.user.profile.language, "ar")
        self.assertTrue(self.user.profile.language_set)
        self.assertNotIn("owner@t.local", out.lower())

    def test_missing_env_var_fails(self):
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop(self.ENV, None)
            with self.assertRaises(CommandError):
                self._run("--email-env", self.ENV)

    def test_unknown_account_fails(self):
        with mock.patch.dict(os.environ, {self.ENV: "nobody@t.local"}):
            with self.assertRaises(CommandError):
                self._run("--email-env", self.ENV)

    def test_rejects_other_language(self):
        with mock.patch.dict(os.environ, {self.ENV: "owner@t.local"}):
            with self.assertRaises(CommandError):
                self._run("--email-env", self.ENV, "--language", "fr")
