"""EDU-SEC-11 part 2: send an anonymous write to every route.

Every URL pattern is accounted for: probed with POST, PUT, PATCH and DELETE (API routes,
Django admin, page views), a format-suffix twin of a probed route, or a DEBUG-only mount.
A probed route must answer 401/403/405, a 404 from the resolver, or a redirect to sign-in,
unless that exact view and method are on a reviewed public-write list. This catches open
routes the static check in tests_public_writes.py misses (get_permissions overrides, plain
Django views, composites).
"""

import itertools
import re
from urllib.parse import urlparse

from django.core.cache import cache
from django.test import TestCase, override_settings
from django.urls import Resolver404, URLPattern, URLResolver, get_resolver, resolve
from rest_framework.test import APIClient

from api.core.tests_public_writes import PUBLIC_WRITE_METHODS, PUBLIC_WRITES

WRITE_METHODS = ("post", "put", "patch", "delete")
ALLOWED_CLOSED = {401, 403, 405}
# Service routes behind a shared key: 403 without the right key, 503 when the key is not configured.
KEY_GATED = {
    "api.courses.views_career_api.CareerCourseListView": "X-Career-Key (CAREER_API_KEY)",
    "api.courses.views_career_api.CareerEnrollmentLookupView": "X-Career-Key (CAREER_API_KEY)",
}
# The probe runs with a key configured, so it reaches the real key check (not the 503 "off" path).
KEY_GATED_CLOSED = {403, 405}
PROBE_KEY = "local-test-key-not-a-secret-0123456789abcdef"
# Reviewed public writes outside api/ (PUBLIC_WRITES covers the API views by class name).
# qualname: (methods a stranger may use, extra status codes allowed for the other write methods, reason)
PAGE_PUBLIC_WRITES = {
    "django.views.i18n.set_language": ({"POST"}, {302}, "POST sets the language cookie (CSRF applies); other methods only redirect"),
    "django.contrib.sitemaps.views.sitemap": ({"POST", "PUT", "PATCH", "DELETE"}, set(),
                                              "read only and method-agnostic: renders the same public XML for any method"),
    "django.contrib.admin.sites.login": ({"POST", "PUT"}, set(), "the admin sign-in form; Django FormView runs PUT as POST"),
    "django.contrib.admin.sites.logout": ({"POST"}, {302}, "signing out; a stranger has no session to end"),
}
# Routes no request can reach: an earlier pattern matches their URL first, so the winning view
# is what answers (and is probed). Listed so a newly shadowed route fails the test and is looked at.
KNOWN_SHADOWED = {
    "django-admin/django_rq/dashboard/",
    "api/v1/domains/with-categories/",
    "api/v1/courses/feed/",
    "api/v1/courses/generate-ai/",
    "api/v1/simulations/recommendation-reasons/",
    "api/v1/bundles/",
}
# Mounted by config/urls.py only when DEBUG is on and silk is installed; never in production.
DEBUG_ONLY_NAMESPACES = {"silk"}
# A redirect counts as closed only when it goes to one of these sign-in pages (exact path).
LOGIN_PATHS = {"/django-admin/login/", "/accounts/login/"}
CONVERTERS = {"int": "1", "slug": "x", "str": "x", "uuid": "00000000-0000-0000-0000-000000000000", "path": "x"}
GROUP = re.compile(r"\(\?P<\w+>((?:[^()]|\([^()]*\))*)\)\??")

FORMAT_SUFFIX = object()  # marker: a format-suffix twin of another route


ALT_CONVERTERS = {"int": "2", "slug": "probe-y", "str": "probe-y", "uuid": "11111111-1111-1111-1111-111111111111",
                  "path": "probe-y"}


def _group_samples(body):
    """Values to try for one regex group: the first literal alternative, else "1", "x", then "probe-y"."""
    first = body.split("|")[0]
    if first and re.fullmatch(r"[\w-]+", first):
        return [first]
    return ["1", "x", "probe-y"]


def sample_paths(pattern):
    """Candidate sample URLs for a pattern, FORMAT_SUFFIX, or [] when none can be built."""
    if "(?P<format>" in pattern or "<drf_format_suffix:" in pattern:
        return FORMAT_SUFFIX
    groups = [m for m in GROUP.finditer(pattern)]
    choices = [_group_samples(m.group(1)) for m in groups] or [[]]
    out = []
    for combo in itertools.product(*choices) if groups else [()]:
        p, last = "", 0
        for m, val in zip(groups, combo):
            p += pattern[last:m.start()] + val
            last = m.end()
        p += pattern[last:]
        # Converters after regex groups: "(?P<pk>[^/.]+)" also contains "<pk>".
        # A second value set, so a route an earlier pattern catches only for "1"/"x" is still reached.
        for table in (CONVERTERS, ALT_CONVERTERS):
            q = re.sub(r"<(?:(\w+):)?(\w+)>", lambda m, table=table: table.get(m.group(1) or "str", "x"), p)
            q = q.replace("^", "").replace("$", "").replace("\\", "").replace("/?", "/")
            if any(ch in q for ch in "()[]*+?|"):
                continue
            q = "/" + q.lstrip("/")
            if q not in out:
                out.append(q)
    return out


def sample_path(pattern):
    paths = sample_paths(pattern)
    if paths is FORMAT_SUFFIX:
        return FORMAT_SUFFIX
    return paths[0] if paths else None


def _qualname(cb):
    cls = getattr(cb, "cls", None) or getattr(cb, "view_class", None)
    name = cls.__name__ if cls is not None else cb.__name__
    if name == "WrappedAPIView":
        name = cb.__name__
    module = cls.__module__ if cls is not None else cb.__module__
    return f"{module}.{name}"


def all_routes():
    """Every URLPattern as dict(full, callback, qualname, namespace)."""
    out = []

    def walk(patterns, prefix="", ns=None):
        for pat in patterns:
            if isinstance(pat, URLResolver):
                walk(pat.url_patterns, prefix + str(pat.pattern), pat.namespace or ns)
            elif isinstance(pat, URLPattern):
                out.append({"full": prefix + str(pat.pattern), "callback": pat.callback,
                            "qualname": _qualname(pat.callback), "namespace": ns})

    walk(get_resolver().url_patterns)
    return out


def plan_probe():
    """Split every route into probed / suffix twins / debug-only / shadowed / unbuilt / unrouted."""
    probed, suffix, debug_only, shadowed, unbuilt, unrouted = [], [], [], [], [], []
    for r in all_routes():
        if r["namespace"] in DEBUG_ONLY_NAMESPACES:
            debug_only.append(r)
            continue
        paths = sample_paths(r["full"])
        if paths is FORMAT_SUFFIX:
            suffix.append(r)
            continue
        if not paths:
            unbuilt.append(r["full"])
            continue
        hit, winner = None, None
        for path in paths:
            try:
                match = resolve(path)
            except Resolver404:
                continue
            if match.func is r["callback"]:
                hit = path
                break
            winner = winner or (path, match.func)
        if hit is not None:
            probed.append(dict(r, path=hit))
        elif winner is not None:
            shadowed.append(dict(r, path=winner[0], winner=winner[1]))
        else:
            unrouted.append(f'{r["full"]} (tried {paths})')
    return probed, suffix, debug_only, shadowed, unbuilt, unrouted


def reviewed_methods(qualname):
    """(write methods a reviewed view may accept from a stranger, extra codes allowed for the rest)."""
    if qualname in PAGE_PUBLIC_WRITES:
        public, extra, _ = PAGE_PUBLIC_WRITES[qualname]
        return public, extra
    name = qualname.rsplit(".", 1)[1]
    if name in PUBLIC_WRITES:
        return PUBLIC_WRITE_METHODS.get(name, {"POST"}), set()
    return set(), set()


@override_settings(CACHES={"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}, RATELIMIT_ENABLE=False)
class AnonymousWriteProbe(TestCase):
    def test_every_route_is_accounted_for(self):
        routes = all_routes()
        probed, suffix, debug_only, shadowed, unbuilt, unrouted = plan_probe()
        self.assertEqual(unbuilt, [], "routes the probe could not build a sample path for")
        self.assertEqual(unrouted, [], "sample paths that do not route at all (never really probed)")
        self.assertEqual(sorted(r["full"] for r in shadowed), sorted(KNOWN_SHADOWED), "shadowed routes changed")
        self.assertEqual(len(probed) + len(suffix) + len(debug_only) + len(shadowed), len(routes))
        probed_callbacks = {id(r["callback"]) for r in probed}
        unprobed_winners = [r["full"] for r in shadowed if id(r["winner"]) not in probed_callbacks]
        self.assertEqual(unprobed_winners, [], "the view that answers a shadowed URL is not probed")
        # A twin counts when its plain route is probed, or shadowed by a view that is probed.
        covered = probed_callbacks | {id(r["callback"]) for r in shadowed}
        orphans = [r["full"] for r in suffix if id(r["callback"]) not in covered]
        self.assertEqual(orphans, [], "format-suffix routes whose plain twin is not probed")

    def test_reviewed_names_match_one_view_each(self):
        # PUBLIC_WRITES is keyed by class name; a second view with the same name must not ride on it.
        # Compared by the view object itself (class, or function for plain views), not by the name text.
        views = {}
        for r in all_routes():
            name = r["qualname"].rsplit(".", 1)[1]
            if name in PUBLIC_WRITES:
                cb = r["callback"]
                cls = getattr(cb, "cls", None) or getattr(cb, "view_class", None)
                views.setdefault(name, {})[id(cls or cb)] = r["qualname"]
        shared = {k: sorted(v.values()) for k, v in views.items() if len(v) > 1}
        self.assertEqual(shared, {}, "a reviewed public-write name is used by more than one view")

    # SIM_ENGINE_V2_ENABLED on: with the flag off the sim v2 routes answer 404 before any permission
    # check, which would hide whether they refuse strangers. On, they must answer 401/403.
    # PRACTICE_V2_ENABLED on for the same reason: off, the practice v2 routes answer 404 first.
    # SIM_V3_KINDS_ENABLED on too: the stakeholder routes answer 404 first when it is off.
    @override_settings(CAREER_API_KEY=PROBE_KEY, SIM_ENGINE_V2_ENABLED=True, PRACTICE_V2_ENABLED=True,
                       SIM_V3_KINDS_ENABLED=True)
    def test_every_route_refuses_anonymous_writes_unless_reviewed(self):
        cache.clear()
        client = APIClient(raise_request_exception=False)
        probed, *_ = plan_probe()
        open_routes = []
        for r in probed:
            path, qualname = r["path"], r["qualname"]
            allowed_public, extra = reviewed_methods(qualname)
            closed = (KEY_GATED_CLOSED if qualname in KEY_GATED else ALLOWED_CLOSED) | extra
            for method in WRITE_METHODS:
                if method.upper() in allowed_public:
                    continue
                cache.clear()  # no throttle answer (429) may stand in for the view's own answer
                resp = getattr(client, method)(path, {}, format="json")
                code = resp.status_code
                if code == 302 and urlparse(resp.get("Location", "")).path in LOGIN_PATHS:
                    continue
                if code == 404 and path.startswith("/django-admin/"):
                    continue  # HideDjangoAdminMiddleware answers 404 to everyone but superusers
                if code not in closed:
                    # A 404 here came from the view: the sample path reaches it (plan_probe checked).
                    open_routes.append(f"{method.upper()} {path} ({qualname}) -> {code}")
        self.assertEqual(open_routes, [], "anonymous writes reached these routes:\n" + "\n".join(open_routes))


@override_settings(CACHES={"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}, RATELIMIT_ENABLE=False)
class KeyGatedServiceRoutes(TestCase):
    ROUTES = (("/api/v1/career-api/courses/", {}), ("/api/v1/career-api/enrollments/", {"email": "a@b.c"}))
    KEY = "local-test-key-not-a-secret-0123456789abcdef"

    def setUp(self):
        cache.clear()

    def _codes(self, client):
        """{(method, path): status}; the cache is cleared before each call so the bad-key throttle never answers."""
        out = {}
        for path, query in self.ROUTES:
            cache.clear()
            out[("GET", path)] = client.get(path, query).status_code
            for method in WRITE_METHODS:
                cache.clear()
                out[(method.upper(), path)] = getattr(client, method)(path, {}, format="json").status_code
        return out

    def _assert_refused(self, client):
        codes = self._codes(client)
        self.assertEqual({k: v for k, v in codes.items() if k[0] == "GET" and v != 403}, {})
        self.assertEqual({k: v for k, v in codes.items() if k[0] != "GET" and v not in (403, 405)}, {})

    @override_settings(CAREER_API_KEY=KEY)
    def test_no_key_is_refused_on_every_method(self):
        self._assert_refused(APIClient())

    @override_settings(CAREER_API_KEY=KEY)
    def test_wrong_key_is_403(self):
        self._assert_refused(APIClient(HTTP_X_CAREER_KEY="wrong-key-0123456789abcdef0123456789abcdef"))

    @override_settings(CAREER_API_KEY=KEY)
    def test_the_right_key_reads_but_cannot_write(self):
        # A write handler added behind the shared key later would turn one of these into 2xx/4xx and fail here.
        # The enrollments lookup is a read sent as POST (the email stays out of URLs and logs): POST {} is 400.
        client = APIClient(HTTP_X_CAREER_KEY=self.KEY)
        codes = self._codes(client)
        courses, enrollments = self.ROUTES[0][0], self.ROUTES[1][0]
        self.assertEqual(codes.pop(("GET", courses)), 200)
        self.assertEqual(codes.pop(("POST", enrollments)), 400)
        self.assertEqual(client.post(enrollments, {"email": "nobody@example.com"}, format="json").data, {"results": []})
        self.assertEqual({k: v for k, v in codes.items() if v != 405}, {})

    @override_settings(CAREER_API_KEY="")
    def test_unset_key_is_503_even_with_a_key_header(self):
        client = APIClient(HTTP_X_CAREER_KEY="")
        self.assertEqual(client.get(*self.ROUTES[0]).status_code, 503)
        self.assertEqual(APIClient(HTTP_X_CAREER_KEY="anything").get(*self.ROUTES[1]).status_code, 503)


class MappedLoopback(TestCase):
    def test_ipv4_mapped_loopback_counts_as_the_trusted_proxy(self):
        from django.test import RequestFactory

        from api.core.decorators import client_ip
        req = RequestFactory().get("/", REMOTE_ADDR="::ffff:127.0.0.1", HTTP_X_REAL_IP="203.0.113.7")
        self.assertEqual(client_ip(req), "203.0.113.7")

    def test_a_mapped_untrusted_peer_is_keyed_as_plain_ipv4(self):
        from django.test import RequestFactory

        from api.core.decorators import client_ip
        other = RequestFactory().get("/", REMOTE_ADDR="::ffff:198.51.100.20", HTTP_X_REAL_IP="203.0.113.7")
        self.assertEqual(client_ip(other), "198.51.100.20")
        plain = RequestFactory().get("/", REMOTE_ADDR="198.51.100.20")
        self.assertEqual(client_ip(plain), "198.51.100.20")

    def test_a_mapped_x_real_ip_from_the_proxy_is_keyed_as_plain_ipv4(self):
        from django.test import RequestFactory

        from api.core.decorators import client_ip
        req = RequestFactory().get("/", REMOTE_ADDR="127.0.0.1", HTTP_X_REAL_IP="::ffff:203.0.113.7")
        self.assertEqual(client_ip(req), "203.0.113.7")


class SamplePathBuilder(TestCase):
    def test_router_regex_detail_routes_are_built_not_skipped(self):
        self.assertEqual(sample_path("api/v1/^admin/courses/(?P<pk>[^/.]+)/$"), "/api/v1/admin/courses/1/")
        self.assertEqual(sample_path("api/v1/cards/<int:card_id>/<str:action_type>/"), "/api/v1/cards/1/x/")
        self.assertIs(sample_path("api/v1/^x/(?P<pk>[^/.]+)\\\\.(?P<format>[a-z0-9]+)/?$"), FORMAT_SUFFIX)

    def test_an_alternation_group_takes_its_first_word(self):
        self.assertEqual(sample_path("django-admin/^(?P<app_label>auth|users)/$"), "/django-admin/auth/")

    def test_a_route_its_sample_cannot_reach_is_reported(self):
        from unittest import mock

        fake = {"full": "api/v1/^nowhere/(?P<code>[A-Z]{3})/$", "callback": object(), "qualname": "x.Y", "namespace": None}
        with mock.patch(f"{__name__}.all_routes", return_value=[fake]):
            *_, unrouted = plan_probe()
        self.assertEqual(len(unrouted), 1)

    def test_a_route_another_pattern_catches_is_reported_as_shadowed(self):
        from unittest import mock

        fake = {"full": "sitemap.xml", "callback": object(), "qualname": "x.Y", "namespace": None}
        with mock.patch(f"{__name__}.all_routes", return_value=[fake]):
            _, _, _, shadowed, _, unrouted = plan_probe()
        self.assertEqual((len(shadowed), unrouted), (1, []))

    def test_the_probe_covers_detail_routes(self):
        probed = plan_probe()[0]
        self.assertTrue(any(r["path"].startswith("/api/v1/") and "/1/" in r["path"] for r in probed))
        self.assertTrue(any(r["path"].startswith("/django-admin/") for r in probed))
