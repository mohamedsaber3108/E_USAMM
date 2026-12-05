from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.test import SimpleTestCase, TestCase

from api.core.permission_catalogue import CATALOGUE, SENSITIVITY, has_catalogue_permission
from api.payments.models import FinancePermission


class CatalogueShapeTests(SimpleTestCase):
    def test_every_finance_perm_is_mapped(self):
        declared = {f"payments.{c}" for c, _ in FinancePermission._meta.permissions}
        mapped = {p.django_perm for p in CATALOGUE.values() if p.django_perm}
        self.assertEqual(declared, mapped)

    def test_codes_and_sensitivity_valid(self):
        for code, perm in CATALOGUE.items():
            self.assertEqual(code, perm.code)
            self.assertGreaterEqual(code.count("."), 1)  # ai_control.* has two parts
            self.assertIn(perm.sensitivity, SENSITIVITY)


class HasCataloguePermissionTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.staff = User.objects.create_user(
            email="cs@example.com", password="pw-12345-x", is_staff=True
        )
        self.root = User.objects.create_superuser(email="cr@example.com", password="pw-12345-x")

    def test_unknown_code_denied_even_for_superuser(self):
        self.assertFalse(has_catalogue_permission(self.root, "nope.nope.nope"))

    def test_staff_without_grant_denied(self):
        self.assertFalse(has_catalogue_permission(self.staff, "finance.payment.view"))

    def test_staff_with_django_grant_allowed_only_for_that_code(self):
        perm = Permission.objects.get(codename="payment_view", content_type__app_label="payments")
        self.staff.user_permissions.add(perm)
        staff = get_user_model().objects.get(pk=self.staff.pk)  # drop perm cache
        self.assertTrue(has_catalogue_permission(staff, "finance.payment.view"))
        self.assertFalse(has_catalogue_permission(staff, "finance.payment.refund"))

    def test_non_staff_with_grant_denied_staff_with_grant_allowed(self):
        User = get_user_model()
        perm = Permission.objects.get(codename="payment_view", content_type__app_label="payments")
        plain = User.objects.create_user(email="cn@example.com", password="pw-12345-x")
        plain.user_permissions.add(perm)
        self.staff.user_permissions.add(perm)
        plain = User.objects.get(pk=plain.pk)
        staff = User.objects.get(pk=self.staff.pk)
        self.assertFalse(has_catalogue_permission(plain, "finance.payment.view"))
        self.assertTrue(has_catalogue_permission(staff, "finance.payment.view"))

    def test_ai_control_superuser_only(self):
        plain = get_user_model().objects.create_user(email="ca@example.com", password="pw-12345-x")
        for code in ("ai_control.manage", "ai_control.view_usage"):
            self.assertFalse(has_catalogue_permission(plain, code))
            self.assertFalse(has_catalogue_permission(self.staff, code))
            self.assertTrue(has_catalogue_permission(self.root, code))
        self.assertEqual(CATALOGUE["ai_control.manage"].sensitivity, "critical")

    def test_superuser_allowed_inactive_and_anonymous_denied(self):
        self.assertTrue(has_catalogue_permission(self.root, "finance.report.export"))
        self.root.is_active = False
        self.assertFalse(has_catalogue_permission(self.root, "finance.report.export"))
        self.assertFalse(has_catalogue_permission(None, "finance.report.export"))
