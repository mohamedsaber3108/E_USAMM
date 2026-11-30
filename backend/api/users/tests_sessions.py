"""EDU-SEC-10 part 1: staff session limit, sign out everywhere, admin revoke (audited)."""

from datetime import timedelta
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

from api.core.models import AdminAuditLog
from api.core.tokens import AUTH_TIME_CLAIM, issue_refresh_token

User = get_user_model()
PASSWORD = "Str0ng-Test-Pass!42"
ME = "/api/v1/auth/user/"


def bearer(client, token):
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {token.access_token}")
    return client


class StaffSessionLimit(TestCase):
    def setUp(self):
        self.staff = User.objects.create_user(email="staff@t.com", password=PASSWORD, is_staff=True)
        self.learner = User.objects.create_user(email="l@t.com", password=PASSWORD)

    def test_new_staff_token_works(self):
        self.assertEqual(bearer(APIClient(), issue_refresh_token(self.staff)).get(ME).status_code, 200)

    def test_staff_token_without_sign_in_time_is_refused(self):
        # tokens minted before this change carry no auth_time
        self.assertIn(bearer(APIClient(), RefreshToken.for_user(self.staff)).get(ME).status_code, (401, 403))

    def test_learner_token_without_sign_in_time_still_works(self):
        self.assertEqual(bearer(APIClient(), RefreshToken.for_user(self.learner)).get(ME).status_code, 200)

    def test_staff_session_ends_12_hours_after_sign_in_even_after_refresh(self):
        token = issue_refresh_token(self.staff)
        token[AUTH_TIME_CLAIM] = int((timezone.now() - timedelta(hours=12, minutes=1)).timestamp())
        self.assertIn(bearer(APIClient(), token).get(ME).status_code, (401, 403))

    @override_settings(STAFF_SESSION_MAX_AGE=timedelta(hours=1))
    def test_limit_is_a_setting(self):
        token = issue_refresh_token(self.staff)
        token[AUTH_TIME_CLAIM] = int((timezone.now() - timedelta(minutes=61)).timestamp())
        self.assertIn(bearer(APIClient(), token).get(ME).status_code, (401, 403))

    def test_password_sign_in_tokens_carry_the_sign_in_time(self):
        from api.core.tokens import SessionTokenObtainPairSerializer
        self.assertIn(AUTH_TIME_CLAIM, SessionTokenObtainPairSerializer.get_token(self.staff))

    def test_refresh_keeps_the_sign_in_time(self):
        from rest_framework_simplejwt.serializers import TokenRefreshSerializer
        token = issue_refresh_token(self.staff)
        started = token[AUTH_TIME_CLAIM]
        s = TokenRefreshSerializer(data={"refresh": str(token)})
        s.is_valid(raise_exception=True)
        new = RefreshToken(s.validated_data["refresh"])
        self.assertEqual(new[AUTH_TIME_CLAIM], started)


class SignOutEverywhere(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(email="u@t.com", password=PASSWORD)

    def test_revoke_ends_old_access_and_refresh_tokens(self):
        old = issue_refresh_token(self.user)
        with mock.patch("api.core.tokens.timezone.now", return_value=timezone.now() - timedelta(seconds=5)):
            older = issue_refresh_token(self.user)
        c = bearer(APIClient(), old)
        r = c.post("/api/v1/auth/sessions/revoke/")
        self.assertEqual(r.status_code, 200)
        self.assertGreaterEqual(r.json()["revoked"], 2)
        self.assertIn(bearer(APIClient(), older).get(ME).status_code, (401, 403))
        from rest_framework_simplejwt.exceptions import TokenError
        from rest_framework_simplejwt.serializers import TokenRefreshSerializer
        with self.assertRaises(TokenError):
            TokenRefreshSerializer(data={"refresh": str(older)}).is_valid()

    def test_a_new_sign_in_after_revoke_works(self):
        c = bearer(APIClient(), issue_refresh_token(self.user))
        c.post("/api/v1/auth/sessions/revoke/")
        with mock.patch("api.core.tokens.timezone.now", return_value=timezone.now() + timedelta(seconds=2)):
            fresh = issue_refresh_token(self.user)
        self.assertEqual(bearer(APIClient(), fresh).get(ME).status_code, 200)

    def test_anonymous_cannot_revoke(self):
        self.assertIn(APIClient().post("/api/v1/auth/sessions/revoke/").status_code, (401, 403))


class AdminRevoke(TestCase):
    def setUp(self):
        self.su = User.objects.create_superuser(email="su@t.com", password=PASSWORD)
        self.staff = User.objects.create_user(email="st@t.com", password=PASSWORD, is_staff=True)
        self.target = User.objects.create_user(email="t@t.com", password=PASSWORD)

    def url(self, pk):
        return f"/api/v1/auth/admin/users/{pk}/revoke-sessions/"

    def test_superuser_ends_a_users_sessions_and_it_is_audited(self):
        target_token = issue_refresh_token(self.target)
        c = APIClient()
        c.force_authenticate(self.su)
        self.assertEqual(c.post(self.url(self.target.pk)).status_code, 200)
        self.assertIn(bearer(APIClient(), target_token).get(ME).status_code, (401, 403))
        row = AdminAuditLog.objects.get(object_id=str(self.target.pk))
        self.assertEqual(row.user, self.su)
        self.assertTrue(row.changes["sessions_revoked"])

    def test_plain_staff_cannot(self):
        c = APIClient()
        c.force_authenticate(self.staff)
        self.assertEqual(c.post(self.url(self.target.pk)).status_code, 403)
        self.assertIsNone(User.objects.get(pk=self.target.pk).sessions_valid_after)

    def test_unknown_user_is_404(self):
        c = APIClient()
        c.force_authenticate(self.su)
        self.assertEqual(c.post(self.url(999999)).status_code, 404)


class ReviewFindings(TestCase):
    """Security review of #61: claims that had no test."""

    def setUp(self):
        self.staff = User.objects.create_user(email="st2@t.com", password=PASSWORD, is_staff=True)
        self.su = User.objects.create_superuser(email="su2@t.com", password=PASSWORD)
        self.user = User.objects.create_user(email="u2@t.com", password=PASSWORD)

    def _old(self, user, hours=12, minutes=1):
        token = issue_refresh_token(user)
        token[AUTH_TIME_CLAIM] = int((timezone.now() - timedelta(hours=hours, minutes=minutes)).timestamp())
        return token

    def test_a_refreshed_staff_token_still_ends_12_hours_after_sign_in(self):
        from rest_framework_simplejwt.serializers import TokenRefreshSerializer
        s = TokenRefreshSerializer(data={"refresh": str(self._old(self.staff))})
        s.is_valid(raise_exception=True)
        c = APIClient()
        c.credentials(HTTP_AUTHORIZATION=f"Bearer {s.validated_data['access']}")
        self.assertIn(c.get(ME).status_code, (401, 403))

    def test_superuser_is_refused_after_12_hours(self):
        self.assertIn(bearer(APIClient(), self._old(self.su)).get(ME).status_code, (401, 403))

    def test_staff_inside_12_hours_is_allowed(self):
        self.assertEqual(bearer(APIClient(), self._old(self.staff, hours=11, minutes=59)).get(ME).status_code, 200)

    def test_a_token_from_the_same_second_as_the_revoke_is_refused(self):
        now = timezone.now().replace(microsecond=0)
        with mock.patch("api.core.tokens.timezone.now", return_value=now):
            token = issue_refresh_token(self.user)
        User.objects.filter(pk=self.user.pk).update(sessions_valid_after=now)
        self.assertIn(bearer(APIClient(), token).get(ME).status_code, (401, 403))

    def test_revoke_clears_both_cookies(self):
        from django.conf import settings
        r = bearer(APIClient(), issue_refresh_token(self.user)).post("/api/v1/auth/sessions/revoke/")
        for name in (settings.REST_AUTH["JWT_AUTH_COOKIE"], settings.REST_AUTH["JWT_AUTH_REFRESH_COOKIE"]):
            self.assertIn(name, r.cookies)
            self.assertEqual(r.cookies[name].value, "")

    def test_if_the_audit_write_fails_nothing_is_revoked(self):
        token = issue_refresh_token(self.user)
        c = APIClient(raise_request_exception=False)
        c.force_authenticate(self.su)
        with mock.patch("api.core.audit.record", side_effect=RuntimeError("audit down")):
            r = c.post(f"/api/v1/auth/admin/users/{self.user.pk}/revoke-sessions/")
        self.assertEqual(r.status_code, 500)
        self.assertIsNone(User.objects.get(pk=self.user.pk).sessions_valid_after)
        self.assertEqual(bearer(APIClient(), token).get(ME).status_code, 200)

    def test_django_admin_sessions_end_after_12_hours_and_on_revoke(self):
        from django.conf import settings
        from django.contrib.sessions.models import Session
        self.assertEqual(settings.SESSION_COOKIE_AGE, 12 * 3600)
        c = self.client
        other = APIClient()
        other.force_login(self.user)
        c.force_login(self.staff)
        self.assertTrue(Session.objects.exists())
        from api.users.views import revoke_sessions
        revoke_sessions(self.staff)
        self.assertFalse(any(str(s.get_decoded().get("_auth_user_id")) == str(self.staff.pk)
                             for s in Session.objects.all()))
        self.assertTrue(any(str(s.get_decoded().get("_auth_user_id")) == str(self.user.pk)
                            for s in Session.objects.all()), "another user's session must survive")
