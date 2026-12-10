from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone

from api.access.models import Grant, Role, RolePermission, UserRole
from api.access.seed import STARTER_ROLES, seed_roles
from api.core.permission_catalogue import CATALOGUE, can_grant, has_catalogue_permission

VIEW = "finance.payment.view"
CRITICAL = "finance.refund.approve"


class AccessTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.staff = User.objects.create_user(email="a@example.com", password="pw-12345-x", is_staff=True)
        self.plain = User.objects.create_user(email="b@example.com", password="pw-12345-x")
        seed_roles()

    def fresh(self, user):
        return get_user_model().objects.get(pk=user.pk)

    def test_seed_idempotent_and_only_catalogue_codes(self):
        before = (Role.objects.count(), RolePermission.objects.count())
        call_command("seed_access_roles")
        self.assertEqual(before, (Role.objects.count(), RolePermission.objects.count()))
        self.assertEqual(Role.objects.count(), len(STARTER_ROLES))
        self.assertTrue(Role.objects.filter(is_system=False).count() == 0)
        for rp in RolePermission.objects.all():
            self.assertIn(rp.code, CATALOGUE)

    def test_role_grants_access(self):
        self.assertFalse(has_catalogue_permission(self.staff, VIEW))
        UserRole.objects.create(user=self.staff, role=Role.objects.get(code="analyst"))
        self.assertTrue(has_catalogue_permission(self.staff, VIEW))
        self.assertFalse(has_catalogue_permission(self.staff, CRITICAL))

    def test_grant_allows_and_expired_grant_denied(self):
        Grant.objects.create(user=self.staff, code=VIEW, expires_at=timezone.now() - timedelta(minutes=1))
        self.assertFalse(has_catalogue_permission(self.staff, VIEW))
        Grant.objects.create(user=self.staff, code=VIEW, expires_at=timezone.now() + timedelta(hours=1))
        self.assertTrue(has_catalogue_permission(self.staff, VIEW))

    def test_expired_role_denied(self):
        UserRole.objects.create(
            user=self.staff, role=Role.objects.get(code="analyst"),
            expires_at=timezone.now() - timedelta(minutes=1),
        )
        self.assertFalse(has_catalogue_permission(self.staff, VIEW))

    def test_non_staff_with_role_denied(self):
        UserRole.objects.create(user=self.plain, role=Role.objects.get(code="analyst"))
        Grant.objects.create(user=self.plain, code=VIEW)
        self.assertFalse(has_catalogue_permission(self.plain, VIEW))

    def test_revoking_role_denies(self):
        ur = UserRole.objects.create(user=self.staff, role=Role.objects.get(code="analyst"))
        self.assertTrue(has_catalogue_permission(self.fresh(self.staff), VIEW))
        ur.delete()
        self.assertFalse(has_catalogue_permission(self.fresh(self.staff), VIEW))

    def test_revoking_grant_denies(self):
        g = Grant.objects.create(user=self.staff, code=VIEW)
        self.assertTrue(has_catalogue_permission(self.fresh(self.staff), VIEW))
        g.delete()
        self.assertFalse(has_catalogue_permission(self.fresh(self.staff), VIEW))

    def test_inactive_user_denied(self):
        Grant.objects.create(user=self.staff, code=VIEW)
        UserRole.objects.create(user=self.staff, role=Role.objects.get(code="analyst"))
        self.assertTrue(has_catalogue_permission(self.fresh(self.staff), VIEW))
        self.staff.is_active = False
        self.staff.save()
        self.assertFalse(has_catalogue_permission(self.fresh(self.staff), VIEW))

    def test_access_lookup_uses_two_queries(self):
        UserRole.objects.create(user=self.staff, role=Role.objects.get(code="analyst"))
        user = self.fresh(self.staff)
        user.has_perm("payments.payment_view")  # warm Django's own perm cache
        with self.assertNumQueries(2):  # one Grant query, one RolePermission query
            self.assertTrue(has_catalogue_permission(user, VIEW))

    def test_future_dated_grant_and_role_ignored(self):
        future = timezone.now() + timedelta(hours=1)
        Grant.objects.create(user=self.staff, code=VIEW, granted_at=future)
        UserRole.objects.create(user=self.staff, role=Role.objects.get(code="analyst"), granted_at=future)
        self.assertFalse(has_catalogue_permission(self.fresh(self.staff), VIEW))
        Grant.objects.update(granted_at=timezone.now() - timedelta(minutes=1))
        self.assertTrue(has_catalogue_permission(self.fresh(self.staff), VIEW))
        Grant.objects.all().delete()
        self.assertFalse(has_catalogue_permission(self.fresh(self.staff), VIEW))  # role still future
        UserRole.objects.update(granted_at=timezone.now() - timedelta(minutes=1))
        self.assertTrue(has_catalogue_permission(self.fresh(self.staff), VIEW))

    def test_unknown_code_rejected_by_model_validation(self):
        with self.assertRaises(ValidationError):
            Grant(user=self.staff, code="nope.nope.nope").full_clean()

    def test_escalation_refused_without_holding_code(self):
        self.assertFalse(can_grant(self.staff, VIEW, self.plain))
        Grant.objects.create(user=self.staff, code=VIEW)
        self.assertTrue(can_grant(self.fresh(self.staff), VIEW, self.plain))
        self.assertFalse(can_grant(self.staff, "nope.nope.nope", self.plain))

    def test_catalogue_has_about_250_matrix_codes_and_seed_roles_hold_them(self):
        from api.core.permission_catalogue import MATRIX_ACTIONS, MATRIX_RESOURCES

        matrix = {f"{a}.{o}.{x}" for a, o in MATRIX_RESOURCES for x in MATRIX_ACTIONS}
        self.assertGreaterEqual(len(matrix), 250)
        self.assertTrue(matrix <= set(CATALOGUE))
        held = set(RolePermission.objects.filter(role__code="super_admin").values_list("code", flat=True))
        self.assertEqual(held, set(CATALOGUE))
        for code in ("content_manager", "analyst", "support_agent", "qa_operator", "simulation_designer"):
            self.assertFalse(matrix & set(RolePermission.objects.filter(role__code=code).values_list("code", flat=True)))

    def test_self_grant_of_critical_refused(self):
        Grant.objects.create(user=self.staff, code=CRITICAL)
        self.assertFalse(can_grant(self.staff, CRITICAL, self.staff))
        self.assertTrue(can_grant(self.staff, CRITICAL, self.plain))
