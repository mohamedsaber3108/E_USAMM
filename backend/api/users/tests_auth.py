"""
T-07 slice 1: tests for users / auth routes (mounted at /api/v1/auth/).

No network: every Cognito call is patched, email uses the Django
test (locmem) backend. The rate-limit tests were expectedFailure until T-34.
"""

from unittest import mock

from django.contrib.auth import get_user_model
from django.core import mail
from django.core.cache import cache
from django.test import override_settings
from django.urls import reverse
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from rest_framework.test import APIClient, APITestCase
from rest_framework_simplejwt.tokens import RefreshToken

User = get_user_model()

PASSWORD = "Str0ng-Test-Pass!42"
CV = "api.users.cognito_views."


class ClientError(Exception):
    """Stand-in for botocore ClientError (has .response['Error']['Code'])."""

    def __init__(self, code, msg="cognito error"):
        super().__init__(msg)
        self.response = {"Error": {"Code": code}}


# Rate limits need a cache that exists in CI (no Redis there) and a clock that
# cannot cross a django-ratelimit window edge in the middle of a test.
LOCMEM = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache", "LOCATION": "auth-tests"}}
FROZEN_NOW = 1_700_000_000.0


@override_settings(CACHES=LOCMEM)
class AuthBase(APITestCase):
    def setUp(self):
        cache.clear()  # rate limits live in the cache
        frozen = mock.Mock()
        frozen.time.return_value = FROZEN_NOW
        patcher = mock.patch("django_ratelimit.core.time", frozen)
        patcher.start()
        self.addCleanup(patcher.stop)
        # Unique client address per test, so counters never meet.
        octet = sum(self.id().encode()) % 250 + 1
        self.client = APIClient(REMOTE_ADDR=f"198.51.100.{octet}")
        self.user = User.objects.create_user(
            email="learner@example.com",
            password=PASSWORD,
            first_name="Lea",
            last_name="Ner",
        )

    def assert_limited(self, codes):
        """No server error on any call, and at least one 429."""
        self.assertFalse([c for c in codes if c >= 500], codes)
        self.assertIn(429, codes)

    def login_client(self, user=None):
        c = APIClient()
        c.force_authenticate(user or self.user)
        return c


class LegacyLoginTests(AuthBase):
    url = "/api/v1/auth/login/"

    def test_login_success_sets_cookies(self):
        r = self.client.post(self.url, {"email": self.user.email, "password": PASSWORD}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertIn("ecomm-auth", r.cookies)
        self.assertIn("ecomm-refresh", r.cookies)

    def test_login_wrong_password(self):
        r = self.client.post(self.url, {"email": self.user.email, "password": "nope"}, format="json")
        self.assertEqual(r.status_code, 400)

    def test_login_unknown_email(self):
        r = self.client.post(self.url, {"email": "ghost@example.com", "password": PASSWORD}, format="json")
        self.assertEqual(r.status_code, 400)

    def test_login_missing_fields(self):
        r = self.client.post(self.url, {}, format="json")
        self.assertEqual(r.status_code, 400)

    def test_login_get_not_allowed(self):
        self.assertEqual(self.client.get(self.url).status_code, 405)

    def test_login_rate_limited_after_five(self):
        # T-34 (was BUG): ratelimit_view (api/core/decorators.py) calls is_ratelimited()
        # with the default increment=False, so the counter never grows and no
        # rate limit in the app ever returns 429.
        body = {"email": self.user.email, "password": "nope"}
        codes = [self.client.post(self.url, body, format="json").status_code for _ in range(7)]
        self.assert_limited(codes)


class LogoutTests(AuthBase):
    url = "/api/v1/auth/logout/"

    def test_logout_requires_auth(self):
        self.assertIn(self.client.post(self.url).status_code, (401, 403))

    def test_logout_success_clears_cookies(self):
        r = self.login_client().post(self.url)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["detail"], "Successfully logged out.")
        self.assertEqual(r.cookies["ecomm-auth"].value, "")

    def test_logout_with_refresh_cookie_does_not_fail(self):
        c = self.login_client()
        c.cookies["ecomm-refresh"] = str(RefreshToken.for_user(self.user))
        self.assertEqual(c.post(self.url).status_code, 200)

    def test_logout_with_garbage_refresh_cookie(self):
        c = self.login_client()
        c.cookies["ecomm-refresh"] = "not-a-token"
        self.assertEqual(c.post(self.url).status_code, 200)


class TokenRefreshTests(AuthBase):
    url = "/api/v1/auth/token/refresh/"

    def test_refresh_success(self):
        refresh = str(RefreshToken.for_user(self.user))
        r = self.client.post(self.url, {"refresh": refresh}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertIn("access", r.json())

    def test_refresh_bad_token(self):
        r = self.client.post(self.url, {"refresh": "garbage"}, format="json")
        self.assertEqual(r.status_code, 401)

    def test_refresh_missing_token(self):
        r = self.client.post(self.url, {}, format="json")
        # Cookie-aware refresh: an empty body with no refresh cookie is 401 (was 400 from plain simplejwt).
        self.assertEqual(r.status_code, 401)

    def test_refresh_with_access_token_rejected(self):
        access = str(RefreshToken.for_user(self.user).access_token)
        r = self.client.post(self.url, {"refresh": access}, format="json")
        self.assertEqual(r.status_code, 401)


class ProfileTests(AuthBase):
    """GET/PUT/PATCH /auth/user/ and DELETE /auth/users/me/."""

    url = "/api/v1/auth/user/"
    me = "/api/v1/auth/users/me/"

    def test_read_requires_auth(self):
        self.assertIn(self.client.get(self.url).status_code, (401, 403))

    def test_read_success(self):
        r = self.login_client().get(self.url)
        self.assertEqual(r.status_code, 200)
        data = r.json()
        self.assertEqual(data["email"], self.user.email)
        self.assertIn("profile", data)

    def test_patch_names(self):
        r = self.login_client().patch(self.url, {"first_name": "Changed"}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        self.user.refresh_from_db()
        self.assertEqual(self.user.first_name, "Changed")

    def test_patch_requires_auth(self):
        r = self.client.patch(self.url, {"first_name": "X"}, format="json")
        self.assertIn(r.status_code, (401, 403))

    def test_patch_cannot_change_email(self):
        self.login_client().patch(self.url, {"email": "other@example.com"}, format="json")
        self.user.refresh_from_db()
        self.assertEqual(self.user.email, "learner@example.com")

    def test_patch_profile_writable_field(self):
        r = self.login_client().patch(self.url, {"profile": {"bio": "hello"}}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        self.user.profile.refresh_from_db()
        self.assertEqual(self.user.profile.bio, "hello")

    def test_patch_profile_cannot_set_xp(self):
        self.login_client().patch(self.url, {"profile": {"total_xp": 99999}}, format="json")
        self.user.profile.refresh_from_db()
        self.assertNotEqual(self.user.profile.total_xp, 99999)

    def test_patch_bad_input_too_long_name(self):
        r = self.login_client().patch(self.url, {"first_name": "x" * 500}, format="json")
        self.assertEqual(r.status_code, 400)

    def test_patch_cannot_grant_staff(self):
        self.login_client().patch(self.url, {"is_staff": True, "is_superuser": True}, format="json")
        self.user.refresh_from_db()
        self.assertFalse(self.user.is_staff)
        self.assertFalse(self.user.is_superuser)

    def test_delete_account_requires_auth(self):
        self.assertIn(self.client.delete(self.me).status_code, (401, 403))
        self.assertTrue(User.objects.filter(pk=self.user.pk).exists())

    def test_delete_account_success(self):
        r = self.login_client().delete(self.me)
        self.assertEqual(r.status_code, 204)
        self.assertFalse(User.objects.filter(pk=self.user.pk).exists())

    def test_delete_only_own_account(self):
        other = User.objects.create_user(email="other@example.com", password=PASSWORD)
        self.login_client().delete(self.me)
        self.assertTrue(User.objects.filter(pk=other.pk).exists())


class DashboardStatsTests(AuthBase):
    url = "/api/v1/auth/users/me/dashboard-stats/"

    def test_requires_auth(self):
        self.assertIn(self.client.get(self.url).status_code, (401, 403))

    def test_success_shape(self):
        r = self.login_client().get(self.url)
        self.assertEqual(r.status_code, 200, r.content)
        data = r.json()
        for key in ("enrollments", "certificates", "badges", "streak", "xp", "profile"):
            self.assertIn(key, data)
        self.assertEqual(data["enrollments"]["total"], 0)

    def test_post_not_allowed(self):
        self.assertEqual(self.login_client().post(self.url).status_code, 405)


class RegisterTests(AuthBase):
    """Legacy registration (dj-rest-auth) at /auth/register/."""

    url = "/api/v1/auth/register/"

    def payload(self, **over):
        d = {
            "email": "new@example.com",
            "password1": PASSWORD,
            "password2": PASSWORD,
            "first_name": "New",
            "last_name": "User",
            "age_confirmed": True,
        }
        d.update(over)
        return d

    def test_register_success(self):
        r = self.client.post(self.url, self.payload(), format="json")
        self.assertIn(r.status_code, (200, 201), r.content)
        u = User.objects.get(email="new@example.com")
        self.assertEqual(u.first_name, "New")

    def test_register_stamps_age_confirmed_at(self):
        r = self.client.post(self.url, self.payload(), format="json")
        self.assertEqual(r.status_code, 201, r.content)
        u = User.objects.get(email="new@example.com")
        self.assertIsNotNone(u.profile.age_confirmed_at)

    def test_register_without_age_flag_is_400(self):
        d = self.payload()
        d.pop("age_confirmed")
        r = self.client.post(self.url, d, format="json")
        self.assertEqual(r.status_code, 400)
        self.assertIn("18", str(r.json()["age_confirmed"]))
        self.assertIn("عامًا", str(r.json()["age_confirmed"]))
        self.assertFalse(User.objects.filter(email="new@example.com").exists())

    def test_register_with_false_or_odd_age_flag_is_400(self):
        for bad in (False, None, "no", "", 0):  # 5 posts: register is rate limited after 5
            r = self.client.post(self.url, self.payload(age_confirmed=bad), format="json")
            self.assertEqual(r.status_code, 400, bad)
        self.assertFalse(User.objects.filter(email="new@example.com").exists())

    def test_existing_user_login_unaffected_and_age_null(self):
        self.assertIsNone(self.user.profile.age_confirmed_at)
        r = self.client.post("/api/v1/auth/login/", {"email": self.user.email, "password": PASSWORD}, format="json")
        self.assertEqual(r.status_code, 200, r.content)

    def test_register_duplicate_email(self):
        r = self.client.post(self.url, self.payload(email=self.user.email), format="json")
        self.assertIn(r.status_code, (400, 409))
        self.assertEqual(User.objects.filter(email=self.user.email).count(), 1)

    def test_register_password_mismatch(self):
        r = self.client.post(self.url, self.payload(password2="different"), format="json")
        self.assertEqual(r.status_code, 400)

    def test_register_weak_password(self):
        r = self.client.post(self.url, self.payload(password1="123", password2="123"), format="json")
        self.assertEqual(r.status_code, 400)

    def test_register_missing_names(self):
        d = self.payload()
        d.pop("first_name")
        self.assertEqual(self.client.post(self.url, d, format="json").status_code, 400)

    def test_register_bad_email(self):
        r = self.client.post(self.url, self.payload(email="not-an-email"), format="json")
        self.assertEqual(r.status_code, 400)


class PasswordResetTests(AuthBase):
    """Legacy reset: POST /auth/user/reset-password/ and .../confirm/."""

    url = "/api/v1/auth/user/reset-password/"
    confirm = "/api/v1/auth/user/reset-password/confirm/"

    def link(self, user=None):
        user = user or self.user
        uid = urlsafe_base64_encode(force_bytes(user.pk))
        token = User.token_generator.make_token(user) if hasattr(User, "token_generator") else None
        if token is None:
            from django.contrib.auth.tokens import PasswordResetTokenGenerator

            token = PasswordResetTokenGenerator().make_token(user)
        return uid, token

    @override_settings(FRONTEND_URL="https://frontend.test")
    def test_request_sends_email(self):
        r = self.client.post(self.url, {"email": self.user.email}, format="json")
        self.assertIn(r.status_code, (200, 201), r.content)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, [self.user.email])

    def test_request_unknown_email(self):
        r = self.client.post(self.url, {"email": "ghost@example.com"}, format="json")
        self.assertEqual(r.status_code, 400)
        self.assertEqual(len(mail.outbox), 0)

    def test_request_bad_email(self):
        r = self.client.post(self.url, {"email": "nope"}, format="json")
        self.assertEqual(r.status_code, 400)

    def test_request_missing_email(self):
        self.assertEqual(self.client.post(self.url, {}, format="json").status_code, 400)

    def test_confirm_success(self):
        uid, token = self.link()
        r = self.client.post(
            self.confirm,
            {"uid": uid, "token": token, "new_password1": PASSWORD + "x", "new_password2": PASSWORD + "x"},
            format="json",
        )
        self.assertEqual(r.status_code, 200, r.content)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password(PASSWORD + "x"))

    def test_confirm_token_single_use(self):
        uid, token = self.link()
        body = {"uid": uid, "token": token, "new_password1": PASSWORD + "x", "new_password2": PASSWORD + "x"}
        self.assertEqual(self.client.post(self.confirm, body, format="json").status_code, 200)
        self.assertEqual(self.client.post(self.confirm, body, format="json").status_code, 400)

    def test_confirm_bad_token(self):
        uid, _ = self.link()
        r = self.client.post(
            self.confirm,
            {"uid": uid, "token": "bad-token", "new_password1": PASSWORD, "new_password2": PASSWORD},
            format="json",
        )
        self.assertEqual(r.status_code, 400)

    def test_confirm_bad_uid(self):
        _, token = self.link()
        r = self.client.post(
            self.confirm,
            {"uid": "!!", "token": token, "new_password1": PASSWORD, "new_password2": PASSWORD},
            format="json",
        )
        self.assertEqual(r.status_code, 400)

    def test_confirm_password_mismatch(self):
        uid, token = self.link()
        r = self.client.post(
            self.confirm,
            {"uid": uid, "token": token, "new_password1": PASSWORD, "new_password2": "other"},
            format="json",
        )
        self.assertEqual(r.status_code, 400)

    def test_confirm_weak_password(self):
        uid, token = self.link()
        r = self.client.post(
            self.confirm,
            {"uid": uid, "token": token, "new_password1": "123", "new_password2": "123"},
            format="json",
        )
        self.assertEqual(r.status_code, 400)

    def test_confirm_missing_fields(self):
        self.assertEqual(self.client.post(self.confirm, {}, format="json").status_code, 400)


class CognitoRegisterTests(AuthBase):
    url = "/api/v1/auth/cognito/register/"
    body = {"email": " New@Example.com ", "password": "Aa1!aaaa", "first_name": "N", "last_name": "U", "age_confirmed": True}

    @mock.patch(CV + "cognito_sign_up")
    def test_requires_age_confirmed(self, m):
        for extra in ({}, {"age_confirmed": False}, {"age_confirmed": "no"}, {"age_confirmed": None}):
            b = {k: v for k, v in self.body.items() if k != "age_confirmed"}
            b.update(extra)
            r = self.client.post(self.url, b, format="json")
            self.assertEqual(r.status_code, 400, extra)
            self.assertIn("18", r.json()["detail"])
        m.assert_not_called()

    @mock.patch(CV + "cognito_sign_up")
    def test_success(self, m):
        m.return_value = {
            "UserSub": "sub-1",
            "CodeDeliveryDetails": {"Destination": "n***@e***", "DeliveryMedium": "EMAIL"},
        }
        r = self.client.post(self.url, self.body, format="json")
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.json()["user_sub"], "sub-1")
        m.assert_called_once_with("new@example.com", "Aa1!aaaa", "N", "U")

    def test_missing_fields(self):
        r = self.client.post(self.url, {"email": "a@b.com"}, format="json")
        self.assertEqual(r.status_code, 400)

    @mock.patch(CV + "cognito_sign_up", side_effect=ClientError("UsernameExistsException"))
    def test_duplicate(self, _m):
        r = self.client.post(self.url, self.body, format="json")
        self.assertEqual(r.status_code, 400)
        self.assertIn("already exists", r.json()["detail"])

    @mock.patch(CV + "cognito_sign_up", side_effect=ClientError("InvalidPasswordException"))
    def test_weak_password(self, _m):
        r = self.client.post(self.url, self.body, format="json")
        self.assertEqual(r.status_code, 400)
        self.assertIn("Password", r.json()["detail"])

    @mock.patch(CV + "cognito_sign_up", side_effect=ClientError("InvalidParameterException"))
    def test_invalid_parameter(self, _m):
        self.assertEqual(self.client.post(self.url, self.body, format="json").status_code, 400)

    @mock.patch(CV + "cognito_sign_up")
    def test_rate_limited(self, m):
        # T-34 (was BUG): ratelimit_view never increments (increment=False), so 10/h is not enforced.
        m.return_value = {}
        codes = [self.client.post(self.url, self.body, format="json").status_code for _ in range(12)]
        self.assert_limited(codes)


class CognitoVerifyAndResendTests(AuthBase):
    verify = "/api/v1/auth/cognito/verify-email/"
    resend = "/api/v1/auth/cognito/resend-code/"

    @mock.patch(CV + "cognito_confirm_sign_up")
    def test_verify_success(self, m):
        r = self.client.post(self.verify, {"email": "A@b.com", "code": " 123456 "}, format="json")
        self.assertEqual(r.status_code, 200)
        m.assert_called_once_with("a@b.com", "123456")

    def test_verify_missing(self):
        self.assertEqual(self.client.post(self.verify, {"email": "a@b.com"}, format="json").status_code, 400)

    @mock.patch(CV + "cognito_confirm_sign_up", side_effect=ClientError("CodeMismatchException"))
    def test_verify_wrong_code(self, _m):
        r = self.client.post(self.verify, {"email": "a@b.com", "code": "000000"}, format="json")
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.json()["detail"], "Invalid verification code.")

    @mock.patch(CV + "cognito_confirm_sign_up", side_effect=ClientError("ExpiredCodeException"))
    def test_verify_expired(self, _m):
        r = self.client.post(self.verify, {"email": "a@b.com", "code": "000000"}, format="json")
        self.assertEqual(r.status_code, 400)
        self.assertIn("expired", r.json()["detail"])

    @mock.patch(CV + "cognito_resend_confirmation_code")
    def test_resend_success(self, m):
        m.return_value = {"CodeDeliveryDetails": {"Destination": "x", "DeliveryMedium": "EMAIL"}}
        r = self.client.post(self.resend, {"email": "a@b.com"}, format="json")
        self.assertEqual(r.status_code, 200)

    def test_resend_missing_email(self):
        self.assertEqual(self.client.post(self.resend, {}, format="json").status_code, 400)

    @mock.patch(CV + "cognito_resend_confirmation_code", side_effect=ClientError("LimitExceededException"))
    def test_resend_cognito_error(self, _m):
        self.assertEqual(self.client.post(self.resend, {"email": "a@b.com"}, format="json").status_code, 400)

    @mock.patch(CV + "cognito_resend_confirmation_code")
    def test_resend_rate_limited(self, m):
        # T-34 (was BUG): ratelimit_view never increments (increment=False), so 3/h is not enforced.
        m.return_value = {}
        codes = [self.client.post(self.resend, {"email": "a@b.com"}, format="json").status_code for _ in range(5)]
        self.assert_limited(codes)


class CognitoLoginTests(AuthBase):
    url = "/api/v1/auth/cognito/login/"
    body = {"email": "Learner@Example.com", "password": PASSWORD}

    def claims(self):
        return {"email": self.user.email}

    @mock.patch(CV + "get_or_create_user_from_cognito")
    @mock.patch(CV + "validate_cognito_token")
    @mock.patch(CV + "cognito_initiate_auth")
    def test_success_sets_cookies(self, auth, validate, get_user):
        auth.return_value = {"AuthenticationResult": {"IdToken": "id-token"}}
        validate.return_value = self.claims()
        get_user.return_value = self.user
        r = self.client.post(self.url, self.body, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.json()["user"]["email"], self.user.email)
        self.assertIn("ecomm-auth", r.cookies)
        self.assertIn("ecomm-refresh", r.cookies)
        auth.assert_called_once_with("learner@example.com", PASSWORD)

    def test_missing_fields(self):
        self.assertEqual(self.client.post(self.url, {"email": "a@b.com"}, format="json").status_code, 400)

    @mock.patch(CV + "cognito_initiate_auth", side_effect=ClientError("NotAuthorizedException"))
    def test_wrong_password(self, _m):
        r = self.client.post(self.url, self.body, format="json")
        self.assertEqual(r.status_code, 401)
        self.assertNotIn("ecomm-auth", r.cookies)

    @mock.patch(CV + "cognito_initiate_auth", side_effect=ClientError("UserNotConfirmedException"))
    def test_unverified_email(self, _m):
        r = self.client.post(self.url, self.body, format="json")
        self.assertEqual(r.status_code, 403)
        self.assertTrue(r.json()["requires_verification"])

    @mock.patch(CV + "cognito_initiate_auth", side_effect=ClientError("PasswordResetRequiredException"))
    def test_password_reset_required(self, _m):
        r = self.client.post(self.url, self.body, format="json")
        self.assertEqual(r.status_code, 403)
        self.assertTrue(r.json()["requires_password_reset"])

    @mock.patch(CV + "cognito_initiate_auth", side_effect=ClientError("UserNotFoundException"))
    def test_unknown_user(self, _m):
        self.assertEqual(self.client.post(self.url, self.body, format="json").status_code, 401)

    @mock.patch(CV + "cognito_initiate_auth", side_effect=ClientError("SomethingElse"))
    def test_other_error(self, _m):
        self.assertEqual(self.client.post(self.url, self.body, format="json").status_code, 401)

    @mock.patch(CV + "cognito_initiate_auth")
    def test_mfa_challenge(self, auth):
        auth.return_value = {"ChallengeName": "SMS_MFA", "Session": "sess-1"}
        r = self.client.post(self.url, self.body, format="json")
        self.assertEqual(r.status_code, 200)
        data = r.json()
        self.assertTrue(data["mfa_required"])
        self.assertEqual(data["session"], "sess-1")
        self.assertNotIn("ecomm-auth", r.cookies)

    @mock.patch(CV + "cognito_initiate_auth")
    def test_no_id_token(self, auth):
        auth.return_value = {"AuthenticationResult": {}}
        self.assertEqual(self.client.post(self.url, self.body, format="json").status_code, 500)

    @mock.patch(CV + "validate_cognito_token", side_effect=ValueError("bad token"))
    @mock.patch(CV + "cognito_initiate_auth")
    def test_invalid_token_rejected(self, auth, _v):
        auth.return_value = {"AuthenticationResult": {"IdToken": "x"}}
        r = self.client.post(self.url, self.body, format="json")
        self.assertEqual(r.status_code, 401)
        self.assertNotIn("ecomm-auth", r.cookies)

    @mock.patch(CV + "cognito_initiate_auth", side_effect=ClientError("NotAuthorizedException"))
    def test_rate_limited(self, _m):
        # T-34 (was BUG): ratelimit_view never increments (increment=False), so 5/m is not enforced.
        codes = [self.client.post(self.url, self.body, format="json").status_code for _ in range(8)]
        self.assert_limited(codes)


class CognitoMFATests(AuthBase):
    """POST /auth/cognito/mfa/verify/"""

    url = "/api/v1/auth/cognito/mfa/verify/"
    body = {"session": "sess-1", "code": " 123456 ", "email": "Learner@Example.com"}

    @mock.patch(CV + "get_or_create_user_from_cognito")
    @mock.patch(CV + "validate_cognito_token")
    @mock.patch(CV + "cognito_respond_to_mfa_challenge")
    def test_success(self, mfa, validate, get_user):
        mfa.return_value = {"AuthenticationResult": {"IdToken": "id"}}
        validate.return_value = {"email": self.user.email}
        get_user.return_value = self.user
        r = self.client.post(self.url, self.body, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertIn("ecomm-auth", r.cookies)
        mfa.assert_called_once_with(
            session="sess-1", mfa_code="123456", email="learner@example.com", challenge_name="SMS_MFA"
        )

    @mock.patch(CV + "get_or_create_user_from_cognito")
    @mock.patch(CV + "validate_cognito_token")
    @mock.patch(CV + "cognito_respond_to_mfa_challenge")
    def test_software_token_challenge_name_passed(self, mfa, validate, get_user):
        mfa.return_value = {"AuthenticationResult": {"IdToken": "id"}}
        validate.return_value = {}
        get_user.return_value = self.user
        body = dict(self.body, challenge_name="SOFTWARE_TOKEN_MFA")
        self.client.post(self.url, body, format="json")
        self.assertEqual(mfa.call_args.kwargs["challenge_name"], "SOFTWARE_TOKEN_MFA")

    def test_missing_fields(self):
        r = self.client.post(self.url, {"session": "s", "email": "a@b.com"}, format="json")
        self.assertEqual(r.status_code, 400)

    @mock.patch(CV + "cognito_respond_to_mfa_challenge", side_effect=ClientError("CodeMismatchException"))
    def test_wrong_code(self, _m):
        r = self.client.post(self.url, self.body, format="json")
        self.assertEqual(r.status_code, 401)
        self.assertNotIn("ecomm-auth", r.cookies)

    @mock.patch(CV + "cognito_respond_to_mfa_challenge", side_effect=ClientError("ExpiredCodeException"))
    def test_expired_code(self, _m):
        r = self.client.post(self.url, self.body, format="json")
        self.assertEqual(r.status_code, 401)
        self.assertIn("expired", r.json()["detail"])

    @mock.patch(CV + "cognito_respond_to_mfa_challenge")
    def test_no_id_token(self, m):
        m.return_value = {"AuthenticationResult": {}}
        self.assertEqual(self.client.post(self.url, self.body, format="json").status_code, 500)

    @mock.patch(CV + "validate_cognito_token", side_effect=ValueError("bad"))
    @mock.patch(CV + "cognito_respond_to_mfa_challenge")
    def test_invalid_token(self, m, _v):
        m.return_value = {"AuthenticationResult": {"IdToken": "x"}}
        self.assertEqual(self.client.post(self.url, self.body, format="json").status_code, 401)

    @mock.patch(CV + "cognito_respond_to_mfa_challenge", side_effect=ClientError("CodeMismatchException"))
    def test_mfa_verify_is_rate_limited(self, _m):
        # T-34 (was BUG): /cognito/mfa/verify/ has no ratelimit_view, so a 6-digit MFA code
        # can be guessed without a 429 (login has 5/m, this route has none).
        codes = [self.client.post(self.url, self.body, format="json").status_code for _ in range(20)]
        self.assert_limited(codes)


class CognitoPasswordTests(AuthBase):
    forgot = "/api/v1/auth/cognito/forgot-password/"
    reset = "/api/v1/auth/cognito/reset-password/"

    @mock.patch(CV + "cognito_forgot_password")
    def test_forgot_success(self, m):
        m.return_value = {"CodeDeliveryDetails": {"Destination": "x", "DeliveryMedium": "EMAIL"}}
        r = self.client.post(self.forgot, {"email": "A@b.com"}, format="json")
        self.assertEqual(r.status_code, 200)
        m.assert_called_once_with("a@b.com")

    def test_forgot_missing_email(self):
        self.assertEqual(self.client.post(self.forgot, {}, format="json").status_code, 400)

    @mock.patch(CV + "cognito_forgot_password", side_effect=ClientError("UserNotFoundException"))
    def test_forgot_unknown_user_does_not_leak(self, _m):
        r = self.client.post(self.forgot, {"email": "ghost@b.com"}, format="json")
        self.assertEqual(r.status_code, 200)
        self.assertIn("If an account", r.json()["detail"])

    @mock.patch(CV + "cognito_forgot_password", side_effect=ClientError("LimitExceededException"))
    def test_forgot_other_error(self, _m):
        self.assertEqual(self.client.post(self.forgot, {"email": "a@b.com"}, format="json").status_code, 400)

    @mock.patch(CV + "cognito_forgot_password")
    def test_forgot_rate_limited(self, m):
        # T-34 (was BUG): ratelimit_view never increments (increment=False), so 5/h is not enforced.
        m.return_value = {}
        codes = [self.client.post(self.forgot, {"email": "a@b.com"}, format="json").status_code for _ in range(8)]
        self.assert_limited(codes)

    @mock.patch(CV + "cognito_confirm_forgot_password")
    def test_reset_success_updates_local_password(self, m):
        body = {"email": self.user.email, "code": "123456", "new_password": "N3w-Passw0rd!x"}
        r = self.client.post(self.reset, body, format="json")
        self.assertEqual(r.status_code, 200)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("N3w-Passw0rd!x"))
        m.assert_called_once_with(self.user.email, "123456", "N3w-Passw0rd!x")

    @mock.patch(CV + "cognito_confirm_forgot_password")
    def test_reset_unknown_local_user_still_ok(self, _m):
        body = {"email": "ghost@b.com", "code": "123456", "new_password": "N3w-Passw0rd!x"}
        self.assertEqual(self.client.post(self.reset, body, format="json").status_code, 200)

    def test_reset_missing_fields(self):
        r = self.client.post(self.reset, {"email": "a@b.com", "code": "1"}, format="json")
        self.assertEqual(r.status_code, 400)

    @mock.patch(CV + "cognito_confirm_forgot_password", side_effect=ClientError("CodeMismatchException"))
    def test_reset_wrong_code_keeps_old_password(self, _m):
        body = {"email": self.user.email, "code": "000000", "new_password": "N3w-Passw0rd!x"}
        r = self.client.post(self.reset, body, format="json")
        self.assertEqual(r.status_code, 400)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password(PASSWORD))

    @mock.patch(CV + "cognito_confirm_forgot_password", side_effect=ClientError("ExpiredCodeException"))
    def test_reset_expired(self, _m):
        body = {"email": "a@b.com", "code": "1", "new_password": "x"}
        self.assertEqual(self.client.post(self.reset, body, format="json").status_code, 400)

    @mock.patch(CV + "cognito_confirm_forgot_password", side_effect=ClientError("InvalidPasswordException"))
    def test_reset_weak_password(self, _m):
        body = {"email": "a@b.com", "code": "1", "new_password": "x"}
        r = self.client.post(self.reset, body, format="json")
        self.assertEqual(r.status_code, 400)
        self.assertIn("requirements", r.json()["detail"])

    @mock.patch(CV + "cognito_confirm_forgot_password")
    def test_reset_is_rate_limited(self, _m):
        # T-34 (was BUG): /cognito/reset-password/ has no ratelimit_view, so reset codes
        # can be guessed without a 429 (forgot-password is limited to 5/h).
        body = {"email": self.user.email, "code": "000000", "new_password": "N3w-Passw0rd!x"}
        codes = [self.client.post(self.reset, body, format="json").status_code for _ in range(20)]
        self.assert_limited(codes)


class RouteResolveTests(AuthBase):
    """Every auth route exists and is not 404/500 for an empty POST/GET."""

    def test_routes_exist(self):
        for name in (
            "login", "logout", "user-details", "token_refresh", "dashboard-stats", "delete-users",
            "cognito-register", "cognito-verify-email", "cognito-resend-code", "cognito-login",
            "cognito-mfa-verify", "cognito-forgot-password", "cognito-reset-password",
            "social-google", "social-github",
        ):
            reverse(name)


@override_settings(TRUSTED_PROXY_IPS=["198.51.100.0/24"])  # these tests act as nginx: X-Real-IP from the proxy
class RateLimitDesignTests(AuthBase):
    """T-34: counters are per view, per real client (X-Real-IP) and per account."""

    login = "/api/v1/auth/cognito/login/"
    forgot = "/api/v1/auth/cognito/forgot-password/"

    def post_login(self, email="a@b.com", ip=None, n=1):
        extra = {"HTTP_X_REAL_IP": ip} if ip else {}
        body = {"email": email, "password": "x"}
        return [self.client.post(self.login, body, format="json", **extra).status_code for _ in range(n)]

    @mock.patch(CV + "cognito_initiate_auth", side_effect=ClientError("NotAuthorizedException"))
    def test_two_real_ips_have_separate_counters(self, _m):
        codes_a = self.post_login(email="u1@b.com", ip="203.0.113.1", n=7)
        self.assert_limited(codes_a)
        # A different client address (and a different account) is not blocked.
        self.assertEqual(self.post_login(email="u2@b.com", ip="203.0.113.2"), [401])

    @mock.patch(CV + "cognito_initiate_auth", side_effect=ClientError("NotAuthorizedException"))
    def test_forged_forwarded_for_does_not_reset_counter(self, _m):
        body = {"email": "u1@b.com", "password": "x"}
        codes = [
            self.client.post(
                self.login, body, format="json",
                HTTP_X_REAL_IP="203.0.113.1", HTTP_X_FORWARDED_FOR="198.51.100.%d" % i,
            ).status_code
            for i in range(7)
        ]
        self.assert_limited(codes)

    @mock.patch(CV + "cognito_initiate_auth", side_effect=ClientError("NotAuthorizedException"))
    def test_account_key_slows_one_email_from_many_ips(self, _m):
        codes = []
        for i in range(12):  # 12 different IPs, 1 try each, same email: IP limit never hit
            codes += self.post_login(email="victim@b.com", ip="203.0.113.%d" % (10 + i))
        self.assert_limited(codes)
        self.assertEqual(codes[:10], [401] * 10)
        # Another email from a new IP still works.
        self.assertEqual(self.post_login(email="other@b.com", ip="203.0.113.99"), [401])

    @mock.patch(CV + "cognito_initiate_auth", side_effect=ClientError("NotAuthorizedException"))
    def test_unknown_and_known_email_get_same_answer(self, _m):
        known = []
        unknown = []
        for i in range(12):
            known += self.post_login(email=self.user.email, ip="203.0.113.%d" % (10 + i))
            unknown += self.post_login(email="ghost@nowhere.test", ip="203.0.113.%d" % (100 + i))
        self.assertEqual(known, unknown)

    @mock.patch(CV + "cognito_initiate_auth", side_effect=ClientError("NotAuthorizedException"))
    def test_views_do_not_share_a_counter(self, _m):
        self.assert_limited(self.post_login(email="u1@b.com", ip="203.0.113.1", n=7))
        with mock.patch(CV + "cognito_forgot_password", return_value={}):
            r = self.client.post(self.forgot, {"email": "u1x@b.com"}, format="json", HTTP_X_REAL_IP="203.0.113.1")
        self.assertEqual(r.status_code, 200)

    @override_settings(RATELIMIT_ENABLE=False)
    @mock.patch(CV + "cognito_initiate_auth", side_effect=ClientError("NotAuthorizedException"))
    def test_flag_off_disables_limits(self, _m):
        codes = self.post_login(email="u1@b.com", ip="203.0.113.1", n=15)
        self.assertEqual(set(codes), {401})

    @mock.patch(CV + "cognito_initiate_auth", side_effect=ClientError("NotAuthorizedException"))
    def test_429_has_integer_retry_after_and_code(self, _m):
        body = {"email": "u1@b.com", "password": "x"}
        r = None
        for _ in range(7):
            r = self.client.post(self.login, body, format="json", HTTP_X_REAL_IP="203.0.113.1")
        self.assertEqual(r.status_code, 429)
        self.assertTrue(r["Retry-After"].isdigit())
        self.assertEqual(int(r["Retry-After"]), 60)  # 5/m window
        self.assertEqual(r.json()["code"], "rate_limited")
        self.assertEqual(r.json()["retry_after"], 60)

    @mock.patch(CV + "cognito_initiate_auth", side_effect=ClientError("NotAuthorizedException"))
    def test_429_log_line_has_no_email(self, _m):
        with self.assertLogs("api.core.decorators", level="WARNING") as cm:
            self.post_login(email="secret.person@b.com", ip="203.0.113.1", n=7)
        text = "\n".join(cm.output)
        self.assertIn("rate limit 429", text)
        self.assertIn("CognitoLoginView.post", text)
        self.assertNotIn("secret.person", text)
        self.assertNotIn("@", text)
