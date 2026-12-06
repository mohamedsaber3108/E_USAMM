"""18+ gate, review round 2: Cognito first-sync, GitHub, "false" strings, PATCH."""
from datetime import datetime, timezone
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import override_settings

from api.users.tests_auth import AuthBase, CV, PASSWORD

User = get_user_model()
SV = "api.users.social_views."
SVC = "services.cognito_service."


class ProfilePatchTests(AuthBase):
    def test_patch_cannot_set_age_confirmed_at(self):
        c = self.login_client()
        for body in (
            {"profile": {"age_confirmed_at": "2020-01-01T00:00:00Z"}},
            {"age_confirmed_at": "2020-01-01T00:00:00Z"},
        ):
            r = c.patch("/api/v1/auth/user/", body, format="json")
            self.assertEqual(r.status_code, 200, r.content)
        self.user.profile.refresh_from_db()
        self.assertIsNone(self.user.profile.age_confirmed_at)
        self.assertNotIn("age_confirmed_at", c.get("/api/v1/auth/user/").json()["profile"])


class StringFalseTests(AuthBase):
    def test_register_refuses_string_false(self):
        r = self.client.post(
            "/api/v1/auth/register/",
            {"email": "f@example.com", "password1": PASSWORD, "password2": PASSWORD,
             "first_name": "F", "last_name": "L", "age_confirmed": "false"},
            format="json",
        )
        self.assertEqual(r.status_code, 400, r.content)
        self.assertFalse(User.objects.filter(email="f@example.com").exists())

    @mock.patch(CV + "cognito_sign_up")
    def test_cognito_register_refuses_string_false(self, m):
        body = {"email": "f@example.com", "password": "Aa1!aaaa", "first_name": "F",
                "last_name": "L", "age_confirmed": "false"}
        r = self.client.post("/api/v1/auth/cognito/register/", body, format="json")
        self.assertEqual(r.status_code, 400)
        m.assert_not_called()

    @override_settings(GOOGLE_OAUTH_CLIENT_ID="test-client")
    @mock.patch(SV + "id_token.verify_oauth2_token", return_value={"email": "g@example.com"})
    def test_social_refuses_string_false(self, _v):
        r = self.client.post("/api/v1/auth/social/google/", {"credential": "x", "age_confirmed": "false"}, format="json")
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.json()["code"], "age_confirmation_required")
        self.assertFalse(User.objects.filter(email="g@example.com").exists())


class CognitoRegisterFlagTests(AuthBase):
    @mock.patch(CV + "cognito_sign_up", return_value={"UserSub": "s", "CodeDeliveryDetails": {}})
    def test_register_succeeds_with_flag(self, m):
        body = {"email": "ok@example.com", "password": "Aa1!aaaa", "first_name": "O",
                "last_name": "K", "age_confirmed": True}
        r = self.client.post("/api/v1/auth/cognito/register/", body, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        m.assert_called_once()


class CognitoRegisterThenLoginTests(AuthBase):
    email = "reg@example.com"
    reg = {"email": "reg@example.com", "password": "Aa1!aaaa", "first_name": "R",
           "last_name": "G", "age_confirmed": True}

    def _register(self, body=None):
        return self.client.post("/api/v1/auth/cognito/register/", body or self.reg, format="json")

    def test_register_then_first_login_without_flag(self):
        with mock.patch(CV + "cognito_sign_up", return_value={"UserSub": "s", "CodeDeliveryDetails": {}}):
            self.assertEqual(self._register().status_code, 201)
        claims = {"email": self.email, "given_name": "R", "family_name": "G"}
        with mock.patch(CV + "cognito_initiate_auth", return_value={"AuthenticationResult": {"IdToken": "t"}}), \
                mock.patch(CV + "validate_cognito_token", return_value=claims):
            r = self.client.post("/api/v1/auth/cognito/login/",
                                 {"email": self.email, "password": PASSWORD}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertIsNotNone(User.objects.get(email=self.email).profile.age_confirmed_at)

    def _login(self, extra=None):
        claims = {"sub": "s", "email": self.email, "given_name": "R", "family_name": "G"}
        with mock.patch(CV + "cognito_initiate_auth", return_value={"AuthenticationResult": {"IdToken": "t"}}), \
                mock.patch(CV + "validate_cognito_token", return_value=claims):
            return self.client.post("/api/v1/auth/cognito/login/",
                                    dict({"email": self.email, "password": PASSWORD}, **(extra or {})),
                                    format="json")

    def test_first_login_reuses_row_and_keeps_stamp(self):
        from api.users.models import UserProfile
        with mock.patch(CV + "cognito_sign_up", return_value={"UserSub": "s", "CodeDeliveryDetails": {}}):
            self._register()
        user = User.objects.get(email=self.email)
        stamp = user.profile.age_confirmed_at
        self.assertIsNotNone(stamp)
        users_before, profiles_before = User.objects.count(), UserProfile.objects.count()
        self.assertEqual(self._login().status_code, 200)
        self.assertEqual(User.objects.count(), users_before)
        self.assertEqual(UserProfile.objects.count(), profiles_before)
        self.assertEqual(User.objects.get(pk=user.pk).profile.age_confirmed_at, stamp)

    def test_register_without_or_false_flag_never_calls_cognito(self):
        for extra in ({"age_confirmed": False}, {"age_confirmed": "false"}, {"age_confirmed": None}, "missing"):
            body = dict(self.reg)
            if extra == "missing":
                del body["age_confirmed"]
            else:
                body.update(extra)
            with mock.patch(CV + "cognito_sign_up") as m:
                r = self._register(body)
            self.assertEqual(r.status_code, 400, (extra, r.content))
            m.assert_not_called()
        self.assertFalse(User.objects.filter(email=self.email).exists())

    def test_local_create_failure_returns_clean_response_and_retry_is_4xx(self):
        with mock.patch(CV + "cognito_sign_up", return_value={"UserSub": "s", "CodeDeliveryDetails": {}}), \
                mock.patch(CV + "get_or_create_user_from_cognito", side_effect=RuntimeError("db down")):
            with self.assertLogs(CV.rstrip("."), level="ERROR") as logs:
                r = self._register()
        self.assertEqual(r.status_code, 202, r.content)
        self.assertNotIn(self.email, "".join(logs.output))
        self.assertFalse(User.objects.filter(email=self.email).exists())

        class Exists(Exception):
            response = {"Error": {"Code": "UsernameExistsException"}}

        with mock.patch(CV + "cognito_sign_up", side_effect=Exists("x")):
            r2 = self._register()
        self.assertEqual(r2.status_code, 400)
        # No row, new account: the first login without the flag is a clear 400 (not 500)...
        self.assertEqual(self._login().status_code, 400)
        self.assertFalse(User.objects.filter(email=self.email).exists())
        # ...and with the flag it completes, so the user is not stuck.
        self.assertEqual(self._login({"age_confirmed": True}).status_code, 200)
        self.assertIsNotNone(User.objects.get(email=self.email).profile.age_confirmed_at)

    def test_failed_sign_up_creates_no_local_row(self):
        with mock.patch(CV + "cognito_sign_up", side_effect=Exception("boom")):
            r = self._register()
        self.assertEqual(r.status_code, 400)
        self.assertFalse(User.objects.filter(email=self.email).exists())

    def test_repeated_register_makes_no_duplicate(self):
        with mock.patch(CV + "cognito_sign_up", return_value={"UserSub": "s", "CodeDeliveryDetails": {}}):
            self.assertEqual(self._register().status_code, 201)
            self.assertEqual(self._register().status_code, 201)
        self.assertEqual(User.objects.filter(email=self.email).count(), 1)


class GitHubAgeGateTests(AuthBase):
    url = "/api/v1/auth/social/github/"

    def _http(self):
        post = mock.Mock()
        post.json.return_value = {"access_token": "tok"}
        get = mock.Mock()
        get.json.return_value = {"email": "gh@example.com", "name": "Git Hub"}
        return post, get

    def _run(self, body):
        post, get = self._http()
        with override_settings(GITHUB_OAUTH_CLIENT_ID="id", GITHUB_OAUTH_CLIENT_SECRET="s"), \
                mock.patch(SV + "http_requests.post", return_value=post), \
                mock.patch(SV + "http_requests.get", return_value=get):
            return self.client.post(self.url, body, format="json")

    def test_new_account_without_flag_is_blocked(self):
        r = self._run({"code": "c"})
        self.assertEqual(r.status_code, 400, r.content)
        self.assertEqual(r.json()["code"], "age_confirmation_required")
        self.assertFalse(User.objects.filter(email="gh@example.com").exists())

    def test_new_account_with_flag_is_created_and_stamped(self):
        r = self._run({"code": "c", "age_confirmed": True})
        self.assertEqual(r.status_code, 200, r.content)
        self.assertIsNotNone(User.objects.get(email="gh@example.com").profile.age_confirmed_at)


class CognitoFirstSyncGateTests(AuthBase):
    url = "/api/v1/auth/cognito/login/"
    body = {"email": "new@example.com", "password": PASSWORD}
    claims = {"email": "new@example.com", "given_name": "N", "family_name": "U"}

    def _login(self, extra=None, claims=None):
        with mock.patch(CV + "cognito_initiate_auth", return_value={"AuthenticationResult": {"IdToken": "t"}}), \
                mock.patch(CV + "validate_cognito_token", return_value=claims or self.claims):
            return self.client.post(self.url, dict(self.body, **(extra or {})), format="json")

    # r3: no local row is judged by the Cognito UserCreateDate vs AGE_GATE_EFFECTIVE_AT.
    CUTOFF = "2026-12-10T00:00:00Z"
    BEFORE = datetime(2026, 12, 1, tzinfo=timezone.utc)
    AFTER = datetime(2026, 12, 11, tzinfo=timezone.utc)

    def _gated(self, created, cutoff=CUTOFF, extra=None, error=None):
        read = mock.patch(SVC + "cognito_user_create_date", side_effect=error) if error \
            else mock.patch(SVC + "cognito_user_create_date", return_value=created)
        with override_settings(AGE_GATE_EFFECTIVE_AT=cutoff), read:
            return self._login(extra)

    def _row(self):
        return User.objects.filter(email="new@example.com").first()

    def test_created_before_cutoff_logs_in_age_null(self):
        r = self._gated(self.BEFORE)
        self.assertEqual(r.status_code, 200, r.content)
        self.assertIsNone(self._row().profile.age_confirmed_at)
        self.assertIn("ecomm-auth", r.cookies)

    def test_created_after_cutoff_without_flag_is_blocked(self):
        r = self._gated(self.AFTER)
        self.assertEqual(r.status_code, 400, r.content)
        self.assertEqual(r.json()["code"], "age_confirmation_required")
        self.assertIsNone(self._row())
        self.assertNotIn("ecomm-auth", r.cookies)

    def test_created_after_cutoff_with_string_false_is_blocked(self):
        self.assertEqual(self._gated(self.AFTER, extra={"age_confirmed": "false"}).status_code, 400)
        self.assertIsNone(self._row())

    def test_created_after_cutoff_with_flag_is_stamped(self):
        r = self._gated(self.AFTER, extra={"age_confirmed": True})
        self.assertEqual(r.status_code, 200, r.content)
        self.assertIsNotNone(self._row().profile.age_confirmed_at)

    def test_cutoff_unset_fails_closed(self):
        for bad in ("", "not-a-date"):
            r = self._gated(self.BEFORE, cutoff=bad)
            self.assertEqual(r.status_code, 400, (bad, r.content))
        self.assertIsNone(self._row())

    def test_cognito_read_error_fails_closed(self):
        r = self._gated(None, error=RuntimeError("denied"))
        self.assertEqual(r.status_code, 400, r.content)
        self.assertIsNone(self._row())

    def test_direct_signup_after_cutoff_no_row_no_flag_is_blocked(self):
        # Public app client: SignUp called directly, our register view skipped.
        r = self._gated(self.AFTER)
        self.assertEqual(r.status_code, 400, r.content)
        self.assertIsNone(self._row())

    def test_user_and_profile_created_atomically(self):
        from api.users.models import UserProfile
        with mock.patch.object(UserProfile, "save", side_effect=RuntimeError("x")):
            with self.assertRaises(RuntimeError):
                from services.cognito_service import get_or_create_user_from_cognito
                get_or_create_user_from_cognito(self.claims, age_confirmed=True)
        self.assertFalse(User.objects.filter(email="new@example.com").exists())

    def test_new_learner_with_flag_is_created_and_stamped(self):
        r = self._login({"age_confirmed": True})
        self.assertEqual(r.status_code, 200, r.content)
        self.assertIsNotNone(User.objects.get(email="new@example.com").profile.age_confirmed_at)

    def test_existing_user_logs_in_without_flag(self):
        r = self._login(claims={"email": self.user.email})
        self.assertEqual(r.status_code, 200, r.content)
        self.assertIsNone(User.objects.get(pk=self.user.pk).profile.age_confirmed_at)
