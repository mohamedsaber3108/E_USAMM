"""Cookie refresh works (the frontend posts {} with cookies) and keeps the SEC-10 rules."""

from datetime import timedelta

from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from api.core.tokens import AUTH_TIME_CLAIM, issue_refresh_token

User = get_user_model()
PASSWORD = "Str0ng-Test-Pass!42"
URL = "/api/v1/auth/token/refresh/"
REFRESH_COOKIE = settings.REST_AUTH["JWT_AUTH_REFRESH_COOKIE"]
ACCESS_COOKIE = settings.REST_AUTH["JWT_AUTH_COOKIE"]


class CookieRefresh(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(email="r@t.com", password=PASSWORD)
        self.staff = User.objects.create_user(email="rs@t.com", password=PASSWORD, is_staff=True)

    def post_with_cookie(self, token):
        c = APIClient()
        c.cookies[REFRESH_COOKIE] = str(token)
        return c.post(URL, {}, format="json")

    def test_empty_body_with_refresh_cookie_gets_new_cookies(self):
        r = self.post_with_cookie(issue_refresh_token(self.user))
        self.assertEqual(r.status_code, 200, r.content)
        self.assertIn(ACCESS_COOKIE, r.cookies)
        self.assertTrue(r.cookies[ACCESS_COOKIE].value)

    def test_no_cookie_and_no_body_is_401(self):
        self.assertEqual(APIClient().post(URL, {}, format="json").status_code, 401)

    def test_body_token_still_works(self):
        r = APIClient().post(URL, {"refresh": str(issue_refresh_token(self.user))}, format="json")
        self.assertEqual(r.status_code, 200)

    def test_staff_refresh_after_12_hours_is_refused(self):
        token = issue_refresh_token(self.staff)
        token[AUTH_TIME_CLAIM] = int((timezone.now() - timedelta(hours=12, minutes=1)).timestamp())
        self.assertEqual(self.post_with_cookie(token).status_code, 401)

    def test_refresh_after_sign_out_everywhere_is_refused(self):
        token = issue_refresh_token(self.user)
        User.objects.filter(pk=self.user.pk).update(sessions_valid_after=timezone.now() + timedelta(seconds=1))
        self.assertEqual(self.post_with_cookie(token).status_code, 401)

    def test_inactive_user_cannot_refresh(self):
        token = issue_refresh_token(self.user)
        User.objects.filter(pk=self.user.pk).update(is_active=False)
        self.assertEqual(self.post_with_cookie(token).status_code, 401)
