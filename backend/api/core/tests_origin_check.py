"""Tests for middleware.origin_check (T-33)."""

from django.conf import settings
from django.test import Client, TestCase, override_settings

from middleware.origin_check import parse_mode

GOOD = "https://edu.usamif.com"
EVIL = "https://evil.usamif.com"
TRUSTED = [GOOD, "https://eusam.com"]
CHAT = "/api/v1/admin/chat/"
WRITE = "/api/v1/auth/logout/"
WEBHOOK = "/api/v1/payments/webhook/manual/"
LOGGER = "security.origin_check"


def client_with_cookie(name="ecomm-auth"):
    c = Client()
    c.cookies[name] = "x"
    return c


@override_settings(ORIGIN_CHECK_MODE="enforce", CSRF_TRUSTED_ORIGINS=TRUSTED)
class EnforceModeTests(TestCase):
    def post(self, path=WRITE, cookie="ecomm-auth", **headers):
        return client_with_cookie(cookie).post(path, data={}, **headers) if cookie else Client().post(path, data={}, **headers)

    def test_foreign_origin_with_jwt_cookie_is_refused(self):
        r = self.post(HTTP_ORIGIN=EVIL)
        self.assertEqual(r.status_code, 403)
        self.assertEqual(r.json(), {"code": "cross_site_refused"})

    def test_foreign_origin_with_session_cookie_is_refused(self):
        r = self.post(cookie="sessionid", HTTP_ORIGIN=EVIL)
        self.assertEqual(r.status_code, 403)

    def test_real_frontend_origin_passes(self):
        r = self.post(HTTP_ORIGIN=GOOD)
        self.assertNotEqual(r.status_code, 403)

    def test_origin_null_is_refused(self):
        self.assertEqual(self.post(HTTP_ORIGIN="null").status_code, 403)

    def test_foreign_origin_is_not_rescued_by_good_referer(self):
        r = self.post(HTTP_ORIGIN=EVIL, HTTP_REFERER=GOOD + "/page")
        self.assertEqual(r.status_code, 403)

    def test_webhook_is_not_blocked(self):
        r = self.post(path=WEBHOOK, HTTP_ORIGIN=EVIL)
        self.assertNotEqual(r.status_code, 403)

    def test_admin_chat_with_foreign_origin_is_refused(self):
        r = self.post(path=CHAT, cookie="sessionid", HTTP_ORIGIN=EVIL)
        self.assertEqual(r.status_code, 403)
        self.assertEqual(r.json(), {"code": "cross_site_refused"})

    def test_no_cookie_is_not_checked(self):
        with self.assertNoLogs(LOGGER, level="WARNING"):
            self.post(cookie=None, HTTP_ORIGIN=EVIL)

    def test_get_is_not_checked(self):
        r = client_with_cookie().get("/api/v1/health/", HTTP_ORIGIN=EVIL)
        self.assertNotEqual(r.status_code, 403)

    def test_put_patch_delete_are_checked(self):
        for method in ("put", "patch", "delete"):
            r = getattr(client_with_cookie(), method)(WRITE, HTTP_ORIGIN=EVIL)
            self.assertEqual(r.status_code, 403, method)

    def test_referer_fallback(self):
        self.assertNotEqual(self.post(HTTP_REFERER=GOOD + "/a/b").status_code, 403)
        self.assertEqual(self.post(HTTP_REFERER=EVIL + "/a").status_code, 403)
        self.assertEqual(self.post(HTTP_REFERER="garbage").status_code, 403)

    def test_sec_fetch_site_rules(self):
        self.assertNotEqual(self.post(HTTP_SEC_FETCH_SITE="same-origin").status_code, 403)
        self.assertNotEqual(self.post(HTTP_SEC_FETCH_SITE="none").status_code, 403)
        self.assertEqual(self.post(HTTP_SEC_FETCH_SITE="same-site").status_code, 403)
        self.assertEqual(self.post(HTTP_SEC_FETCH_SITE="cross-site").status_code, 403)

    def test_no_origin_no_referer_no_header_is_refused(self):
        self.assertEqual(self.post().status_code, 403)


@override_settings(ORIGIN_CHECK_MODE="log", CSRF_TRUSTED_ORIGINS=TRUSTED)
class LogModeTests(TestCase):
    def test_foreign_origin_passes_and_logs_one_line(self):
        with self.assertLogs(LOGGER, level="WARNING") as cm:
            r = client_with_cookie().post(WRITE, data={}, HTTP_ORIGIN=EVIL)
        self.assertNotEqual(r.status_code, 403)
        self.assertEqual(len(cm.records), 1)
        line = cm.output[0]
        self.assertIn("evil.usamif.com", line)
        self.assertIn(WRITE, line)
        self.assertNotIn("ecomm-auth", line)

    def test_good_origin_logs_nothing(self):
        with self.assertNoLogs(LOGGER, level="WARNING"):
            client_with_cookie().post(WRITE, data={}, HTTP_ORIGIN=GOOD)

    def test_webhook_logs_nothing_in_log_mode(self):
        with self.assertNoLogs(LOGGER, level="WARNING"):
            client_with_cookie().post(WEBHOOK, data={}, HTTP_ORIGIN=EVIL)

    def test_missing_trusted_origins_setting_does_not_500(self):
        del settings.CSRF_TRUSTED_ORIGINS
        self.assertFalse(hasattr(settings, "CSRF_TRUSTED_ORIGINS"))
        r = client_with_cookie().post(WRITE, data={}, HTTP_ORIGIN=GOOD)
        self.assertNotIn(r.status_code, (403, 500))

    def test_missing_rest_auth_setting_does_not_500(self):
        del settings.REST_AUTH
        r = client_with_cookie("sessionid").post(WRITE, data={}, HTTP_ORIGIN=GOOD)
        self.assertNotIn(r.status_code, (403, 500))

    def test_logged_path_has_no_query_or_control_characters(self):
        with self.assertLogs(LOGGER, level="WARNING") as cm:
            client_with_cookie().post(WRITE + "%0Afake-line?secret=1", data={}, HTTP_ORIGIN=EVIL)
        line = cm.output[0]
        self.assertNotIn("\n", line)
        self.assertNotIn("secret", line)

    def test_logged_path_is_capped(self):
        with self.assertLogs(LOGGER, level="WARNING") as cm:
            client_with_cookie().post("/" + "a" * 1000, data={}, HTTP_ORIGIN=EVIL)
        self.assertLess(len(cm.output[0]), 400)


@override_settings(ORIGIN_CHECK_MODE="enforce", CSRF_TRUSTED_ORIGINS=TRUSTED)
class OriginShapeTests(TestCase):
    def post(self, origin):
        return client_with_cookie().post(WRITE, data={}, HTTP_ORIGIN=origin)

    def test_http_scheme_is_refused(self):
        self.assertEqual(self.post("http://edu.usamif.com").status_code, 403)

    def test_other_port_is_refused(self):
        self.assertEqual(self.post("https://edu.usamif.com:8443").status_code, 403)

    def test_upper_case_host_passes(self):
        self.assertNotEqual(self.post("https://EDU.usamif.com").status_code, 403)

    def test_unknown_mode_acts_as_log(self):
        with override_settings(ORIGIN_CHECK_MODE="enforced"):
            with self.assertLogs(LOGGER, level="WARNING"):
                r = self.post(EVIL)
        self.assertNotEqual(r.status_code, 403)


@override_settings(ORIGIN_CHECK_MODE="off", CSRF_TRUSTED_ORIGINS=TRUSTED)
class OffModeTests(TestCase):
    def test_off_skips_check_and_log(self):
        with self.assertNoLogs(LOGGER, level="WARNING"):
            r = client_with_cookie().post(WRITE, data={}, HTTP_ORIGIN=EVIL)
        self.assertNotEqual(r.status_code, 403)


class ParseModeTests(TestCase):
    def test_parse_mode(self):
        self.assertEqual(parse_mode("enforce"), "enforce")
        self.assertEqual(parse_mode(" OFF "), "off")
        self.assertEqual(parse_mode("log"), "log")
        for bad in (None, "", "yes", "1", "enforced"):
            self.assertEqual(parse_mode(bad), "log")
