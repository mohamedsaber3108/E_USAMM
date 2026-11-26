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
#   AUTH    : anon                  (needs sign-in)
#   PUBLIC  : nobody (open by design)
DENIED_FOR = {
    "ADMIN": ("anon", "learner"),
    "FINANCE": ("anon", "learner", "staff"),
    "AUTH": ("anon",),
    "PUBLIC": (),
}

# GAP: <route> ... filled from the first real run (see docs/PERMISSION_TEST.md).
GAPS = {
    # GAP: /api/v1/pricing/bundles/<id>/update_pricing/ PATCH: IsAdminUser only, any staff can change bundle prices.
    ("pricing/bundles/1/update_pricing/", "patch"): "no finance permission check",
    # GAP: /api/v1/pricing/bulk-update/ POST: IsAdminUser only, any staff can bulk-change prices.
    ("pricing/bulk-update/", "post"): "no finance permission check",
}


def _tier(path, method):
    """path is relative to api/v1/."""
    write = method != "get"
    if path.startswith("payments/webhook/"):
        return "PUBLIC"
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
    if path.startswith("admin/"):
        return "ADMIN"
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


def discover():
    """Return sorted [(path_after_api_v1, method)]."""
    found = set()
    for raw, cb in _walk(get_resolver()):
        if not raw.startswith("api/v1/"):
            continue
        rel = _fill(raw[len("api/v1/"):])
        if not (rel.startswith(("admin/", "payments/", "legal/")) or rel.startswith("pricing/")):
            continue
        for m in _methods(cb):
            found.add((rel, m))
    return sorted(found)


class RoutePermissionMatrix(TestCase):
    results = {}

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
        # GAP: <rel> (see GAPS comment for the reason)
        test = unittest.expectedFailure(test)
    return name, test


for _rel, _method in discover():
    _name, _fn = _make(_rel, _method)
    setattr(RoutePermissionMatrix, _name, _fn)


def _write_doc(path, results):
    lines = [
        "# Permission test: admin, payments, legal routes (T-09 step 0)",
        "",
        "Generated by `backend/api/core/tests_route_permissions.py` (set `PERMISSION_TEST_DOC`).",
        "Codes are HTTP status for an empty request body. Test fixtures only, no network.",
        "Roles: anon = not signed in, learner = signed in, not staff, staff = staff without finance perms, superuser.",
        "Expected: ADMIN = anon and learner denied; FINANCE = anon, learner and staff denied; AUTH = anon denied; PUBLIC = open by design.",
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
            f"{codes['staff']} | {codes['superuser']} | {tier} | {'OK' if ok else 'GAP'} |"
        )
    lines += ["", f"Rows: {len(results)}. GAPs: {gaps}.", ""]
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))
