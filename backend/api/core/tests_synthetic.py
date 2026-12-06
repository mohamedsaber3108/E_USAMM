"""Synthetic checks (P12 T5, T6). The HTTP session is faked: no real network."""
import io
from unittest import mock

import requests
from django.core.management import call_command
from django.test import SimpleTestCase, TestCase

from . import synthetic
from .models import AuditLogImmutableError, SyntheticCheckRun

BASE = "https://example.test"
HEALTH_OK = {"status": "healthy", "database": "connected", "migrations_pending": False}


ALLOW = {"SYNTHETIC_ALLOWED_HOSTS": "example.test"}


class FakeResponse:
    def __init__(self, status=200, body=None, location=None):
        self.status_code = status
        self._body = body
        self.headers = {"Location": location} if location else {}

    def json(self):
        if self._body is None:
            raise ValueError("no json")
        return self._body


class FakeSession:
    """Maps a path to a FakeResponse or an exception to raise. Unlisted paths answer 200."""

    def __init__(self, routes=None):
        self.routes = routes or {}
        self.calls = []
        self.max_redirects = None

    def request(self, method, url, **kwargs):
        path = url[len(BASE):]
        self.calls.append((method, path, kwargs))
        item = self.routes.get(path)
        if isinstance(item, Exception):
            raise item
        if item is not None:
            return item
        if path == "/api/v1/health/":
            return FakeResponse(200, HEALTH_OK)
        if path == "/api/v1/courses/":
            return FakeResponse(200, {"results": [{"slug": "intro-python"}]})
        if path == "/api/v1/auth/login/":
            return FakeResponse(400, {})
        if path == "/api/v1/admin/courses/":
            return FakeResponse(401, {})
        return FakeResponse(200, {})


def run(routes=None):
    session = FakeSession(routes)
    with mock.patch.dict("os.environ", ALLOW):
        rows = synthetic.run_checks(base_url=BASE, session=session)
    return {r.check_name: r for r in rows}, session


class SyntheticRunTests(TestCase):
    def test_all_pass(self):
        rows, session = run()
        self.assertEqual(
            set(rows),
            {"health", "courses_list", "course_detail", "categories", "bundles", "legal_page", "login_post", "admin_route"},
        )
        self.assertTrue(all(r.ok for r in rows.values()), {k: r.detail for k, r in rows.items()})
        self.assertEqual(SyntheticCheckRun.objects.count(), 8)
        self.assertIn(("GET", "/api/v1/courses/intro-python/"), [(c[0], c[1]) for c in session.calls])
        self.assertEqual(session.max_redirects, synthetic.MAX_REDIRECTS)

    def test_5xx_fails_that_check_only(self):
        rows, _ = run({"/api/v1/bundles/": FakeResponse(503)})
        self.assertFalse(rows["bundles"].ok)
        self.assertEqual(rows["bundles"].http_status, 503)
        self.assertTrue(rows["categories"].ok)

    def test_timeout(self):
        rows, _ = run({"/api/v1/categories/": requests.exceptions.ReadTimeout("slow https://x/?a=1")})
        self.assertFalse(rows["categories"].ok)
        self.assertIsNone(rows["categories"].http_status)
        self.assertIn("timeout", rows["categories"].detail)
        self.assertEqual(len(rows), 8)

    def test_redirect_loop_is_capped(self):
        rows, _ = run({"/api/v1/legal/policies/current/": requests.exceptions.TooManyRedirects("loop")})
        self.assertFalse(rows["legal_page"].ok)
        self.assertIn("redirect loop", rows["legal_page"].detail)

    def test_connection_error_does_not_stop_the_run(self):
        rows, _ = run({"/api/v1/health/": requests.exceptions.ConnectionError("down ?token=abc")})
        self.assertFalse(rows["health"].ok)
        self.assertNotIn("abc", rows["health"].detail)
        self.assertEqual(len(rows), 8)

    def test_health_body_rules(self):
        for body in (
            {"status": "healthy", "database": "error", "migrations_pending": False},
            {"status": "healthy", "database": "connected", "migrations_pending": True},
            {"status": "healthy", "database": "connected", "migrations_pending": None},
            {"status": "degraded", "database": "connected", "migrations_pending": False},
            {"status": "healthy", "database": "connected"},
        ):
            rows, _ = run({"/api/v1/health/": FakeResponse(200, body)})
            self.assertFalse(rows["health"].ok, body)
        rows, _ = run({"/api/v1/health/": FakeResponse(200, None)})
        self.assertFalse(rows["health"].ok)
        rows, _ = run({"/api/v1/health/": FakeResponse(503, HEALTH_OK)})
        self.assertFalse(rows["health"].ok)

    def test_login_post_sends_empty_body_and_only_5xx_fails(self):
        rows, session = run()
        post = [c for c in session.calls if c[0] == "POST"]
        self.assertEqual(len(post), 1)
        self.assertEqual(post[0][2]["json"], {})
        for status, ok in ((200, True), (400, True), (429, True), (499, True), (500, False), (502, False)):
            rows, _ = run({"/api/v1/auth/login/": FakeResponse(status)})
            self.assertEqual(rows["login_post"].ok, ok, status)

    def test_admin_route_statuses(self):
        for status, ok in ((200, False), (401, True), (403, True), (302, False), (404, False), (500, False), (503, False)):
            rows, _ = run({"/api/v1/admin/courses/": FakeResponse(status)})
            self.assertEqual(rows["admin_route"].ok, ok, status)

    def test_admin_route_anonymous_200_is_a_fail(self):
        rows, _ = run({"/api/v1/admin/courses/": FakeResponse(200, {"results": []})})
        self.assertFalse(rows["admin_route"].ok)

    def test_admin_route_5xx_is_a_fail(self):
        rows, _ = run({"/api/v1/admin/courses/": FakeResponse(500)})
        self.assertFalse(rows["admin_route"].ok)

    def test_off_site_redirect_is_a_fail(self):
        for target in ("https://evil.test/x", "//evil.test/x", "http://example.test.evil.test/"):
            rows, session = run({"/api/v1/bundles/": FakeResponse(302, location=target)})
            self.assertFalse(rows["bundles"].ok, target)
            self.assertIn("another host", rows["bundles"].detail)
            self.assertTrue(all(c[1].startswith("/") for c in session.calls))
        self.assertTrue(rows["categories"].ok)

    def test_same_host_redirect_is_followed(self):
        rows, session = run({"/api/v1/bundles/": FakeResponse(301, location="/api/v1/categories/")})
        self.assertTrue(rows["bundles"].ok)
        self.assertTrue(all(c[2].get("allow_redirects") is False for c in session.calls))

    def test_redirect_chain_is_capped(self):
        rows, _ = run({"/api/v1/bundles/": FakeResponse(302, location="/api/v1/bundles/")})
        self.assertFalse(rows["bundles"].ok)
        self.assertIn("redirect loop", rows["bundles"].detail)

    def test_course_detail_slug_inputs(self):
        # list as plain array works
        rows, session = run({"/api/v1/courses/": FakeResponse(200, [{"slug": "a-b"}])})
        self.assertIn("/api/v1/courses/a-b/", [c[1] for c in session.calls])
        # empty list, unsafe slug, junk shapes: detail is skipped, never requested
        for body in ({"results": []}, [], {"results": [{"slug": "../admin?x=1"}]}, {"results": [{"slug": 5}]}, {"results": ["x"]}, "oops", None):
            rows, session = run({"/api/v1/courses/": FakeResponse(200, body)})
            self.assertTrue(rows["course_detail"].ok)
            self.assertIn("skipped", rows["course_detail"].detail)
            self.assertEqual([c for c in session.calls if c[1].startswith("/api/v1/courses/") and c[1] != "/api/v1/courses/"], [])
        # list itself failing: detail skipped, list failed
        rows, _ = run({"/api/v1/courses/": FakeResponse(500)})
        self.assertFalse(rows["courses_list"].ok)
        self.assertIn("skipped", rows["course_detail"].detail)

    def test_detail_failure_is_recorded(self):
        rows, _ = run({"/api/v1/courses/intro-python/": FakeResponse(404)})
        self.assertFalse(rows["course_detail"].ok)

    def test_detail_is_truncated(self):
        long_body = {"status": "x" * 500}
        self.assertEqual(len(synthetic.clean_detail("a" * 500)), 200)
        row = SyntheticCheckRun.objects.create(check_name="t", ok=True, detail="b" * 500)
        row.refresh_from_db()
        self.assertEqual(len(row.detail), 200)
        self.assertTrue(long_body)

    def test_no_query_string_stored(self):
        for text in ("fail at /a?token=secret&b=2", "?x=1", "url https://h/p?q=1 more"):
            self.assertNotIn("?", synthetic.clean_detail(text))
            self.assertNotIn("=", synthetic.clean_detail(text))
        rows, _ = run({"/api/v1/bundles/": requests.exceptions.ConnectionError("https://h/b?key=zzz")})
        for row in SyntheticCheckRun.objects.all():
            self.assertNotIn("?", row.detail)
            self.assertNotIn("zzz", row.detail)

    def test_release_sha_is_stored(self):
        with mock.patch("api.core.views._deployed_commit", return_value="abc1234"):
            rows, _ = run()
        self.assertEqual({r.release_sha for r in rows.values()}, {"abc1234"})

    def test_rows_are_append_only(self):
        row = SyntheticCheckRun.objects.create(check_name="t", ok=True)
        row.ok = False
        with self.assertRaises(AuditLogImmutableError):
            row.save()
        with self.assertRaises(AuditLogImmutableError):
            SyntheticCheckRun.objects.update(ok=False)
        self.assertTrue(SyntheticCheckRun.objects.get(pk=row.pk).ok)

    def test_newest_first_ordering(self):
        a = SyntheticCheckRun.objects.create(check_name="a", ok=True)
        b = SyntheticCheckRun.objects.create(check_name="b", ok=True)
        self.assertEqual(list(SyntheticCheckRun.objects.all()), [b, a])


class BaseUrlTests(SimpleTestCase):
    def test_env_wins_and_path_is_dropped(self):
        with mock.patch.dict("os.environ", {"SYNTHETIC_BASE_URL": "https://a.test/x?y=1"}):
            self.assertEqual(synthetic.get_base_url(), "https://a.test")

    def test_falls_back_to_site_url_setting(self):
        with mock.patch.dict("os.environ", {"SYNTHETIC_BASE_URL": ""}), self.settings(SITE_URL="https://b.test"):
            self.assertEqual(synthetic.get_base_url(), "https://b.test")

    def test_refuses_when_nothing_usable(self):
        env = {"SYNTHETIC_BASE_URL": "", "FRONTEND_URL": ""}
        for site in ("", "/", "ftp://x.test", "not a url"):
            with mock.patch.dict("os.environ", env), self.settings(SITE_URL=site):
                with self.assertRaises(synthetic.SyntheticConfigError):
                    synthetic.get_base_url()


class AllowedHostTests(TestCase):
    def test_unknown_host_refuses_and_stores_nothing(self):
        session = FakeSession()
        with mock.patch.dict("os.environ", {"SYNTHETIC_ALLOWED_HOSTS": "other.test"}):
            with self.assertRaises(synthetic.SyntheticConfigError):
                synthetic.run_checks(base_url=BASE, session=session)
        self.assertEqual(session.calls, [])
        self.assertEqual(SyntheticCheckRun.objects.count(), 0)

    def test_falls_back_to_allowed_hosts_setting(self):
        with mock.patch.dict("os.environ", {"SYNTHETIC_ALLOWED_HOSTS": ""}):
            with self.settings(ALLOWED_HOSTS=["example.test"]):
                self.assertEqual(synthetic.check_allowed_host(BASE), "example.test")
            with self.settings(ALLOWED_HOSTS=[".test"]):
                self.assertEqual(synthetic.check_allowed_host(BASE), "example.test")
            for hosts in (["*"], ["other.test"], []):
                with self.settings(ALLOWED_HOSTS=hosts):
                    with self.assertRaises(synthetic.SyntheticConfigError):
                        synthetic.check_allowed_host(BASE)


class CommandTests(TestCase):
    def call(self, session):
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.dict("os.environ", {"SYNTHETIC_BASE_URL": BASE, **ALLOW}), \
                mock.patch("api.core.synthetic.requests.Session", return_value=session):
            try:
                call_command("run_synthetic_checks", stdout=out, stderr=err)
                code = 0
            except SystemExit as exc:
                code = exc.code
        return code, out.getvalue(), err.getvalue()

    def test_exit_0_when_all_pass(self):
        code, out, _ = self.call(FakeSession())
        self.assertEqual(code, 0)
        self.assertIn("8 ok, 0 failed", out)

    def test_exit_1_on_a_fail(self):
        code, out, _ = self.call(FakeSession({"/api/v1/bundles/": FakeResponse(500)}))
        self.assertEqual(code, 1)
        self.assertIn("FAIL bundles", out)

    def test_exit_1_without_base_url(self):
        err = io.StringIO()
        with mock.patch.dict("os.environ", {"SYNTHETIC_BASE_URL": "", "FRONTEND_URL": ""}), self.settings(SITE_URL="/"):
            with self.assertRaises(SystemExit) as cm:
                call_command("run_synthetic_checks", stdout=io.StringIO(), stderr=err)
        self.assertEqual(cm.exception.code, 1)
        self.assertIn("REFUSED", err.getvalue())
        self.assertEqual(SyntheticCheckRun.objects.count(), 0)
