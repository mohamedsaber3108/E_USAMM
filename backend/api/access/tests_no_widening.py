"""P06-S2-T01 / P06 T3: seeding the catalogue and roles gives nobody a new right."""

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group, Permission
from django.core.management import call_command
from django.test import TestCase
from rest_framework.test import APIClient

from api.access.models import Role, RolePermission, UserRole
from api.core.permission_catalogue import CATALOGUE, has_catalogue_permission

SUPERUSER_ONLY = (
    "ai_control.manage", "ai_control.view_usage", "mailbox.manage_credentials",
    "users.user.set_status", "users.grant.manage", "ops.backup.record",
    "ops.flag.toggle", "ops.launch_state.view",
)


def _rights(users):
    return {
        name: {code: has_catalogue_permission(User.objects.get(pk=u.pk), code) for code in CATALOGUE}
        for name, u in users.items()
    }


User = get_user_model()


class SeedDoesNotWidenTests(TestCase):
    def setUp(self):
        mk = User.objects.create_user
        self.users = {
            "learner": mk(email="l@example.com", password="pw-12345-x"),
            "instructor": mk(email="i@example.com", password="pw-12345-x"),
            "staff": mk(email="s@example.com", password="pw-12345-x", is_staff=True),
            "finance_staff": mk(email="f@example.com", password="pw-12345-x", is_staff=True),
        }
        group, _ = Group.objects.get_or_create(name="Instructor")
        self.users["instructor"].groups.add(group)
        self.users["finance_staff"].user_permissions.add(
            Permission.objects.get(content_type__app_label="payments", codename="pricing_edit")
        )

    def test_rights_are_identical_before_and_after_seed_for_each_default_user(self):
        Role.objects.all().delete()  # the migration already seeded; start from "never seeded"
        before = _rights(self.users)
        call_command("seed_access_roles")
        call_command("seed_access_roles")  # twice: same result
        after = _rights(self.users)
        self.assertEqual(before, after)
        self.assertFalse(any(after["learner"].values()))
        self.assertFalse(any(after["instructor"].values()))
        self.assertTrue(after["finance_staff"]["pricing.price.edit"])
        self.assertFalse(after["staff"]["pricing.price.edit"])
        self.assertEqual({c for c, ok in after["staff"].items() if ok}, set())

    def test_migration_seed_is_already_there_and_a_second_run_changes_nothing(self):
        self.assertTrue(Role.objects.filter(code="super_admin", is_system=True).exists())
        snap = sorted(RolePermission.objects.values_list("role__code", "code"))
        call_command("seed_access_roles")
        self.assertEqual(snap, sorted(RolePermission.objects.values_list("role__code", "code")))
        self.assertEqual(UserRole.objects.count(), 0)  # nobody was given a role

    def test_superuser_only_codes_stay_superuser_only_even_with_super_admin_role(self):
        root = User.objects.create_superuser(email="r@example.com", password="pw-12345-x")
        holder = self.users["staff"]
        UserRole.objects.create(user=holder, role=Role.objects.get(code="super_admin"))
        holder = User.objects.get(pk=holder.pk)
        for code in SUPERUSER_ONLY:
            self.assertFalse(has_catalogue_permission(holder, code), code)
            self.assertTrue(has_catalogue_permission(root, code), code)


class T3EndpointTiersTests(TestCase):
    """The four admin_ai checks moved from local is-superuser classes to HasPermission codes."""

    def setUp(self):
        mk = User.objects.create_user
        self.staff = mk(email="ts@example.com", password="pw-12345-x", is_staff=True)
        self.root = User.objects.create_superuser(email="tr@example.com", password="pw-12345-x")
        self.target = mk(email="tt@example.com", password="pw-12345-x")

    def _call(self, user, method, path, body=None):
        c = APIClient(raise_request_exception=False)
        c.force_authenticate(user=User.objects.get(pk=user.pk))
        return getattr(c, method)("/api/v1/" + path, body or {}, format="json")

    def test_staff_denied_superuser_passes_permission(self):
        calls = [
            ("patch", f"admin/users/{self.target.id}/"),
            ("post", f"admin/users/{self.target.id}/grants/"),
            ("post", f"admin/users/{self.target.id}/grants/1/revoke/"),
            ("post", "admin/backup-status/"),
            ("post", "admin/feature-flags/"),
        ]
        for method, path in calls:
            self.assertEqual(self._call(self.staff, method, path).status_code, 403, path)
            self.assertNotEqual(self._call(self.root, method, path).status_code, 403, path)
        self.assertEqual(self._call(self.staff, "get", "admin/launch-state/").status_code, 403)
        self.assertEqual(self._call(self.root, "get", "admin/launch-state/").status_code, 200)

    def test_staff_can_still_read(self):
        self.assertEqual(self._call(self.staff, "get", "admin/backup-status/").status_code, 200)
        self.assertEqual(self._call(self.staff, "get", f"admin/users/{self.target.id}/grants/").status_code, 200)
