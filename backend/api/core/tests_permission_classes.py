from types import SimpleNamespace

from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser, Permission
from django.test import TestCase

from api.core.permission_classes import HasPermission

User = get_user_model()
CODE = "finance.payment.view"


def _allowed(user, code=CODE):
    return HasPermission.for_code(code)().has_permission(SimpleNamespace(user=user), None)


class HasPermissionTests(TestCase):
    def setUp(self):
        self.perm = Permission.objects.get(codename="payment_view", content_type__app_label="payments")

    def _user(self, email, staff, grant):
        user = User.objects.create_user(email=email, password="pw-12345-x", is_staff=staff)
        if grant:
            user.user_permissions.add(self.perm)
        return User.objects.get(pk=user.pk)

    def test_anonymous_denied(self):
        self.assertFalse(_allowed(AnonymousUser()))

    def test_non_staff_with_grant_denied(self):
        self.assertFalse(_allowed(self._user("p1@t.com", False, True)))

    def test_staff_without_grant_denied(self):
        self.assertFalse(_allowed(self._user("p2@t.com", True, False)))

    def test_staff_with_grant_allowed_only_for_that_code(self):
        user = self._user("p3@t.com", True, True)
        self.assertTrue(_allowed(user))
        self.assertFalse(_allowed(user, "finance.payment.refund"))

    def test_unknown_code_denied(self):
        self.assertFalse(_allowed(self._user("p4@t.com", True, True), "no.such.code"))

    def test_base_class_without_code_denied(self):
        user = self._user("p5@t.com", True, True)
        self.assertFalse(HasPermission().has_permission(SimpleNamespace(user=user), None))
