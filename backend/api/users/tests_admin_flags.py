"""Hotfix: React admin needs is_staff/is_superuser from /auth/user/, and the
Django admin moved to /django-admin/ (superusers only)."""

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

User = get_user_model()
USER_URL = "/api/v1/auth/user/"


class AuthUserStaffFlagsTests(TestCase):
    def _get(self, user):
        c = APIClient()
        c.force_authenticate(user)
        return c, c.get(USER_URL)

    def test_staff_sees_true(self):
        u = User.objects.create_user(email="st@t.local", password="pw12345!x", is_staff=True)
        _, r = self._get(u)
        self.assertEqual(r.status_code, 200)
        self.assertIs(r.data["is_staff"], True)
        self.assertIs(r.data["is_superuser"], False)

    def test_superuser_sees_true(self):
        u = User.objects.create_superuser(email="su@t.local", password="pw12345!x")
        _, r = self._get(u)
        self.assertIs(r.data["is_staff"], True)
        self.assertIs(r.data["is_superuser"], True)

    def test_normal_user_sees_false(self):
        u = User.objects.create_user(email="n@t.local", password="pw12345!x")
        _, r = self._get(u)
        self.assertIs(r.data["is_staff"], False)
        self.assertIs(r.data["is_superuser"], False)

    def test_patch_cannot_grant_staff(self):
        u = User.objects.create_user(email="p@t.local", password="pw12345!x")
        c, _ = self._get(u)
        r = c.patch(USER_URL, {"first_name": "Z", "is_staff": True, "is_superuser": True}, format="json")
        self.assertEqual(r.status_code, 200)
        u.refresh_from_db()
        self.assertFalse(u.is_staff)
        self.assertFalse(u.is_superuser)
        self.assertEqual(u.first_name, "Z")


class DjangoAdminMountTests(TestCase):
    def test_anonymous_redirects_to_django_admin_login(self):
        r = self.client.get("/django-admin/")
        self.assertEqual(r.status_code, 302)
        self.assertTrue(r["Location"].startswith("/django-admin/login/"))

    def test_old_admin_path_is_not_a_django_route(self):
        self.assertEqual(self.client.get("/admin/").status_code, 404)

    def test_staff_without_model_permissions_gets_nothing(self):
        # Access stays permission-based (see tests_admin_escalation): plain staff hold no model rights.
        u = User.objects.create_user(email="s2@t.local", password="pw12345!x", is_staff=True)
        self.client.force_login(u)
        self.assertEqual(self.client.get("/django-admin/users/user/").status_code, 403)

    def test_superuser_enters(self):
        u = User.objects.create_superuser(email="s3@t.local", password="pw12345!x")
        self.client.force_login(u)
        self.assertEqual(self.client.get("/django-admin/").status_code, 200)
