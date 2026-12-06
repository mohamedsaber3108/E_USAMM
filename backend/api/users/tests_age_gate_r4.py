"""18+ gate, review round 4: register is create-only, email_verified required."""
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import override_settings

from api.users.tests_auth import AuthBase, CV, PASSWORD

User = get_user_model()
SVC = "services.cognito_service."


class RegisterCreateOnlyTests(AuthBase):
    def test_register_with_victim_email_does_not_rename_existing_row(self):
        victim = User.objects.create_user(email="victim@example.com", password=PASSWORD,
                                          first_name="A", last_name="B")
        body = {"email": "victim@example.com", "password": "Aa1!aaaa", "first_name": "X",
                "last_name": "Y", "age_confirmed": True}
        with mock.patch(CV + "cognito_sign_up", return_value={"UserSub": "s", "CodeDeliveryDetails": {}}):
            r = self.client.post("/api/v1/auth/cognito/register/", body, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        victim.refresh_from_db()
        self.assertEqual((victim.first_name, victim.last_name), ("A", "B"))
        self.assertIsNone(victim.profile.age_confirmed_at)


class EmailVerifiedTests(AuthBase):
    """validate_cognito_token (services/cognito_service.py) requires email_verified."""

    def _login(self, claims, url="/api/v1/auth/cognito/login/", body=None):
        payload = {"jwt.get_unverified_headers": {"kid": "k"}}
        with mock.patch(SVC + "COGNITO_USER_POOL_ID", "pool"), \
                mock.patch(SVC + "COGNITO_APP_CLIENT_ID", "client"), \
                mock.patch(SVC + "jwt.get_unverified_headers", return_value=payload["jwt.get_unverified_headers"]), \
                mock.patch(SVC + "_get_jwks", return_value=[{"kid": "k"}]), \
                mock.patch(SVC + "jwt.decode", return_value=dict(claims, token_use="id")), \
                mock.patch(CV + "cognito_initiate_auth", return_value={"AuthenticationResult": {"IdToken": "t"}}), \
                mock.patch(CV + "cognito_respond_to_mfa_challenge",
                           return_value={"AuthenticationResult": {"IdToken": "t"}}):
            return self.client.post(url, body or {"email": claims["email"], "password": PASSWORD}, format="json")

    def test_unverified_email_is_refused_no_match_no_create(self):
        for extra in ({"email_verified": False}, {"email_verified": "false"}, {}):
            for email in (self.user.email, "newbie@example.com"):
                cache.clear()  # login is limited to 5/min per IP
                r = self._login(dict({"email": email, "given_name": "Z", "family_name": "Z"}, **extra),
                                body={"email": email, "password": PASSWORD, "age_confirmed": True})
                self.assertEqual(r.status_code, 403, (extra, email, r.content))
                self.assertNotIn("ecomm-auth", r.cookies)
        self.assertFalse(User.objects.filter(email="newbie@example.com").exists())
        self.user.refresh_from_db()
        self.assertEqual(self.user.first_name, "Lea")

    def test_unverified_email_is_refused_on_mfa_path(self):
        r = self._login({"email": self.user.email, "email_verified": False},
                        url="/api/v1/auth/cognito/mfa/verify/",
                        body={"session": "s", "code": "123456", "email": self.user.email})
        self.assertEqual(r.status_code, 403, r.content)
        self.assertNotIn("ecomm-auth", r.cookies)

    def test_verified_email_logs_in(self):
        for flag in (True, "true"):
            r = self._login({"email": self.user.email, "email_verified": flag})
            self.assertEqual(r.status_code, 200, (flag, r.content))


class FlagPathAndWarningTests(AuthBase):
    claims = {"email": "flag@example.com", "given_name": "F", "family_name": "G"}

    def test_flag_path_makes_no_cognito_read(self):
        with mock.patch(SVC + "_get_cognito_client") as client, \
                mock.patch(CV + "cognito_initiate_auth", return_value={"AuthenticationResult": {"IdToken": "t"}}), \
                mock.patch(CV + "validate_cognito_token", return_value=self.claims):
            r = self.client.post("/api/v1/auth/cognito/login/",
                                 {"email": "flag@example.com", "password": PASSWORD, "age_confirmed": True},
                                 format="json")
        self.assertEqual(r.status_code, 200, r.content)
        client.assert_not_called()
        client.return_value.admin_get_user.assert_not_called()

    def test_unset_cutoff_logs_warning(self):
        from services.cognito_service import _created_before_age_gate
        with override_settings(AGE_GATE_EFFECTIVE_AT=""), \
                mock.patch(SVC + "cognito_user_create_date") as read, \
                self.assertLogs("services.cognito_service", level="WARNING") as logs:
            self.assertFalse(_created_before_age_gate(self.claims, "flag@example.com"))
        self.assertIn("AGE_GATE_EFFECTIVE_AT", "".join(logs.output))
        read.assert_not_called()
