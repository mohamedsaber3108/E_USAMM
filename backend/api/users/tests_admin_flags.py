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


PROXIED = {"HTTP_X_FORWARDED_FOR": "203.0.113.9"}  # what nginx adds


class DjangoAdminMountTests(TestCase):
    def test_through_nginx_everything_is_404(self):
        su = User.objects.create_superuser(email="s5@t.local", password="pw12345!x")
        self.client.force_login(su)
        for path in ("/django-admin/", "/django-admin/login/", "/django-admin/users/user/"):
            self.assertEqual(self.client.get(path, **PROXIED).status_code, 404, path)

    def test_through_nginx_anonymous_login_page_is_404(self):
        self.assertEqual(self.client.get("/django-admin/login/", **PROXIED).status_code, 404)

    def test_non_loopback_address_is_404(self):
        self.assertEqual(
            self.client.get("/django-admin/login/", REMOTE_ADDR="203.0.113.9").status_code, 404)

    def test_direct_localhost_login_page_is_200(self):
        self.assertEqual(self.client.get("/django-admin/login/").status_code, 200)
        self.assertEqual(self.client.get("/django-admin/login/", REMOTE_ADDR="::1").status_code, 200)

    def test_direct_localhost_non_superuser_is_denied_after_login(self):
        u = User.objects.create_user(email="s2@t.local", password="pw12345!x", is_staff=True)
        self.client.force_login(u)
        resp = self.client.get("/django-admin/")
        self.assertEqual(resp.status_code, 302)
        self.assertIn("/django-admin/login/", resp["Location"])
        self.assertEqual(self.client.get("/django-admin/users/user/").status_code, 302)

    def test_direct_localhost_learner_is_denied(self):
        u = User.objects.create_user(email="l@t.local", password="pw12345!x")
        self.client.force_login(u)
        self.assertEqual(self.client.get("/django-admin/").status_code, 302)

    def test_direct_localhost_inactive_superuser_is_denied(self):
        u = User.objects.create_superuser(email="s4@t.local", password="pw12345!x")
        self.client.force_login(u)
        User.objects.filter(pk=u.pk).update(is_active=False)
        self.assertNotEqual(self.client.get("/django-admin/").status_code, 200)

    def test_old_admin_path_is_not_a_django_route(self):
        self.assertEqual(self.client.get("/admin/").status_code, 404)

    def test_direct_localhost_superuser_enters(self):
        u = User.objects.create_superuser(email="s3@t.local", password="pw12345!x")
        self.client.force_login(u)
        self.assertEqual(self.client.get("/django-admin/").status_code, 200)

    def test_superuser_can_sign_in_on_the_login_form(self):
        User.objects.create_superuser(email="s6@t.local", password="pw12345!x")
        resp = self.client.post("/django-admin/login/", {
            "username": "s6@t.local", "password": "pw12345!x", "next": "/django-admin/"})
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(self.client.get("/django-admin/").status_code, 200)
