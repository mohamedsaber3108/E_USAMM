"""Cookie refresh works (the frontend posts {} with cookies) and keeps the SEC-10 rules."""

import threading
from datetime import timedelta
from unittest import skipUnless

from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import connection
from django.test import TestCase, TransactionTestCase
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


class ReviewFindings(TestCase):
    """Security review of #63."""

    def test_non_string_refresh_in_the_body_is_a_client_error_not_500(self):
        self.assertIn(APIClient().post(URL, {"refresh": ["x"]}, format="json").status_code, (400, 401))
        self.assertIn(APIClient().post(URL, {"refresh": 12345}, format="json").status_code, (400, 401))

    def test_refresh_cookie_alone_triggers_the_origin_check(self):
        from django.test import RequestFactory

        from middleware.origin_check import OriginCheckMiddleware
        mw = OriginCheckMiddleware(lambda r: None)
        req = RequestFactory().post(URL)
        req.COOKIES[REFRESH_COOKIE] = "x"
        self.assertTrue(mw._has_auth_cookie(req))

    def test_the_httponly_setting_uses_the_name_dj_rest_auth_reads(self):
        self.assertIn("JWT_AUTH_HTTPONLY", settings.REST_AUTH)
        self.assertNotIn("JWT_AUTH_HTTP_ONLY", settings.REST_AUTH)

    def test_refresh_is_rate_limited_per_ip(self):
        from unittest import mock

        from django.core.cache import cache
        from django.test import override_settings
        # Freeze the clock django-ratelimit reads, so the one-minute window cannot roll over mid-burst.
        frozen = mock.Mock()
        frozen.time.return_value = 1_700_000_000
        with override_settings(CACHES={"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}, RATELIMIT_ENABLE=True), \
                mock.patch("django_ratelimit.core.time", frozen):
            cache.clear()
            codes = [APIClient().post(URL, {}, format="json").status_code for _ in range(31)]
        self.assertEqual(codes[-1], 429)


@skipUnless(connection.vendor == "postgresql", "needs row locks (PostgreSQL)")
class RefreshTokenParallelRotation(TransactionTestCase):
    """Five parallel refreshes with one token: exactly one wins, the rest get 401."""

    def test_only_one_parallel_refresh_succeeds(self):
        from django.core.cache import cache

        cache.clear()
        user = User.objects.create_user(email="race@t.com", password=PASSWORD)
        token = str(issue_refresh_token(user))
        n = 5
        barrier = threading.Barrier(n)
        codes = []

        def worker():
            try:
                c = APIClient()
                c.cookies[REFRESH_COOKIE] = token
                barrier.wait(timeout=10)
                codes.append(c.post(URL, {}, format="json").status_code)
            finally:
                connection.close()

        threads = [threading.Thread(target=worker) for _ in range(n)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(sorted(codes), [200] + [401] * (n - 1))


class RefreshTokenWorksOnce(TestCase):
    """SEC-10 follow-up: BLACKLIST_AFTER_ROTATION. A rotated refresh token is refused afterwards."""

    def setUp(self):
        from django.core.cache import cache

        cache.clear()
        self.user = User.objects.create_user(email="once@t.com", password=PASSWORD)

    def refresh(self, token):
        c = APIClient()
        c.cookies[REFRESH_COOKIE] = str(token)
        return c.post(URL, {}, format="json")

    def test_the_setting_is_on(self):
        self.assertTrue(settings.SIMPLE_JWT.get("BLACKLIST_AFTER_ROTATION"))

    def test_an_old_refresh_token_is_refused_after_rotation(self):
        old = issue_refresh_token(self.user)
        first = self.refresh(old)
        self.assertEqual(first.status_code, 200)
        self.assertEqual(self.refresh(old).status_code, 401)

    def test_the_rotated_token_keeps_working_like_a_second_tab_after_the_first(self):
        old = issue_refresh_token(self.user)
        new = self.refresh(old).cookies[REFRESH_COOKIE].value
        self.assertNotEqual(new, str(old))
        third = self.refresh(new)
        self.assertEqual(third.status_code, 200)
        self.assertNotEqual(third.cookies[REFRESH_COOKIE].value, new)

    def test_the_old_token_is_on_the_blacklist(self):
        from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken
        from rest_framework_simplejwt.tokens import RefreshToken

        old = issue_refresh_token(self.user)
        jti = RefreshToken(str(old))["jti"]
        self.refresh(old)
        self.assertTrue(BlacklistedToken.objects.filter(token__jti=jti).exists())

    def test_sign_out_everywhere_also_stops_a_rotated_token(self):
        new = self.refresh(issue_refresh_token(self.user)).cookies[REFRESH_COOKIE].value
        User.objects.filter(pk=self.user.pk).update(sessions_valid_after=timezone.now() + timedelta(seconds=1))
        self.assertEqual(self.refresh(new).status_code, 401)

    def test_rotation_keeps_the_staff_sign_in_time(self):
        from rest_framework_simplejwt.tokens import RefreshToken

        staff = User.objects.create_user(email="once-staff@t.com", password=PASSWORD, is_staff=True)
        token = issue_refresh_token(staff)
        signed_in = int((timezone.now() - timedelta(hours=11, minutes=59)).timestamp())
        token[AUTH_TIME_CLAIM] = signed_in
        new = self.refresh(token).cookies[REFRESH_COOKIE].value
        self.assertEqual(RefreshToken(new)[AUTH_TIME_CLAIM], signed_in)
