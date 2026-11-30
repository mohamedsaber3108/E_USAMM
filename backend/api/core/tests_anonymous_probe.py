"""EDU-SEC-11 part 2: send an anonymous write to every API route.

Any route that does not answer 401/403 (or 404/405 for a route or method that is not there)
must be on the reviewed public-write list in tests_public_writes.py. This catches open
routes the static check misses (get_permissions overrides, plain Django views, composites).
"""

import re

from django.core.cache import cache
from django.test import TestCase, override_settings
from django.urls import URLPattern, URLResolver, get_resolver
from rest_framework.test import APIClient

from api.core.tests_public_writes import PUBLIC_WRITES

ALLOWED_CLOSED = {401, 403, 404, 405}
# 302: a Django page view that sends a stranger to the sign-in page (staff_member_required, schema behind login).
REDIRECT_TO_LOGIN = 302
# Service routes behind a shared key: closed to strangers; 503 when the key is not configured, 403 without the key.
KEY_GATED = {"CareerCourseListView": "X-Career-Key (CAREER_API_KEY)", "CareerEnrollmentLookupView": "X-Career-Key (CAREER_API_KEY)"}
CONVERTERS = {"int": "1", "slug": "x", "str": "x", "uuid": "00000000-0000-0000-0000-000000000000", "path": "x"}


def sample_path(pattern):
    p = pattern
    if "(?P<format>" in p or "\\.(?P" in p:
        return None  # format-suffix twins of other routes
    p = re.sub(r"<(?:(\w+):)?(\w+)>", lambda m: CONVERTERS.get(m.group(1) or "str", "x"), p)
    p = re.sub(r"\(\?P<\w+>[^)]*\)", "1", p)
    p = p.replace("^", "").replace("$", "").replace("\\", "")
    if any(ch in p for ch in "()[]*+?|"):
        return None
    return "/" + p.lstrip("/")


def api_routes():
    out = []

    def walk(patterns, prefix=""):
        for pat in patterns:
            if isinstance(pat, URLResolver):
                walk(pat.url_patterns, prefix + str(pat.pattern))
            elif isinstance(pat, URLPattern):
                full = prefix + str(pat.pattern)
                if not full.lstrip("^").startswith("api/"):
                    continue
                path = sample_path(full)
                if path:
                    cb = pat.callback
                    cls = getattr(cb, "cls", None) or getattr(cb, "view_class", None)
                    name = cls.__name__ if cls is not None else cb.__name__
                    if name == "WrappedAPIView":
                        name = cb.__name__
                    out.append((path, name))

    walk(get_resolver().url_patterns)
    return sorted(set(out))


@override_settings(CACHES={"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}, RATELIMIT_ENABLE=False)
class AnonymousWriteProbe(TestCase):
    def test_every_api_route_refuses_anonymous_writes_unless_reviewed(self):
        cache.clear()
        client = APIClient(raise_request_exception=False)
        open_routes = []
        routes = api_routes()
        self.assertGreater(len(routes), 100)
        for path, name in routes:
            if name in PUBLIC_WRITES or name in KEY_GATED:
                continue
            for method in ("post", "put", "patch", "delete"):
                resp = getattr(client, method)(path, {}, format="json")
                code = resp.status_code
                if code == REDIRECT_TO_LOGIN and "login" in resp.get("Location", ""):
                    continue
                if code not in ALLOWED_CLOSED:
                    open_routes.append(f"{method.upper()} {path} ({name}) -> {code}")
        self.assertEqual(open_routes, [], "anonymous writes reached these routes:\n" + "\n".join(open_routes))


class KeyGatedServiceRoutes(TestCase):
    @override_settings(CAREER_API_KEY="local-test-key-not-a-secret-0123456789abcdef", CACHES={"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}})
    def test_career_api_refuses_a_caller_without_the_key(self):
        client = APIClient()
        self.assertEqual(client.post("/api/v1/career-api/courses/", {}, format="json").status_code, 403)
        self.assertEqual(client.get("/api/v1/career-api/courses/").status_code, 403)


class MappedLoopback(TestCase):
    def test_ipv4_mapped_loopback_counts_as_the_trusted_proxy(self):
        from django.test import RequestFactory

        from api.core.decorators import client_ip
        req = RequestFactory().get("/", REMOTE_ADDR="::ffff:127.0.0.1", HTTP_X_REAL_IP="203.0.113.7")
        self.assertEqual(client_ip(req), "203.0.113.7")
        other = RequestFactory().get("/", REMOTE_ADDR="::ffff:198.51.100.20", HTTP_X_REAL_IP="203.0.113.7")
        self.assertEqual(client_ip(other), "::ffff:198.51.100.20")
