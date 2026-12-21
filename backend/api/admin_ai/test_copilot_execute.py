"""
Tests for P26 copilot execute tools endpoint.

Item: E (P26 copilot: execute tools endpoint)
Flag: ADMIN_COPILOT_WRITE_ENABLED (default OFF)
"""
from django.test import TestCase, override_settings
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from api.access.models import Grant

from . import copilot_execute

User = get_user_model()


class CopilotExecuteModuleTest(TestCase):
    """Test copilot_execute module functions."""
    
    def test_is_tool_allowed_for_allowed_tools(self):
        """Allowed tools return True."""
        self.assertTrue(copilot_execute.is_tool_allowed("publish_course"))
        self.assertTrue(copilot_execute.is_tool_allowed("send_user_notification"))
    
    def test_is_tool_allowed_for_unknown_tools(self):
        """Unknown tools return False."""
        self.assertFalse(copilot_execute.is_tool_allowed("unknown_tool"))
        self.assertFalse(copilot_execute.is_tool_allowed("random_action"))
    
    def test_is_tool_denied_for_denied_operations(self):
        """Denied operations return True for is_tool_denied."""
        self.assertTrue(copilot_execute.is_tool_denied("delete_user"))
        self.assertTrue(copilot_execute.is_tool_denied("refund_order"))
        self.assertTrue(copilot_execute.is_tool_denied("change_role"))
    
    def test_denied_tools_not_allowed(self):
        """Denied tools are not allowed even if they appear in checks."""
        self.assertFalse(copilot_execute.is_tool_allowed("delete_user"))
        self.assertFalse(copilot_execute.is_tool_allowed("refund_order"))
    
    def test_validate_confirmation(self):
        """Confirmation token validation."""
        self.assertTrue(copilot_execute.validate_confirmation("abc123", "abc123"))
        self.assertFalse(copilot_execute.validate_confirmation("wrong", "abc123"))
        self.assertFalse(copilot_execute.validate_confirmation("", "abc123"))
    
    @override_settings(ADMIN_COPILOT_WRITE_ENABLED=False)
    def test_execute_disabled(self):
        """Execute returns error when disabled."""
        result = copilot_execute.execute_tool(
            tool_name="publish_course",
            args={},
            user=None,
            confirmation_token="abc",
            expected_token="abc",
        )
        self.assertFalse(result["success"])
        self.assertIn("disabled", result["error"])


class CopilotExecuteViewTest(TestCase):
    """Test copilot execute API endpoint."""
    
    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            email="admin@example.com",
            password="pwd",
            is_staff=True,
        )
        Grant.objects.create(user=self.user, code="ai_agent.use")
        self.client.force_authenticate(user=self.user)
    
    @override_settings(ADMIN_COPILOT_WRITE_ENABLED=False)
    def test_execute_endpoint_disabled(self):
        """Execute endpoint returns 503 when disabled."""
        response = self.client.post("/api/v1/admin/copilot/execute/", {
            "tool": "publish_course",
            "args": {},
            "confirmation_token": "abc",
            "expected_token": "abc",
        }, format="json")
        self.assertEqual(response.status_code, 503)
    
    @override_settings(ADMIN_COPILOT_WRITE_ENABLED=True)
    def test_execute_endpoint_missing_tool(self):
        """Execute endpoint requires tool name."""
        response = self.client.post("/api/v1/admin/copilot/execute/", {
            "args": {},
        }, format="json")
        self.assertEqual(response.status_code, 400)
    
    def test_allowed_tools_endpoint(self):
        """Allowed tools endpoint returns list."""
        response = self.client.get("/api/v1/admin/copilot/tools/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("allowed_tools", response.data)
        self.assertIn("descriptions", response.data)


class CopilotDeniedOperationsTest(TestCase):
    """Test that dangerous operations are always denied."""
    
    def test_delete_operations_denied(self):
        """Delete operations are always denied."""
        for tool in ["delete_user", "delete_course", "delete_bundle", "delete_order"]:
            self.assertTrue(copilot_execute.is_tool_denied(tool))
            self.assertFalse(copilot_execute.is_tool_allowed(tool))
    
    def test_refund_operations_denied(self):
        """Refund operations are always denied."""
        for tool in ["refund_order", "partial_refund"]:
            self.assertTrue(copilot_execute.is_tool_denied(tool))
            self.assertFalse(copilot_execute.is_tool_allowed(tool))
    
    def test_role_operations_denied(self):
        """Role change operations are always denied."""
        for tool in ["change_role", "grant_admin", "revoke_admin", "change_permission"]:
            self.assertTrue(copilot_execute.is_tool_denied(tool))
            self.assertFalse(copilot_execute.is_tool_allowed(tool))
    
    def test_secret_operations_denied(self):
        """Secret operations are always denied."""
        for tool in ["rotate_key", "update_secret", "set_api_key", "expose_vault"]:
            self.assertTrue(copilot_execute.is_tool_denied(tool))
            self.assertFalse(copilot_execute.is_tool_allowed(tool))
