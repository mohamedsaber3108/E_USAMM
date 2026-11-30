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
