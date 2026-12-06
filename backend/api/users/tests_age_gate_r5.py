"""18+ gate, review round 5: COGNITO_REQUIRE_EMAIL_VERIFIED setting."""
import importlib
import os
from unittest import mock

from django.core.cache import cache
from django.test import override_settings

from api.users.tests_age_gate_r4 import EmailVerifiedTests as _R4


class RequireEmailVerifiedSettingTests(_R4):
    """Reuse the r4 login helper; run only the tests below."""

    def test_on_refuses_unverified(self):
        cache.clear()
        with override_settings(COGNITO_REQUIRE_EMAIL_VERIFIED=True):
            r = self._login({"email": self.user.email, "email_verified": False})
        self.assertEqual(r.status_code, 403, r.content)

    def test_off_allows_unverified_login(self):
        cache.clear()
        with override_settings(COGNITO_REQUIRE_EMAIL_VERIFIED=False):
            r = self._login({"email": self.user.email})
        self.assertEqual(r.status_code, 200, r.content)

    def test_off_allows_unverified_on_mfa_path(self):
        with override_settings(COGNITO_REQUIRE_EMAIL_VERIFIED=False):
            r = self._login({"email": self.user.email, "email_verified": False},
                            url="/api/v1/auth/cognito/mfa/verify/",
                            body={"session": "s", "code": "123456", "email": self.user.email})
        self.assertEqual(r.status_code, 200, r.content)

    def test_env_parsing(self):
        from config.settings import base
        for value, expected in ((None, True), ("", True), ("true", True), ("1", True),
                                ("false", False), ("FALSE", False), ("0", False), ("no", False)):
            env = {k: v for k, v in os.environ.items() if k != "COGNITO_REQUIRE_EMAIL_VERIFIED"}
            if value is not None:
                env["COGNITO_REQUIRE_EMAIL_VERIFIED"] = value
            with mock.patch.dict(os.environ, env, clear=True):
                importlib.reload(base)
                self.assertIs(base.COGNITO_REQUIRE_EMAIL_VERIFIED, expected, value)
        importlib.reload(base)


# The inherited r4 tests would run twice; keep this module to its own cases.
for _name in ("test_unverified_email_is_refused_no_match_no_create",
              "test_unverified_email_is_refused_on_mfa_path", "test_verified_email_logs_in"):
    setattr(RequireEmailVerifiedSettingTests, _name, None)
