"""Tests for middleware.origin_check (T-33)."""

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
