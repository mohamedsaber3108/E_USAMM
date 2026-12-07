"""P13C T5: role-only pricing permission codes."""

from django.contrib.auth import get_user_model
from django.test import TestCase

from api.access.models import Grant, Role, RolePermission, UserRole
from api.access.seed import seed_roles
from api.core.permission_catalogue import CATALOGUE, can_grant, has_catalogue_permission

NEW_CODES = ("pricing.view", "pricing.package.edit", "pricing.package.publish", "pricing.override.grant")
OLD_FINANCE = (
    "finance.payment.view",
    "finance.payment.refund",
    "finance.refund.approve",
    "pricing.price.edit",
    "finance.report.export",
)


class PricingCodesTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.staff = User.objects.create_user(email="ps@example.com", password="pw-12345-x", is_staff=True)
        self.other = User.objects.create_user(email="po@example.com", password="pw-12345-x", is_staff=True)
        self.plain = User.objects.create_user(email="pp@example.com", password="pw-12345-x")
        self.root = User.objects.create_superuser(email="pr@example.com", password="pw-12345-x")
        seed_roles()

    def give_role(self, user, role_code):
        UserRole.objects.create(user=user, role=Role.objects.get(code=role_code))
        return get_user_model().objects.get(pk=user.pk)

    def test_new_codes_are_role_only(self):
        for code in NEW_CODES:
            perm = CATALOGUE[code]
            self.assertTrue(perm.role_only)
            self.assertEqual(perm.django_perm, "")

    def test_staff_without_grant_denied_superuser_allowed(self):
        for code in NEW_CODES:
            self.assertFalse(has_catalogue_permission(self.staff, code))
            self.assertTrue(has_catalogue_permission(self.root, code))

    def test_unknown_code_denied(self):
        self.assertFalse(has_catalogue_permission(self.root, "pricing.package.nope"))
        self.assertFalse(has_catalogue_permission(self.staff, "pricing.nope"))

    def test_non_staff_denied_even_with_grant(self):
        for code in NEW_CODES:
            Grant.objects.create(user=self.plain, code=code)
        plain = get_user_model().objects.get(pk=self.plain.pk)
        for code in NEW_CODES:
            self.assertFalse(has_catalogue_permission(plain, code))

    def test_grant_allows_only_that_code(self):
        Grant.objects.create(user=self.staff, code="pricing.view")
        self.assertTrue(has_catalogue_permission(self.staff, "pricing.view"))
        self.assertFalse(has_catalogue_permission(self.staff, "pricing.package.edit"))

    def test_role_matrix(self):
        expected = {
            "finance_operator": {"pricing.view"},
            "content_manager": {"pricing.view"},
            "super_admin": set(NEW_CODES),
            "analyst": set(),
            "support_agent": set(),
            "qa_operator": set(),
            "simulation_designer": set(),
        }
        for role_code, codes in expected.items():
            held = set(
                RolePermission.objects.filter(role__code=role_code, code__in=NEW_CODES).values_list("code", flat=True)
            )
            self.assertEqual(held, codes, role_code)

    def test_finance_operator_keeps_old_finance_codes(self):
        user = self.give_role(self.staff, "finance_operator")
        held = set(RolePermission.objects.filter(role__code="finance_operator").values_list("code", flat=True))
        self.assertIn("pricing.price.edit", held)
        self.assertIn("finance.payment.view", held)
        self.assertTrue(has_catalogue_permission(user, "pricing.view"))
        self.assertFalse(has_catalogue_permission(user, "pricing.package.edit"))
        self.assertFalse(has_catalogue_permission(user, "pricing.package.publish"))
        self.assertFalse(has_catalogue_permission(user, "pricing.override.grant"))

    def test_existing_codes_unchanged(self):
        for code in OLD_FINANCE:
            self.assertTrue(CATALOGUE[code].django_perm)
            self.assertFalse(CATALOGUE[code].role_only)
            self.assertFalse(has_catalogue_permission(self.staff, code))

    def test_ai_control_still_superuser_only(self):
        Grant.objects.create(user=self.staff, code="ai_control.manage")
        staff = get_user_model().objects.get(pk=self.staff.pk)
        self.assertFalse(has_catalogue_permission(staff, "ai_control.manage"))

    def test_no_self_grant_of_critical_code(self):
        Grant.objects.create(user=self.staff, code="pricing.package.publish")
        staff = get_user_model().objects.get(pk=self.staff.pk)
        self.assertFalse(can_grant(staff, "pricing.package.publish", target=staff))
        self.assertTrue(can_grant(staff, "pricing.package.publish", target=self.other))
        self.assertEqual(CATALOGUE["pricing.package.publish"].sensitivity, "critical")
        self.assertEqual(CATALOGUE["pricing.override.grant"].sensitivity, "critical")

    def test_seed_is_idempotent(self):
        before = RolePermission.objects.count()
        seed_roles()
        self.assertEqual(RolePermission.objects.count(), before)
