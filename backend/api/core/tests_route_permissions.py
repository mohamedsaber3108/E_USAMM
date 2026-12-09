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
    if re.match(r"^payments/(checkout|orders|refunds)/", path):
        return "AUTH"
    if path.startswith("payments/"):
        return "PUBLIC"
    if path.startswith("programs/admin/"):
        return "ADMIN"
    if re.match(r"^programs/(me/|x/enroll/|x/cohorts/1/signup/|x/cohorts/1/materials/|x/cohorts/1/assignments/|x/cohorts/1/path/)", path):
        return "AUTH"
    if path == "admin/users/1/" and method == "patch":
        return "SUPERUSER"  # changes is_staff / is_active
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
    if re.match(r"^programs/sessions/[^/]+/(checkin|survey|ics)/$", path):
        return "AUTH"  # learner check-in and survey (views_sessions.py LearnerSessionBase, IsAuthenticated)
    if re.match(r"^decks/\d+/$", path):
        return "AUTH"  # learner read of a published deck
    if path.startswith("pricing/admin/"):
        return "FINANCE" if write else "ADMIN"
    if path.startswith("pricing/bulk-update/") or "update_pricing" in path:
        return "FINANCE"
    if path.startswith("pricing/"):
        return "PUBLIC"
    if path.startswith("legal/"):
        if re.match(r"^legal/(policies/accept|me/|consent/|privacy-requests/)", path):
            return "AUTH"
        return "PUBLIC"
    return "PUBLIC"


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
