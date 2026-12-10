"""P06-S2-T02 role builder and P06-S2-T06 masked user directory (backend, flag ADMIN_ACCESS_ENABLED)."""
from datetime import timedelta
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from api.access.models import Role, RolePermission, UserRole
from api.admin_ai.models import AdminNotification
from api.core.models import AdminAuditLog
from api.core.permission_catalogue import has_catalogue_permission
from api.users.throttles import AdminDirectorySearchThrottle, AdminPiiRevealThrottle

User = get_user_model()
PW = "pw-12345-x"
BASE = "/api/v1/admin/access/"
BUILDER = ("users.grant.view", "users.grant.configure", "users.grant.assign")


def give(user, *codes, code=None):
    role = Role.objects.create(code=code or f"r{user.pk}x{Role.objects.count()}", name="t")
    for c in codes:
        RolePermission.objects.create(role=role, code=c)
    UserRole.objects.create(user=user, role=role)
    return role


@override_settings(ADMIN_ACCESS_ENABLED=True)
class Base(TestCase):
    def setUp(self):
        cache.clear()
        self.root = User.objects.create_user(email="root@t.com", password=PW, is_staff=True, is_superuser=True)
        self.admin = User.objects.create_user(email="adm@t.com", password=PW, is_staff=True)
        give(self.admin, *BUILDER, "pricing.view", "users.user.list", "users.user.view", "users.pii.reveal")
        self.limited = User.objects.create_user(email="lim@t.com", password=PW, is_staff=True)
        give(self.limited, "users.user.list", "users.user.view")  # no users.pii.reveal
        self.plain = User.objects.create_user(email="plain@t.com", password=PW, is_staff=True)
        self.learner = User.objects.create_user(email="l@t.com", password=PW)
        self.target = User.objects.create_user(email="jane.doe@example.com", password=PW, is_staff=True,
                                               first_name="Jane", last_name="Doe")
        p = mock.patch("api.users.staff_mfa._last_verified", return_value=timezone.now())
        self.stepup = p.start()
        self.addCleanup(p.stop)

    def as_(self, user):
        c = APIClient()
        c.force_authenticate(user)
        return c

    def post(self, user, url, data):
        return self.as_(user).post(BASE + url, data, format="json")

    def audit(self, action):
        return AdminAuditLog.objects.filter(action=action)


class GateTests(Base):
    URLS = ("roles/", "permissions/", "directory/")

    def test_order_of_answers(self):
        for url in self.URLS:
            self.assertEqual(APIClient().get(BASE + url).status_code, 401, url)
            self.assertEqual(self.as_(self.learner).get(BASE + url).status_code, 403, url)
            self.assertEqual(self.as_(self.plain).get(BASE + url).status_code, 403, url)  # no catalogue code
            self.assertEqual(self.as_(self.admin).get(BASE + url).status_code, 200, url)
        with override_settings(ADMIN_ACCESS_ENABLED=False):
            for url in self.URLS:
                self.assertEqual(self.as_(self.admin).get(BASE + url).status_code, 404, url)
                self.assertEqual(self.as_(self.learner).get(BASE + url).status_code, 403, url)
                self.assertEqual(APIClient().get(BASE + url).status_code, 401, url)

    def test_flag_is_off_by_default(self):
        from django.conf import settings
        from api.admin_ai.flags import DEFAULTS
        self.assertIs(DEFAULTS["admin_access_enabled"], False)
        with override_settings():
            del settings.ADMIN_ACCESS_ENABLED
            from api.access import views
            self.assertFalse(views.enabled())

    def test_read_only_code_cannot_write(self):
        viewer = User.objects.create_user(email="v@t.com", password=PW, is_staff=True)
        give(viewer, "users.grant.view")
        r = self.post(viewer, "roles/", {"code": "x1", "name": "X", "reason": "r", "permissions": []})
        self.assertEqual(r.status_code, 403)
        self.assertFalse(Role.objects.filter(code="x1").exists())


class CreateTests(Base):
    def make(self, user=None, **extra):
        body = {"code": "helpdesk", "name": "Help desk", "name_ar": "مكتب المساعدة", "reason": "new team",
                "permissions": ["pricing.view"], **extra}
        return self.post(user or self.admin, "roles/", body)

    def test_create_is_audited_notified_and_not_system(self):
        r = self.make()
        self.assertEqual(r.status_code, 201, r.content)
        role = Role.objects.get(code="helpdesk")
        self.assertFalse(role.is_system)
        self.assertEqual(r.json()["permissions"], ["pricing.view"])
        log = self.audit("role_created").get()
        self.assertEqual((log.user_id, log.reason, log.changes["permissions"]), (self.admin.pk, "new team", ["pricing.view"]))
        note = AdminNotification.objects.get(category="access")
        self.assertIn("helpdesk", note.title)
        self.assertNotIn("@", note.title + note.body)  # ids only, no personal data

    def test_every_write_needs_a_fresh_second_factor(self):
        self.stepup.return_value = None
        self.assertEqual(self.make().status_code, 403)
        self.assertFalse(Role.objects.filter(code="helpdesk").exists())
        self.assertFalse(self.audit("role_created").exists())
        role = Role.objects.create(code="t1", name="t")
        for url, data in (("roles/%d/" % role.pk, None), ("roles/%d/clone/" % role.pk, {"code": "t2", "reason": "r"}),
                          ("roles/%d/assign/" % role.pk, {"user_id": self.target.pk, "reason": "r"}),
                          ("roles/%d/unassign/" % role.pk, {"user_id": self.target.pk, "reason": "r"})):
            c = self.as_(self.admin)
            r = c.patch(BASE + url, {"name": "n", "reason": "r"}, format="json") if data is None \
                else c.post(BASE + url, data, format="json")
            self.assertEqual(r.status_code, 403, url)
        self.assertEqual(sorted(Role.objects.values_list("code", flat=True))[-1:], ["t1"])  # no t2 was cloned
    def test_cannot_put_in_a_role_a_right_you_do_not_hold(self):
        r = self.make(permissions=["pricing.view", "pricing.package.publish"])
        self.assertEqual(r.status_code, 403)
        self.assertIn("pricing.package.publish", r.json()["permissions"][0])
        self.assertFalse(Role.objects.filter(code="helpdesk").exists())

    def test_superuser_only_and_unknown_codes_are_refused_even_for_a_superuser(self):
        for code in ("ai_control.manage", "users.user.set_status", "no.such.code"):
            r = self.make(self.root, permissions=[code])
            self.assertEqual(r.status_code, 400, code)
        self.assertFalse(Role.objects.filter(code="helpdesk").exists())

    def test_superuser_and_staff_fields_are_refused(self):
        for field in ("is_superuser", "is_staff", "is_system"):
            self.assertEqual(self.make(**{field: True}).status_code, 400, field)

    def test_bad_input(self):
        for extra in ({"code": "Bad Code"}, {"name": ""}, {"reason": ""}, {"permissions": "pricing.view"},
                      {"permissions": [1]}):
            self.assertEqual(self.make(**extra).status_code, 400, extra)
        self.assertEqual(self.make().status_code, 201)
        self.assertEqual(self.make().status_code, 409)  # same code twice

    def test_superuser_can_give_any_assignable_code(self):
        r = self.make(self.root, permissions=["pricing.package.publish", "finance.refund.approve"])
        self.assertEqual(r.status_code, 201, r.content)


class EditAndCloneTests(Base):
    def setUp(self):
        super().setUp()
        self.role = Role.objects.get(pk=self.post(self.admin, "roles/", {
            "code": "helpdesk", "name": "Help", "reason": "r", "permissions": ["pricing.view"]}).json()["id"])

    def test_patch_changes_codes_and_audits_the_difference(self):
        r = self.as_(self.admin).patch(f"{BASE}roles/{self.role.pk}/", {
            "name": "Help desk", "permissions": ["users.user.list"], "reason": "tighten"}, format="json")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertEqual(r.json()["permissions"], ["users.user.list"])
        log = self.audit("role_updated").get()
        self.assertEqual(log.changes["permissions"], {"added": ["users.user.list"], "removed": ["pricing.view"]})

    def test_system_role_cannot_be_changed_but_can_be_cloned(self):
        sysrole = Role.objects.create(code="sysr", name="S", is_system=True)
        RolePermission.objects.create(role=sysrole, code="pricing.view")
        RolePermission.objects.create(role=sysrole, code="ai_control.manage")  # superuser-only, not copied
        r = self.as_(self.admin).patch(f"{BASE}roles/{sysrole.pk}/", {"name": "x", "reason": "r"}, format="json")
        self.assertEqual(r.status_code, 409)
        r = self.post(self.admin, f"roles/{sysrole.pk}/clone/", {"code": "sysr-copy", "reason": "copy"})
        self.assertEqual(r.status_code, 201, r.content)
        self.assertEqual(r.json()["permissions"], ["pricing.view"])
        self.assertFalse(r.json()["is_system"])
        self.assertTrue(self.audit("role_cloned").exists())

    def test_weaker_actor_cannot_edit_or_clone_a_stronger_role(self):
        weak = User.objects.create_user(email="weak@t.com", password=PW, is_staff=True)
        give(weak, *BUILDER)  # no pricing.view
        r = self.as_(weak).patch(f"{BASE}roles/{self.role.pk}/", {"permissions": [], "reason": "strip"}, format="json")
        self.assertEqual(r.status_code, 403)
        self.assertEqual(self.post(weak, f"roles/{self.role.pk}/clone/", {"code": "c2", "reason": "r"}).status_code, 403)
        self.assertEqual(list(RolePermission.objects.filter(role=self.role).values_list("code", flat=True)), ["pricing.view"])

    def test_compare(self):
        other = Role.objects.get(pk=self.post(self.admin, "roles/", {
            "code": "other", "name": "O", "reason": "r", "permissions": ["pricing.view", "users.user.list"]}).json()["id"])
        r = self.as_(self.admin).get(f"{BASE}roles/compare/?a={self.role.pk}&b={other.pk}")
        self.assertEqual((r.status_code, r.json()["only_b"], r.json()["both"]),
                         (200, ["users.user.list"], ["pricing.view"]))
        self.assertEqual(self.as_(self.admin).get(f"{BASE}roles/compare/?a=x&b=1").status_code, 400)
        self.assertEqual(self.as_(self.admin).get(f"{BASE}roles/compare/?a=1&b=99999").status_code, 404)

    def test_detail_masks_members(self):
        self.post(self.admin, f"roles/{self.role.pk}/assign/", {"user_id": self.target.pk, "reason": "r"})
        r = self.as_(self.admin).get(f"{BASE}roles/{self.role.pk}/").json()
        self.assertEqual(r["members"], 1)
        self.assertEqual(r["member_list"][0]["email"], "j***@example.com")


class AssignTests(Base):
    def setUp(self):
        super().setUp()
        self.role = Role.objects.get(pk=self.post(self.admin, "roles/", {
            "code": "helpdesk", "name": "Help", "reason": "r", "permissions": ["pricing.view"]}).json()["id"])
        self.url = f"roles/{self.role.pk}/assign/"

    def test_assign_with_reason_and_expiry_gives_the_right_then_it_lapses(self):
        when = (timezone.now() + timedelta(days=7)).isoformat()
        r = self.post(self.admin, self.url, {"user_id": self.target.pk, "reason": "cover shift", "expires_at": when})
        self.assertEqual(r.status_code, 200, r.content)
        self.assertTrue(has_catalogue_permission(self.target, "pricing.view"))
        self.assertFalse(self.target.is_superuser)
        log = self.audit("role_assigned").get()
        self.assertEqual((log.reason, log.changes["role"], log.object_id), ("cover shift", "helpdesk", str(self.target.pk)))
        UserRole.objects.filter(user=self.target, role=self.role).update(expires_at=timezone.now() - timedelta(seconds=1))
        self.assertFalse(has_catalogue_permission(self.target, "pricing.view"))

    def test_reassign_renews_instead_of_duplicating(self):
        self.post(self.admin, self.url, {"user_id": self.target.pk, "reason": "a"})
        self.post(self.admin, self.url, {"user_id": self.target.pk, "reason": "b"})
        self.assertEqual(UserRole.objects.filter(user=self.target, role=self.role).count(), 1)
        self.assertEqual(UserRole.objects.get(user=self.target, role=self.role).reason, "b")

    def test_refusals(self):
        past = (timezone.now() - timedelta(days=1)).isoformat()
        cases = (({"reason": "r"}, 400), ({"user_id": self.target.pk}, 400), ({"user_id": "x", "reason": "r"}, 400),
                 ({"user_id": self.target.pk, "reason": "r", "expires_at": past}, 400),
                 ({"user_id": self.target.pk, "reason": "r", "expires_at": "2099-01-01T00:00:00"}, 400),
                 ({"user_id": 99999, "reason": "r"}, 404), ({"user_id": self.admin.pk, "reason": "r"}, 409),
                 ({"user_id": self.target.pk, "reason": "r", "is_superuser": True}, 400))
        for data, code in cases:
            self.assertEqual(self.post(self.admin, self.url, data).status_code, code, data)
        self.assertFalse(UserRole.objects.filter(user=self.target, role=self.role).exists())
        User.objects.filter(pk=self.target.pk).update(is_active=False)
        self.assertEqual(self.post(self.admin, self.url, {"user_id": self.target.pk, "reason": "r"}).status_code, 409)

    def test_cannot_hand_out_a_role_with_more_rights_than_you_hold(self):
        big = Role.objects.create(code="big", name="Big")
        RolePermission.objects.create(role=big, code="pricing.package.publish")
        r = self.post(self.admin, f"roles/{big.pk}/assign/", {"user_id": self.target.pk, "reason": "r"})
        self.assertEqual(r.status_code, 403)
        self.assertFalse(UserRole.objects.filter(user=self.target, role=big).exists())
        self.assertEqual(self.post(self.root, f"roles/{big.pk}/assign/", {"user_id": self.target.pk, "reason": "r"}).status_code, 200)

    def test_unassign(self):
        self.post(self.admin, self.url, {"user_id": self.target.pk, "reason": "r"})
        url = f"roles/{self.role.pk}/unassign/"
        self.assertEqual(self.post(self.admin, url, {"user_id": self.target.pk}).status_code, 400)  # reason
        self.assertEqual(self.post(self.admin, url, {"user_id": self.target.pk, "reason": "done"}).status_code, 204)
        self.assertFalse(has_catalogue_permission(self.target, "pricing.view"))
        self.assertEqual(self.audit("role_unassigned").get().reason, "done")
        self.assertEqual(self.post(self.admin, url, {"user_id": self.target.pk, "reason": "again"}).status_code, 404)
        self.assertEqual(self.post(self.admin, url, {"user_id": self.admin.pk, "reason": "me"}).status_code, 409)


class LastHolderTests(Base):
    def test_cannot_unassign_the_last_holder_of_a_role_that_manages_roles(self):
        mgr = Role.objects.get(pk=self.post(self.admin, "roles/", {
            "code": "mgr", "name": "Mgr", "reason": "r", "permissions": ["users.grant.assign"]}).json()["id"])
        other = User.objects.create_user(email="o@t.com", password=PW, is_staff=True)
        for u in (self.target, other):
            self.assertEqual(self.post(self.admin, f"roles/{mgr.pk}/assign/", {"user_id": u.pk, "reason": "r"}).status_code, 200)
        url = f"roles/{mgr.pk}/unassign/"
        self.assertEqual(self.post(self.admin, url, {"user_id": self.target.pk, "reason": "r"}).status_code, 204)
        r = self.post(self.admin, url, {"user_id": other.pk, "reason": "r"})
        self.assertEqual(r.status_code, 409)
        self.assertTrue(UserRole.objects.filter(user=other, role=mgr).exists())
        self.assertEqual(self.audit("role_unassigned").count(), 1)

    def test_a_role_without_role_management_can_lose_its_last_holder(self):
        plain = Role.objects.get(pk=self.post(self.admin, "roles/", {
            "code": "pv", "name": "P", "reason": "r", "permissions": ["pricing.view"]}).json()["id"])
        self.post(self.admin, f"roles/{plain.pk}/assign/", {"user_id": self.target.pk, "reason": "r"})
        self.assertEqual(self.post(self.admin, f"roles/{plain.pk}/unassign/", {"user_id": self.target.pk, "reason": "r"}).status_code, 204)


class PermissionListTests(Base):
    def _queries(self, user):
        from django.db import connection
        from django.test.utils import CaptureQueriesContext
        with CaptureQueriesContext(connection) as ctx:
            r = self.as_(user).get(BASE + "permissions/")
        self.assertEqual(r.status_code, 200)
        return len(ctx), r.json()["results"]

    def test_query_count_does_not_grow_with_roles_or_grants(self):
        self._queries(self.admin)  # warm the per-process caches (content types)
        n1, rows = self._queries(self.admin)
        for i in range(6):
            give(self.admin, "pricing.view", code=f"extra{i}")
        n2, _ = self._queries(self.admin)
        self.assertEqual(n1, n2)
        self.assertLessEqual(n2, 10)  # session/auth, role ids, grants, role codes: not one set per code
        self.assertGreater(len(rows), 250)

    def test_role_list_query_count_is_flat(self):
        from django.db import connection
        from django.test.utils import CaptureQueriesContext
        with CaptureQueriesContext(connection) as a:
            self.as_(self.admin).get(BASE + "roles/")
        for i in range(8):
            Role.objects.create(code=f"more{i}", name="m")
        with CaptureQueriesContext(connection) as b:
            self.as_(self.admin).get(BASE + "roles/")
        self.assertEqual(len(a), len(b))

    def test_held_codes_agree_with_the_per_code_check(self):
        from api.access.roles import assignable, held_codes
        from api.core.permission_catalogue import CATALOGUE
        for user in (self.admin, self.limited, self.plain, self.root, self.learner):
            held = held_codes(user)
            for code in CATALOGUE:
                if assignable(code):
                    self.assertEqual(code in held, has_catalogue_permission(user, code), (user.email, code))

    def test_risk_marks(self):
        _, rows = self._queries(self.admin)
        risk = {r["code"]: r["risk"] for r in rows}
        self.assertEqual((risk["users.user.export"], risk["users.pii.reveal"], risk["users.grant.assign"],
                          risk["finance.refund.approve"], risk["ai_agent.approve"]),
                         ("export", "pii", "access", "money", "ai"))
        self.assertIsNone(risk["courses.course.view"])


class DirectoryTests(Base):
    def test_list_is_masked_and_search_needs_three_letters(self):
        r = self.as_(self.admin).get(BASE + "directory/?search=jane").json()
        self.assertEqual(r["count"], 1)
        row = r["results"][0]
        self.assertEqual((row["email"], row["name"]), ("j***@example.com", "J*** D***"))
        self.assertNotIn("jane.doe", str(r))
        self.assertEqual(self.as_(self.admin).get(BASE + "directory/?search=ja").status_code, 400)
        self.assertEqual(self.as_(self.admin).get(BASE + "directory/?page=x").status_code, 400)
        self.assertLessEqual(len(self.as_(self.admin).get(BASE + "directory/?page_size=9999").json()["results"]), 50)

    def test_detail_tabs_are_masked(self):
        give(self.target, "pricing.view", code="seen")
        r = self.as_(self.admin).get(f"{BASE}directory/{self.target.pk}/").json()
        self.assertEqual(r["overview"]["email"], "j***@example.com")
        self.assertEqual([x["code"] for x in r["access"]["roles"]], ["seen"])
        self.assertEqual(r["learning"], {"enrollments": {}, "total": 0})
        self.assertNotIn("jane.doe", str(r))
        self.assertEqual(self.as_(self.admin).get(f"{BASE}directory/99999/").status_code, 404)

    def test_list_needs_list_code_and_detail_needs_view_code(self):
        lister = User.objects.create_user(email="li@t.com", password=PW, is_staff=True)
        give(lister, "users.user.list")
        self.assertEqual(self.as_(lister).get(BASE + "directory/").status_code, 200)
        self.assertEqual(self.as_(lister).get(f"{BASE}directory/{self.target.pk}/").status_code, 403)

    def test_reveal_needs_reason_step_up_and_is_audited(self):
        url = f"directory/{self.target.pk}/reveal/"
        self.assertEqual(self.post(self.admin, url, {}).status_code, 400)
        self.stepup.return_value = None
        self.assertEqual(self.post(self.admin, url, {"reason": "ticket 5"}).status_code, 403)
        self.assertFalse(self.audit("user_pii_revealed").exists())
        self.stepup.return_value = timezone.now()
        r = self.post(self.admin, url, {"reason": "ticket 5"})
        self.assertEqual((r.status_code, r.json()["email"], r["Cache-Control"]), (200, "jane.doe@example.com", "no-store"))
        log = self.audit("user_pii_revealed").get()
        self.assertEqual((log.reason, log.object_id), ("ticket 5", str(self.target.pk)))
        self.assertNotIn("jane", str(log.changes))

    def test_reveal_needs_its_own_code_not_view(self):
        url = f"directory/{self.target.pk}/reveal/"
        self.assertEqual(self.post(self.limited, url, {"reason": "r"}).status_code, 403)
        self.assertFalse(self.audit("user_pii_revealed").exists())
        d = self.as_(self.limited).get(f"{BASE}directory/{self.target.pk}/").json()
        self.assertFalse(d["can_reveal"])
        self.assertTrue(self.as_(self.admin).get(f"{BASE}directory/{self.target.pk}/").json()["can_reveal"])

    def test_reveal_code_is_seeded_only_to_super_admin(self):
        from api.access.seed import seed_roles
        seed_roles()
        holders = set(RolePermission.objects.filter(code="users.pii.reveal").values_list("role__code", flat=True))
        self.assertIn("super_admin", holders)
        self.assertEqual(holders - {"super_admin"} - {r.code for r in Role.objects.filter(is_system=False)}, set())

    def test_search_without_the_reveal_code_matches_a_whole_email_only(self):
        c = self.as_(self.limited)
        self.assertEqual(c.get(BASE + "directory/?search=jane").json()["count"], 0)  # a prefix leaks nothing
        self.assertEqual(c.get(BASE + "directory/?search=example.com").json()["count"], 0)
        hit = c.get(BASE + "directory/?search=JANE.DOE@example.com").json()
        self.assertEqual((hit["count"], hit["results"][0]["email"], hit["can_reveal"]), (1, "j***@example.com", False))
        # with the code a partial search still works
        self.assertEqual(self.as_(self.admin).get(BASE + "directory/?search=jane").json()["count"], 1)

    def test_searches_are_audited_without_the_term_and_throttled(self):
        c = self.as_(self.limited)
        c.get(BASE + "directory/?search=jane.doe@example.com")
        log = self.audit("directory_search").get()
        self.assertEqual((log.changes["mode"], log.changes["results"], log.changes["term_len"]), ("exact_email", 1, 20))
        self.assertNotIn("jane", str(log.changes))
        self.assertEqual(len(log.changes["term_sha256"]), 12)
        c.get(BASE + "directory/")  # browsing is not a search: no new row
        self.assertEqual(self.audit("directory_search").count(), 1)
        cache.clear()
        with mock.patch.object(AdminDirectorySearchThrottle, "THROTTLE_RATES", {"admin_directory_search": "2/hour"}):
            codes = [c.get(BASE + "directory/?search=abcdef").status_code for _ in range(3)]
            self.assertEqual(c.get(BASE + "directory/").status_code, 200)
        self.assertEqual(codes, [200, 200, 429])

    def test_old_user_list_masks_without_the_reveal_code(self):
        url = "/api/v1/admin/users/"
        r = self.as_(self.limited).get(url + "?search=jane").json()
        self.assertEqual(r["count"], 0)
        r = self.as_(self.limited).get(url + "?search=jane.doe@example.com").json()
        row = r["results"][0]
        self.assertEqual((row["email"], row["first_name"], row["pii_masked"]), ("j***@example.com", "J***", True))
        row = self.as_(self.admin).get(url + "?search=jane").json()["results"][0]
        self.assertEqual((row["email"], row["first_name"], row["pii_masked"]), ("jane.doe@example.com", "Jane", False))

    def test_old_user_list_is_unchanged_while_the_flag_is_off(self):
        url = "/api/v1/admin/users/"
        with override_settings(ADMIN_ACCESS_ENABLED=False):
            r = self.as_(self.limited).get(url + "?search=jane").json()
            self.assertEqual(r["count"], 1)
            row = r["results"][0]
            self.assertEqual((row["email"], row["first_name"]), ("jane.doe@example.com", "Jane"))
            self.assertNotIn("pii_masked", row)

    def test_reveal_is_rate_limited(self):
        url = f"directory/{self.target.pk}/reveal/"
        with mock.patch.object(AdminPiiRevealThrottle, "THROTTLE_RATES", {"admin_pii_reveal": "2/hour"}):
            codes = [self.post(self.admin, url, {"reason": "r"}).status_code for _ in range(3)]
        self.assertEqual(codes, [200, 200, 429])
        self.assertEqual(self.audit("user_pii_revealed").count(), 2)
