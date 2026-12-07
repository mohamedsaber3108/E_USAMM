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
    def test_anonymous_gets_404_not_a_login_page(self):
        for path in ("/django-admin/", "/django-admin/login/", "/django-admin/users/user/"):
            self.assertEqual(self.client.get(path).status_code, 404, path)

    def test_inactive_superuser_gets_404(self):
        u = User.objects.create_superuser(email="s4@t.local", password="pw12345!x")
        self.client.force_login(u)
        User.objects.filter(pk=u.pk).update(is_active=False)
        self.assertEqual(self.client.get("/django-admin/").status_code, 404)

    def test_learner_gets_404(self):
        u = User.objects.create_user(email="l@t.local", password="pw12345!x")
        self.client.force_login(u)
        self.assertEqual(self.client.get("/django-admin/").status_code, 404)

    def test_old_admin_path_is_not_a_django_route(self):
        self.assertEqual(self.client.get("/admin/").status_code, 404)

    def test_staff_gets_404(self):
        u = User.objects.create_user(email="s2@t.local", password="pw12345!x", is_staff=True)
        self.client.force_login(u)
        self.assertEqual(self.client.get("/django-admin/users/user/").status_code, 404)

    def test_superuser_enters(self):
        u = User.objects.create_superuser(email="s3@t.local", password="pw12345!x")
        self.client.force_login(u)
        self.assertEqual(self.client.get("/django-admin/").status_code, 200)
