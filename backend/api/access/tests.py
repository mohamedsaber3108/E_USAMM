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

    def test_unknown_code_rejected_by_model_validation(self):
        with self.assertRaises(ValidationError):
            Grant(user=self.staff, code="nope.nope.nope").full_clean()

    def test_escalation_refused_without_holding_code(self):
        self.assertFalse(can_grant(self.staff, VIEW, self.plain))
        Grant.objects.create(user=self.staff, code=VIEW)
        self.assertTrue(can_grant(self.fresh(self.staff), VIEW, self.plain))
        self.assertFalse(can_grant(self.staff, "nope.nope.nope", self.plain))

    def test_self_grant_of_critical_refused(self):
        Grant.objects.create(user=self.staff, code=CRITICAL)
        self.assertFalse(can_grant(self.staff, CRITICAL, self.staff))
        self.assertTrue(can_grant(self.staff, CRITICAL, self.plain))
