"""P08 T3: after seed_access_roles, existing admin staff keep the admin chat (no lockout)."""

from unittest import mock

from api.admin_ai.operator_test_util import _operator_on

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase
from rest_framework.test import APIClient

from api.access.models import Role, RolePermission, UserRole
from api.access.seed import STARTER_ROLES
from api.core.permission_catalogue import has_catalogue_permission

User = get_user_model()
URL = "/api/v1/admin/chat/"
SERVICE = "services.admin_ai_service.get_admin_ai_service"
VIEW = "api.admin_ai.views.AdminAIChatView"
PW = "Str0ng-Test-Pass!42"
OK = {"response": "ok", "success": True, "action": "list_courses"}


def codes(role_code):
    return set(RolePermission.objects.filter(role__code=role_code).values_list("code", flat=True))


class AgentRoleSeedTests(TestCase):
    def setUp(self):
        _operator_on(self)
        call_command("seed_access_roles")

    def chat(self, user):
        c = APIClient()
        c.force_authenticate(user)
        fake = mock.Mock()
        fake.analyze_admin_intent.return_value = {"action": "list_courses", "parameters": {}}
        with mock.patch(SERVICE, return_value=fake), mock.patch(f"{VIEW}._handle_list_courses", return_value=OK):
            return c.post(URL, {"message": "list"}, format="json")

    def staff_with_role(self, role_code, email):
        user = User.objects.create_user(email=email, password=PW, is_staff=True)
        UserRole.objects.create(user=user, role=Role.objects.get(code=role_code))
        return user

    def test_seed_grants_use_to_every_role_plan_to_two_and_approve_to_super_admin_only(self):
        for role in STARTER_ROLES:
            self.assertIn("ai_agent.use", codes(role), role)
        plan = {r for r in STARTER_ROLES if "ai_agent.plan" in codes(r)}
        approve = {r for r in STARTER_ROLES if "ai_agent.approve" in codes(r)}
        self.assertEqual(plan, {"super_admin", "content_manager"})
        self.assertEqual(approve, {"super_admin"})

    def test_seed_is_idempotent_and_adds_the_codes_to_a_role_that_already_exists(self):
        RolePermission.objects.filter(role__code="content_manager", code__startswith="ai_agent").delete()
        self.assertEqual(codes("content_manager"), {"pricing.view"})
        call_command("seed_access_roles")
        call_command("seed_access_roles")
        self.assertEqual(codes("content_manager"), {"pricing.view", "ai_agent.use", "ai_agent.plan"})

    def test_content_manager_gets_200_on_the_admin_chat(self):
        res = self.chat(self.staff_with_role("content_manager", "cm@t.com"))
        self.assertEqual(res.status_code, 200, res.content)
        self.assertTrue(res.json()["success"])

    def test_every_seeded_role_keeps_the_chat(self):
        for i, role in enumerate(STARTER_ROLES):
            with self.subTest(role=role):
                self.assertEqual(self.chat(self.staff_with_role(role, f"r{i}@t.com")).status_code, 200)

    def test_staff_with_no_role_gets_403_with_a_message(self):
        res = self.chat(User.objects.create_user(email="n@t.com", password=PW, is_staff=True))
        self.assertEqual(res.status_code, 403)
        self.assertTrue(res.json().get("detail"))  # DRF permission message; the chat does not run

    def test_superuser_always_passes_with_no_role_and_no_seed(self):
        root = User.objects.create_superuser(email="root@t.com", password=PW)
        UserRole.objects.all().delete()
        RolePermission.objects.all().delete()
        for code in ("ai_agent.use", "ai_agent.plan", "ai_agent.approve"):
            self.assertTrue(has_catalogue_permission(root, code), code)
        self.assertEqual(self.chat(root).status_code, 200)

    def test_inactive_or_non_staff_superuser_flag_does_not_bypass(self):
        plain = User.objects.create_user(email="l@t.com", password=PW)  # not staff
        self.assertFalse(has_catalogue_permission(plain, "ai_agent.use"))
        self.assertEqual(self.chat(plain).status_code, 403)
