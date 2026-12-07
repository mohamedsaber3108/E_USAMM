"""Hidden Django admin under production-like settings.

The emergency path is an SSH tunnel to 127.0.0.1:8002, opened in the browser as
http://localhost:8002/django-admin/. It must work with the production host list,
SSL redirect and secure cookies, and the public path must stay 404.
"""
import importlib
import os
from unittest import mock

from django.test import Client, SimpleTestCase, TestCase, override_settings

PUBLIC_HOST = "edu.usamif.com"


def production_values():
    """Load config.settings.production in isolation and return the values the tests rely on."""
    env = {
        "SECRET_KEY": "local-test-only-not-secret",
        "POSTGRES_PASSWORD": "local-test-only",
        "ALLOWED_HOSTS": PUBLIC_HOST,
    }
    base = importlib.import_module("config.settings.base")
    # production.py updates these shared dicts in place; put them back afterwards.
    saved = {name: dict(getattr(base, name)) for name in ("SIMPLE_JWT", "REST_AUTH")}
    try:
        with mock.patch.dict(os.environ, env):
            mod = importlib.reload(importlib.import_module("config.settings.production"))
    finally:
        for name, value in saved.items():
            getattr(base, name).clear()
            getattr(base, name).update(value)
    return {
        "ALLOWED_HOSTS": mod.ALLOWED_HOSTS,
        "SECURE_SSL_REDIRECT": mod.SECURE_SSL_REDIRECT,
        "SECURE_PROXY_SSL_HEADER": mod.SECURE_PROXY_SSL_HEADER,
        "SECURE_REDIRECT_EXEMPT": mod.SECURE_REDIRECT_EXEMPT,
        "SESSION_COOKIE_SECURE": mod.SESSION_COOKIE_SECURE,
        "CSRF_COOKIE_SECURE": mod.CSRF_COOKIE_SECURE,
        "CSRF_TRUSTED_ORIGINS": mod.CSRF_TRUSTED_ORIGINS,
    }


class ProductionSettingsValues(SimpleTestCase):
    def test_public_site_keeps_ssl_redirect_and_proxy_header(self):
        v = production_values()
        self.assertTrue(v["SECURE_SSL_REDIRECT"])
        self.assertEqual(v["SECURE_PROXY_SSL_HEADER"], ("HTTP_X_FORWARDED_PROTO", "https"))
        self.assertTrue(v["SESSION_COOKIE_SECURE"])
        self.assertTrue(v["CSRF_COOKIE_SECURE"])
        self.assertEqual(v["SECURE_REDIRECT_EXEMPT"], [r"^django-admin(/|$)"])

    def test_tunnel_hosts_and_origins_added_public_host_kept(self):
        v = production_values()
        self.assertEqual(v["ALLOWED_HOSTS"], [PUBLIC_HOST, "localhost", "127.0.0.1"])
        self.assertIn("http://localhost:8002", v["CSRF_TRUSTED_ORIGINS"])
        self.assertIn("http://127.0.0.1:8002", v["CSRF_TRUSTED_ORIGINS"])


class HiddenAdminUnderProductionSettings(TestCase):
    def setUp(self):
        v = production_values()
        ctx = override_settings(**v)
        ctx.enable()
        self.addCleanup(ctx.disable)

    def get(self, path, host, **extra):
        return Client().get(path, HTTP_HOST=host, **extra)

    def test_loopback_localhost_reaches_admin_login(self):
        for host in ("localhost:8002", "127.0.0.1:8002"):
            r = self.get("/django-admin/", host, REMOTE_ADDR="127.0.0.1")
            self.assertEqual(r.status_code, 302, host)
            self.assertIn("/django-admin/login/", r["Location"], host)
            r = self.get("/django-admin/login/", host, REMOTE_ADDR="127.0.0.1")
            self.assertEqual(r.status_code, 200, host)

    def test_loopback_ipv6_reaches_admin_login(self):
        r = self.get("/django-admin/login/", "localhost:8002", REMOTE_ADDR="::1")
        self.assertEqual(r.status_code, 200)

    def test_forwarded_for_header_stays_404(self):
        for host in ("localhost:8002", PUBLIC_HOST):
            r = self.get(
                "/django-admin/login/", host, REMOTE_ADDR="127.0.0.1", HTTP_X_FORWARDED_FOR="203.0.113.9"
            )
            self.assertEqual(r.status_code, 404, host)

    def test_public_host_from_non_loopback_stays_404(self):
        for path in ("/django-admin", "/django-admin/", "/django-admin/login/"):
            r = self.get(path, PUBLIC_HOST, REMOTE_ADDR="203.0.113.9", HTTP_X_FORWARDED_PROTO="https")
            self.assertEqual(r.status_code, 404, path)

    def test_non_loopback_with_localhost_host_stays_404(self):
        r = self.get("/django-admin/login/", "localhost:8002", REMOTE_ADDR="203.0.113.9")
        self.assertEqual(r.status_code, 404)

    def test_public_site_still_redirects_plain_http(self):
        r = self.get("/api/v1/health/", PUBLIC_HOST, REMOTE_ADDR="203.0.113.9")
        self.assertEqual(r.status_code, 301)
        self.assertTrue(r["Location"].startswith("https://"))
