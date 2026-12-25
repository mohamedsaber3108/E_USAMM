"""
T-09 step 0: route permission matrix (tests only, no view is changed).

Routes come from Django's URL resolver (not a hand list): everything under
api/v1/admin/, api/v1/payments/, api/v1/legal/ and the pricing routes of
api/v1/courses/. Each (route, method) is called as anonymous, learner,
staff without finance permissions, and superuser. The rule for the route
is asserted. A route that breaks its rule is a GAP: its test is marked
unittest.expectedFailure (see GAPS) so the suite stays green and the gap
stays visible. When the view is fixed, the test starts to "unexpectedly
succeed": remove it from GAPS then.

Set PERMISSION_TEST_DOC=<path> to write the result table (markdown).
Network is blocked while the tests run; only test fixtures are used.
"""
import os
import re
import unittest
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import get_resolver
from rest_framework.test import APIClient

User = get_user_model()

DENY = (401, 403)
ROLES = ("anon", "learner", "staff", "superuser")

# Tiers: who must be denied (401/403).
#   ADMIN   : anon, learner         (staff-only area)
#   FINANCE : anon, learner, staff without finance perms (money or pricing change)
#   SUPERUSER: anon, learner, staff (e.g. granting is_staff or locking accounts)
#   AUTH    : anon                  (needs sign-in)
#   PUBLIC  : nobody (open by design)
DENIED_FOR = {
    "ADMIN": ("anon", "learner"),
    "FINANCE": ("anon", "learner", "staff"),
    "AUTH": ("anon",),
    "SUPERUSER": ("anon", "learner", "staff"),
    "PUBLIC": (),
    "NOT TESTED": (),  # webhook: the provider signature check is not tested here
}

# GAPS: (route, method) -> (tier, roles that are wrongly allowed, reason).
# A gap test is an expected failure ONLY for exactly this message:
# "<METHOD> /api/v1/<route> (<tier>) allowed for <roles>". Any other failure
# or crash is recorded and fails test_zzz_gaps_fail_for_the_named_reason.
GAPS = {}  # all 10 gaps closed by T-09a


def _tier(path, method):
    """path is relative to api/v1/."""
    write = method != "get"
    if path.startswith("payments/webhook/"):
        return "NOT TESTED"
    if path.startswith("payments/admin/finance/"):
        return "FINANCE"
    if re.match(r"^payments/orders/[^/]+/[^/]+/$", path):
        return "ADMIN"  # order action (view says IsAdminUser)
    if re.match(r"^payments/refunds/[^/]+/[^/]+/$", path):
        return "FINANCE"  # refund approve / reject
    if path.startswith("payments/admin/partner-rewards/"):
        return "FINANCE"  # CanViewPayments (payment_view); 404 while PARTNER_REWARDS_ENABLED is off
    if re.match(r"^payments/partner-rewards/(\d+/claim/)?$", path):
        return "AUTH"  # IsAuthenticated, then flag (404), then own rows only
    if re.match(r"^payments/(checkout|orders|refunds)/", path):
        return "AUTH"
    if path.startswith("payments/admin/promo/"):
        return "FINANCE"  # promo batch and impact: CanEditPricing (admin_views_promo.py)
    if re.match(r"^payments/(fx/(currencies|rates|convert)/)$", path):
        return "PUBLIC"  # display-only currency data, AllowAny (views.py fx_*)
    if path == "payments/":
        return "PUBLIC"  # DRF router root page: names only, AllowAny
    if re.match(r"^payments/(promo/preview|providers|funnel)/$", path):
        return "AUTH"  # IsAuthenticated (views.py, funnel_views.py)
    if path.startswith("programs/admin/"):
        return "ADMIN"
    if re.match(r"^programs/(me/|x/enroll/|x/cohorts/1/signup/|x/cohorts/1/materials/|x/cohorts/1/assignments/|x/cohorts/1/path/)", path):
        return "AUTH"
    if path == "admin/users/1/" and method == "patch":
        return "SUPERUSER"  # changes is_staff / is_active
    if path.startswith("admin/security/"):
        return "SUPERUSER"  # staff session list and end: role codes users.session.list/delete, plain staff gets 403 (RQ-111)
    if path.startswith("admin/"):
        return "ADMIN"
    if path.startswith("bundles/admin/"):
        # promotion writes and bundle create/update (they carry price fields) are FINANCE
        if path.startswith("bundles/admin/promotions") and write:
            return "FINANCE"
        if path.startswith("bundles/admin/bundles") and method in ("post", "put", "patch") and "toggle" not in path:
            return "FINANCE"
        return "ADMIN"
    if re.match(r"^(notifications|careers|gamification|onboarding|simulations|programs|decks)/admin/", path):
        return "ADMIN"
    if re.match(r"^decks/\d+/(present|build|rehearsal|run-of-show|tools/[^/]+)/$", path):
        return "ADMIN"  # presenter and instructor tools: deck owner or staff; a learner gets 403
    if re.match(r"^decks/\d+/live/$", path) or re.match(r"^decks/live/\d+/(presenter|control|moderate/\d+)/$", path):
        return "ADMIN"  # live session start, state, control, moderation: presenter or staff (RQ-065); a learner gets 403
    if re.match(r"^decks/live/(join|\d+/(poll|respond))/$", path):
        return "AUTH"  # audience: signed in; join needs the code, poll and respond need a joined seat (RQ-065)
    if re.match(r"^programs/sessions/[^/]+/(checkin|survey|ics)/$", path):
        return "AUTH"  # learner check-in and survey (views_sessions.py LearnerSessionBase, IsAuthenticated)
    if re.match(r"^decks/\d+/(handout/)?$", path):
        return "AUTH"  # learner read of a published deck, and its PDF handout (E5): IsAuthenticated, same access check as the read
    if path.startswith("pricing/admin/"):
        return "FINANCE" if write else "ADMIN"
    if path.startswith("pricing/bulk-update/") or "update_pricing" in path:
        return "FINANCE"
    if path.startswith("legal/") and re.match(r"^legal/(policies/accept|me/|consent/|privacy-requests/)", path):
        return "AUTH"
    if re.match(r"^legal/(consent-purposes|cookie-categories|cookie-preferences|policies/current|policies/[^/]+|processors)/$", path):
        return "PUBLIC"  # AllowAny: public policy and cookie consent pages (legal/views.py)
    if re.match(r"^pricing/(courses|bundles|packages)/$", path):
        return "PUBLIC"  # public price lists (AllowAny; packages behind a switch)
    if path == "programs/sessions/1/join/":
        return "AUTH"  # SessionJoinView: LearnerSessionBase, IsAuthenticated
    if re.match(r"^programs/(|x/|x/sessions/|certificates/verify/x/)$", path):
        return "PUBLIC"  # program list, detail, sessions, certificate check: AllowAny (programs/views.py)
    return None  # no default: test_every_route_has_a_tier names the route


def _fill(route):
    route = re.sub(r"<int:[^>]+>", "1", route)
    route = re.sub(r"<[a-z]+:[^>]+>", "x", route)
    route = re.sub(r"\(\?P<[^>]+>[^)]*\)", "1", route)
    return route


def _walk(resolver, prefix=""):
    for p in resolver.url_patterns:
        piece = str(p.pattern)
        if piece.startswith("^"):
            piece = piece[1:]
        if piece.endswith("$"):
            piece = piece[:-1]
        if hasattr(p, "url_patterns"):
            yield from _walk(p, prefix + piece)
            continue
        if "format" in piece or "\\" in piece:
            continue  # DRF format-suffix variants
        yield prefix + piece, p.callback


def _methods(callback):
    if hasattr(callback, "actions"):
        return [m for m in callback.actions if m in ("get", "post", "put", "patch", "delete")]
    cls = getattr(callback, "view_class", None)
    if cls is None:
        return ["get"]
    return [m for m in ("get", "post", "put", "patch", "delete") if hasattr(cls, m)]


PREFIXES = (
    "admin/", "payments/", "legal/", "pricing/", "bundles/admin/",
    "notifications/admin/", "careers/admin/", "gamification/admin/",
    "onboarding/admin/", "simulations/admin/", "programs/", "decks/",
)


def discover():
    """Return sorted [(path_after_api_v1, method)]."""
    found = set()
    for raw, cb in _walk(get_resolver()):
        if not raw.startswith("api/v1/"):
            continue
        rel = _fill(raw[len("api/v1/"):])
        rel = rel.replace("payments/webhook/x/", "payments/webhook/manual/")  # real provider id (gateways.py)
        if not rel.startswith(PREFIXES):
            continue
        for m in _methods(cb):
            found.add((rel, m))
    return sorted(found)


class RoutePermissionMatrix(TestCase):
    results = {}
    unexpected = []  # gap tests that failed for another reason than the named one

    def test_zzz_gaps_fail_for_the_named_reason(self):
        self.assertEqual(self.unexpected, [])

    @classmethod
    def setUpTestData(cls):
        cls.learner = User.objects.create_user(email="learner@test.local", password="pw12345!")
        cls.staff = User.objects.create_user(email="staff@test.local", password="pw12345!", is_staff=True)
        cls.superuser = User.objects.create_superuser(email="root@test.local", password="pw12345!")

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        patcher = mock.patch("socket.socket.connect", side_effect=OSError("network blocked in tests"))
        patcher.start()
        cls.addClassCleanup(patcher.stop)

    @classmethod
    def tearDownClass(cls):
        out = os.environ.get("PERMISSION_TEST_DOC")
        if out and cls.results:
            _write_doc(out, cls.results)
        super().tearDownClass()

    def _status(self, user, rel, method):
        client = APIClient(raise_request_exception=False)
        if user is not None:
            client.force_authenticate(user=user)
            client.force_login(user)
        resp = getattr(client, method)("/api/v1/" + rel, {}, format="json")
        # staff_member_required answers anon/learner with a redirect to the login page.
        # shortcut: a 302 to a login URL counts as denied (code kept in the table).
        if resp.status_code == 302 and "login" in resp.headers.get("Location", ""):
            return "302"
        return resp.status_code

    def check(self, rel, method):
        users = {"anon": None, "learner": self.learner, "staff": self.staff, "superuser": self.superuser}
        codes = {role: self._status(u, rel, method) for role, u in users.items()}
        tier = _tier(rel, method)
        self.assertIsNotNone(tier, f"{method.upper()} /api/v1/{rel} has no tier: add a reviewed rule to _tier")
        bad = [r for r in DENIED_FOR[tier] if codes[r] not in DENY + ("302",)]
        type(self).results[(rel, method)] = (codes, tier, not bad)
        self.assertFalse(bad, f"{method.upper()} /api/v1/{rel} ({tier}) allowed for {bad}: {codes}")


def _make(rel, method):
    def test(self):
        self.check(rel, method)
    name = "test_" + re.sub(r"\W+", "_", f"{method}_{rel}").strip("_")
    if (rel, method) in GAPS:
        tier, roles, _reason = GAPS[(rel, method)]
        expected = f"{method.upper()} /api/v1/{rel} ({tier}) allowed for {roles}"
        plain = test

        def test(self):
            try:
                plain(self)
            except AssertionError as exc:
                if expected not in str(exc):
                    RoutePermissionMatrix.unexpected.append((rel, method, str(exc)))
                raise
            except Exception as exc:  # a crash is not the GAP
                RoutePermissionMatrix.unexpected.append((rel, method, repr(exc)))
                raise
        test = unittest.expectedFailure(test)
    return name, test


for _rel, _method in discover():
    _name, _fn = _make(_rel, _method)
    setattr(RoutePermissionMatrix, _name, _fn)


# ---------------------------------------------------------------------------
# P06-S2-T03: every URL of the project has a tier.
#
# The matrix above only calls the prefixes in PREFIXES. This part walks the whole
# resolver (api/v1/*, django-admin/*, silk/*, seo/*, sitemap, ...) and requires a tier
# for every route. A new route that no rule below (or _tier for the PREFIXES) names
# fails test_every_route_has_a_tier. Add the rule with a reviewed tier; do not widen a
# rule to make a new route pass.
#
# Extra tiers: ADMIN_SITE = login-required staff site (anon and learner get 302 login,
# 401, 403 or 404). Routes in the area outside PREFIXES are checked for anon (and for
# learner on ADMIN, ADMIN_SITE, SUPERUSER) by OtherRoutesEnforcement.
# ---------------------------------------------------------------------------
OTHER_TIERS = [
    (r"^django-admin/(login|logout)/", "PUBLIC"),  # the staff site's own sign-in and sign-out pages
    (r"^django-admin/", "ADMIN_SITE"),
    (r"^silk/", "ADMIN_SITE"),  # only mounted when the profiler is on (see OPTIONAL_RULES)
    (r"^api/v1/courses/[^/]+/h5p/\d+/url/", "AUTH"),  # P27-08a signed URL: IsAuthenticated, then enrolment (403) and entitlement (402)
    (r"^api/v1/ink-stories/\d+/", "AUTH"),  # P27-09: IsAuthenticated, then INK_STORY_ENABLED (404), published stories only
    (r"^api/v1/learning/review/", "AUTH"),  # P27-02 / J02: IsAuthenticated on every route, then flag (404) and own rows only
    (r"^api/v1/strategy-studio/", "AUTH"),  # P28-14: IsAuthenticated, then flag (404); attempts are own rows only
    (r"^h5p-content/", "PUBLIC"),  # P27-08a: no login by design (opaque-origin iframe); a signed token is the permission, tests_h5p
    (r"^api/v1/ops/csp-report/", "PUBLIC"),  # browsers post CSP reports without sign-in (tests_csp_report)
    (r"^api/v1/ops/landing-sections/", "PUBLIC"),  # public landing page reads its section order (tests_landing_sections)
    (r"^api/v1/public/counters/", "PUBLIC"),  # E0-2: cached course/card/category counts for public pages (tests_public_counters)
    (r"^api/v1/auth/(staff-mfa/|sessions/revoke/|users/me|user/$)", "AUTH"),
    (r"^api/v1/auth/", "PUBLIC"),  # login, register, social, cognito, password reset (open by design)
    (r"^api/v1/simulations/sim/v2/instructor/", "AUTH"),  # H5b: instructor run routes; anon GET and POST must be 401/403
    (r"^(api/schema/|swagger/)", "ADMIN_SITE"),  # config/urls.py wraps both in staff_member_required
    (r"^seo/shell/", "PUBLIC"),  # WT-02a: head tags for share bots, read only, 404 while WT_SEO_SHELL_ENABLED is off (tests_seo_shell)
    (r"^(api/v1/$|i18n/|seo/|sitemap\.xml)", "PUBLIC"),
]
# Routes the first matching rule below names AUTH, ADMIN or PUBLIC after review (see OTHER_AREA_TIERS).
#
# AREA_DEFAULT = learner-facing area, reviewed per area, not yet per route. Anon reads
# may be open (DRF default IsAuthenticatedOrReadOnly or a public catalogue). The one
# thing asserted: an anon write (post, put, patch, delete) must not succeed (no 2xx).
# shortcut: area level only and an empty body (a 400 is not proof of auth). Write a
# per-route rule above the area rule when a route needs a stricter tier. Upgrade when
# the P06 per-route catalogue codes are wired to these views.
# AREA_ROUTE_COUNTS pins how many (route, method) pairs each area has, so a new route in
# an area fails the count test until someone looks at it and updates the number.
OTHER_AREA_TIERS = {
    r"^api/v1/(ai-coach|my-progress|enrollments|workspace|practice|discussions)/": "AREA_DEFAULT",
    r"^api/v1/(analytics|knowledge|translation|simulations|gamification|notifications|onboarding|bundles|careers)/": "AREA_DEFAULT",
    r"^api/v1/(cards|career-api|categories|certificates|contact|course-requests|courses|domains|flags)/": "AREA_DEFAULT",
    r"^api/v1/(health|marketing|requests|reviews|sandbox|search)/": "AREA_DEFAULT",
}
AREA_ROUTE_COUNTS = {
    "api/v1/ai-coach/": 48, "api/v1/analytics/": 33, "api/v1/bundles/": 26, "api/v1/cards/": 1,
    "api/v1/career-api/": 2, "api/v1/careers/": 15, "api/v1/categories/": 2, "api/v1/certificates/": 5,
    "api/v1/contact/": 1, "api/v1/course-requests/": 1, "api/v1/courses/": 25, "api/v1/discussions/": 13,
    "api/v1/domains/": 3, "api/v1/enrollments/": 1, "api/v1/flags/": 1, "api/v1/gamification/": 33,
    "api/v1/health/": 1, "api/v1/knowledge/": 65, "api/v1/marketing/": 5, "api/v1/my-progress/": 1,
    "api/v1/notifications/": 19, "api/v1/onboarding/": 33, "api/v1/practice/": 24, "api/v1/requests/": 2,
    "api/v1/reviews/": 1, "api/v1/sandbox/": 2, "api/v1/search/": 1, "api/v1/simulations/": 106,
    "api/v1/translation/": 10, "api/v1/workspace/": 5,
}

OPTIONAL_RULES = {r"^silk/"}  # mounted only when the profiler is installed

DENIED_FOR.update({"ADMIN_SITE": ("anon", "learner"), "AREA_DEFAULT": ()})
DENY_ADMIN_SITE = DENY + ("302", 404)

_REGEX_BITS = [
    (r"\\d\+?", "1"),
    (r"\[\^/\.?\]\+", "x"),
    (r"\[\\w[^\]]*\]\+", "x"),
    (r"\\w\+", "x"),
    (r"\.\+", "x"),
    (r"\.\*", "x"),
]


def _fill_any(route):
    route = _fill(route)
    for bit, repl in _REGEX_BITS:
        route = re.sub(bit, repl, route)
    return route.replace("/?", "/")  # optional trailing slash: use the slash form


def _walk_all(resolver, prefix=""):
    """Like _walk, but keeps regex routes; only DRF format suffix variants are dropped."""
    for p in resolver.url_patterns:
        piece = str(p.pattern)
        if piece.startswith("^"):
            piece = piece[1:]
        if piece.endswith("$"):
            piece = piece[:-1]
        if hasattr(p, "url_patterns"):
            yield from _walk_all(p, prefix + piece)
            continue
        if "format" in piece:
            continue
        yield prefix + piece, p.callback


def all_routes():
    """Return sorted unique [(path from site root, method)]."""
    found = set()
    for raw, cb in _walk_all(get_resolver()):
        route = _fill_any(raw)
        for m in _methods(cb):
            found.add((route, m))
    return sorted(found)


def tier_for(route, method):
    """Tier for a full path (no leading slash), or None when no rule names it."""
    if route.startswith("api/v1/"):
        rel = route[len("api/v1/"):]
        rel = rel.replace("payments/webhook/x/", "payments/webhook/manual/")
        if rel.startswith(PREFIXES):
            return _tier(rel, method)
    for rx, tier in OTHER_TIERS:
        if re.match(rx, route):
            return tier
    for rx, tier in OTHER_AREA_TIERS.items():
        if re.match(rx, route):
            return tier
    return None


class AllRoutesHaveATier(TestCase):
    maxDiff = None

    def test_every_route_has_a_tier(self):
        missing = [f"{m.upper()} /{r}" for r, m in all_routes() if tier_for(r, m) is None]
        self.assertEqual(missing, [], "Routes without a reviewed tier: add a rule to OTHER_TIERS / OTHER_AREA_TIERS.")

    def test_new_route_in_a_prefix_area_has_no_default_tier(self):
        for path in ("programs/new-thing/deep/", "payments/new-thing/", "pricing/new-thing/", "legal/new-thing/"):
            self.assertIsNone(_tier(path, "get"), path)

    def test_walk_covers_the_prefix_matrix(self):
        covered = {(r[len("api/v1/"):], m) for r, m in all_routes() if r.startswith("api/v1/")}
        covered |= {(r.replace("payments/webhook/x/", "payments/webhook/manual/"), m) for r, m in covered}
        self.assertEqual(sorted(set(discover()) - covered), [])

    def test_area_route_counts_are_reviewed(self):
        counts = {}
        for route, method in all_routes():
            for rx in OTHER_AREA_TIERS:
                if tier_for(route, method) == "AREA_DEFAULT" and re.match(rx, route):
                    area = "/".join(route.split("/")[:3]) + "/"
                    counts[area] = counts.get(area, 0) + 1
        self.assertEqual(counts, AREA_ROUTE_COUNTS, "A route was added or removed in an AREA_DEFAULT area: review its tier, then update the count.")

    def test_seo_shell_routes_are_public_and_read_only(self):
        shell = sorted((r, m) for r, m in all_routes() if r.startswith("seo/shell/"))
        self.assertEqual(shell, [
            ("seo/shell/", "get"),
            ("seo/shell/certificates/verify/x/", "get"),
            ("seo/shell/courses/x/", "get"),
            ("seo/shell/programs/x/", "get"),
        ])
        for route, method in shell:
            self.assertEqual(tier_for(route, method), "PUBLIC", route)

    def test_every_tier_is_known(self):
        for rx, tier in [*OTHER_TIERS, *OTHER_AREA_TIERS.items()]:
            self.assertIn(tier, DENIED_FOR, rx)

    def test_tier_names_a_route_walk_finds(self):
        routes = [r for r, _m in all_routes()]
        for rx, _tier_name in [*OTHER_TIERS, *OTHER_AREA_TIERS.items()]:
            if rx in OPTIONAL_RULES:
                continue
            self.assertTrue(any(re.match(rx, r) for r in routes), f"stale rule: {rx}")


class OtherRoutesEnforcement(TestCase):
    """Routes outside PREFIXES: the roles that must be denied get a denial (one test, all routes)."""

    maxDiff = None

    @classmethod
    def setUpTestData(cls):
        cls.learner = User.objects.create_user(email="l2@test.local", password="pw12345!")

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        patcher = mock.patch("socket.socket.connect", side_effect=OSError("network blocked in tests"))
        patcher.start()
        cls.addClassCleanup(patcher.stop)

    def _code(self, user, route, method):
        client = APIClient(raise_request_exception=False)
        if user is not None:
            client.force_authenticate(user=user)
            client.force_login(user)
        resp = getattr(client, method)("/" + route, {}, format="json")
        if resp.status_code == 302 and "login" in resp.headers.get("Location", ""):
            return "302"
        return resp.status_code

    def test_denied_roles_are_denied(self):
        bad = []
        for route, method in all_routes():
            if route.startswith("api/v1/") and route[len("api/v1/"):].startswith(PREFIXES):
                continue  # covered by RoutePermissionMatrix
            tier = tier_for(route, method)
            if tier in (None, "PUBLIC", "NOT TESTED"):
                continue
            if tier == "AREA_DEFAULT":
                if method != "get":
                    code = self._code(None, route, method)
                    if isinstance(code, int) and 200 <= code < 300:
                        bad.append(f"{method.upper()} /{route} ({tier}) anon write succeeded: {code}")
                continue
            ok = DENY_ADMIN_SITE if tier == "ADMIN_SITE" else DENY + ("302",)
            for role in DENIED_FOR[tier]:
                code = self._code(None if role == "anon" else self.learner, route, method)
                if code not in ok:
                    bad.append(f"{method.upper()} /{route} ({tier}) allowed for {role}: {code}")
        self.assertEqual(bad, [])


class FinanceAndSuperuserAllowed(TestCase):
    """T-09a: the people who SHOULD get through, do (and the change is audited)."""

    @classmethod
    def setUpTestData(cls):
        from django.contrib.auth.models import Permission
        cls.finance = User.objects.create_user(email="fin@test.local", password="pw12345!", is_staff=True)
        cls.finance.user_permissions.add(
            Permission.objects.get(content_type__app_label="payments", codename="pricing_edit"))
        cls.staff = User.objects.create_user(email="plain@test.local", password="pw12345!", is_staff=True)
        cls.superuser = User.objects.create_superuser(email="root2@test.local", password="pw12345!")
        cls.target = User.objects.create_user(email="target@test.local", password="pw12345!")

    def _call(self, user, method, rel, body=None):
        client = APIClient(raise_request_exception=False)
        client.force_authenticate(user=User.objects.get(pk=user.pk))
        return getattr(client, method)("/api/v1/" + rel, body or {}, format="json")

    def test_finance_staff_passes_permission_on_pricing_and_promotion_writes(self):
        for method, rel in [
            ("patch", "pricing/bundles/1/update_pricing/"),
            ("post", "pricing/bulk-update/"),
            ("post", "bundles/admin/promotions/"),
            ("put", "bundles/admin/promotions/1/"),
            ("patch", "bundles/admin/promotions/1/"),
            ("delete", "bundles/admin/promotions/1/"),
            ("post", "bundles/admin/bundles/"),
            ("put", "bundles/admin/bundles/1/"),
            ("patch", "bundles/admin/bundles/1/"),
        ]:
            code = self._call(self.finance, method, rel).status_code
            # Not denied: the request reaches validation (400) or lookup (404).
            self.assertIn(code, (200, 201, 204, 400, 404), f"{method} {rel} -> {code}")

    def test_plain_staff_can_still_read_bundle_admin(self):
        self.assertEqual(self._call(self.staff, "get", "bundles/admin/promotions/").status_code, 200)

    def test_superuser_can_change_is_staff_and_it_is_audited(self):
        from api.core.models import AdminAuditLog
        resp = self._call(self.superuser, "patch", f"admin/users/{self.target.id}/", {"is_staff": True})
        self.assertEqual(resp.status_code, 200)
        self.target.refresh_from_db()
        self.assertTrue(self.target.is_staff)
        log = AdminAuditLog.objects.get(model_name="User", object_id=str(self.target.id))
        self.assertEqual(log.user_id, self.superuser.id)
        self.assertEqual(log.changes["is_staff"], {"from": False, "to": True})

    def test_staff_cannot_change_is_staff(self):
        resp = self._call(self.staff, "patch", f"admin/users/{self.target.id}/", {"is_staff": True})
        self.assertEqual(resp.status_code, 403)
        self.target.refresh_from_db()
        self.assertFalse(self.target.is_staff)

    def test_superuser_cannot_change_itself(self):
        resp = self._call(self.superuser, "patch", f"admin/users/{self.superuser.id}/", {"is_active": False})
        self.assertEqual(resp.status_code, 400)


NOTES = [
    "## Notes",
    "",
    "- Covered as ADMIN (anon and learner denied, no gap): `notifications/admin/*`, `careers/admin/*`, `gamification/admin/*`, `onboarding/admin/*`, `simulations/admin/*`.",
    "- `payments/webhook/manual/` is NOT TESTED: the row only shows the route answers 200 to an empty body for every role. The provider signature check is not tested. Other providers (stripe, paymob, fawry, bank_of_alexandria) are not called.",
    "- Not covered: other routes outside the listed prefixes.",
]


def _write_doc(path, results):
    lines = [
        "# Permission test: admin, payments, legal routes (T-09 step 0)",
        "",
        "Generated by `backend/api/core/tests_route_permissions.py` (set `PERMISSION_TEST_DOC`).",
        "Codes are HTTP status for an empty request body. Test fixtures only, no network.",
        "Roles: anon = not signed in, learner = signed in, not staff, staff = staff without finance perms, superuser.",
        "Expected: ADMIN = anon and learner denied; FINANCE = anon, learner and staff denied; SUPERUSER = anon, learner and staff denied; AUTH = anon denied; PUBLIC = open by design.",
        "Denied is 401 or 403. `admin/dashboard/` answers anon and learner with a 302 redirect to the login page (counted as denied, shown as 302).",
        "Denied means 401 or 403. OK = rule holds. GAP = a role that must be denied was not.",
        "",
        "| route | method | anon | learner | staff | superuser | expected | result |",
        "|---|---|---|---|---|---|---|---|",
    ]
    gaps = 0
    for (rel, method), (codes, tier, ok) in sorted(results.items()):
        gaps += 0 if ok else 1
        lines.append(
            f"| /api/v1/{rel} | {method.upper()} | {codes['anon']} | {codes['learner']} | "
            f"{codes['staff']} | {codes['superuser']} | {tier} | {'NOT TESTED' if tier == 'NOT TESTED' else 'OK' if ok else 'GAP'} |"
        )
    lines += ["", f"Rows: {len(results)}. GAPs: {gaps}.", "", *NOTES, ""]
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))
