"""
P26 copilot execute tools endpoint.

Item: E (P26 copilot: execute tools endpoint)
Flag: ADMIN_COPILOT_WRITE_ENABLED (default OFF)

This module provides a controlled way for the copilot to execute WRITE tools
with explicit confirmation, audit logging, and safety guards.

ALLOW-LIST: Only explicitly allowed write tools can be executed.
DENY-LIST: Secrets, deletions, refunds, and role changes are always blocked.
"""
import logging
from typing import Any

from django.conf import settings
from django.utils import timezone

from api.core.audit import record as audit_record
from services.agent_tools.base import CLASS_SENSITIVE_WRITE, ToolSpec, UnknownToolError
from services.agent_tools.registry import ToolRegistry, schema_from_rules

logger = logging.getLogger(__name__)

PERMISSION = "ai_agent.use"

# Allowed write tools (allow-list)
ALLOWED_WRITE_TOOLS = {
    # Content operations
    "publish_course": "Publish a draft course",
    "unpublish_course": "Unpublish a course",
    # User operations (no role changes)
    "send_user_notification": "Send a notification to a user",
    # Bundle operations
    "add_course_to_bundle": "Add a course to a bundle",
}

# Always denied operations (deny-list)
DENIED_OPERATIONS = {
    # Security-critical
    "delete_user", "delete_course", "delete_bundle", "delete_order",
    "refund_order", "partial_refund",
    "change_role", "grant_admin", "revoke_admin", "change_permission",
    # Secret/credential operations
    "rotate_key", "update_secret", "set_api_key", "expose_vault",
}


def enabled():
    """Check if write tools are enabled."""
    return bool(getattr(settings, "ADMIN_COPILOT_WRITE_ENABLED", False))


def is_tool_allowed(tool_name: str) -> bool:
    """Check if a tool is in the allow-list and not in deny-list."""
    if tool_name in DENIED_OPERATIONS:
        return False
    return tool_name in ALLOWED_WRITE_TOOLS


def is_tool_denied(tool_name: str) -> bool:
    """Check if a tool is explicitly denied."""
    return tool_name in DENIED_OPERATIONS


def validate_confirmation(confirmation_token: str, expected_token: str) -> bool:
    """Validate that the confirmation token matches."""
    return bool(confirmation_token and confirmation_token == expected_token)


def audit_execute(user, tool_name: str, args: dict, result: dict, request=None):
    """Audit log for tool execution."""
    audit_record(
        user=user,
        action="copilot_execute_tool",
        object_type="AdminCopilot",
        object_id="",
        object_label=tool_name,
        changes={"tool": tool_name, "args": args, "result": result},
        request=request,
        strict=True,
    )


def execute_tool(tool_name: str, args: dict, user, request=None, confirmation_token: str = None, expected_token: str = None) -> dict:
    """
    Execute a write tool with safety checks.
    
    Returns:
        {"success": bool, "result": any, "error": str|null}
    """
    # Check feature flag
    if not enabled():
        return {"success": False, "error": "Write tools are disabled", "result": None}
    
    # Check deny-list first
    if is_tool_denied(tool_name):
        logger.warning("Copilot denied tool %s by user %s", tool_name, user.pk)
        return {
            "success": False,
            "error": f"Tool '{tool_name}' is not allowed for security reasons",
            "result": None
        }
    
    # Check allow-list
    if not is_tool_allowed(tool_name):
        return {
            "success": False,
            "error": f"Tool '{tool_name}' is not in the allowed list",
            "result": None
        }
    
    # Validate confirmation (required for write operations)
    if not validate_confirmation(confirmation_token or "", expected_token or ""):
        return {
            "success": False,
            "error": "Confirmation token required for write operations",
            "result": None
        }
    
    # Execute the tool (stub implementation - actual tools will be added later)
    try:
        result = _execute_stub(tool_name, args, user)
        
        # Audit the execution
        audit_execute(user, tool_name, args, result, request)
        
        return {"success": True, "result": result, "error": None}
    except Exception as e:
        logger.exception("Copilot tool execution failed: %s", tool_name)
        return {"success": False, "error": str(e), "result": None}


def _execute_stub(tool_name: str, args: dict, user) -> dict:
    """
    Stub executor for allowed tools.
    Actual implementation will be wired in a later phase.
    """
    return {
        "tool": tool_name,
        "status": "stub",
        "message": f"Tool '{tool_name}' executed (stub)",
        "timestamp": timezone.now().isoformat(),
        "args": args,
    }


# Tool registry for write tools (for future use)
WRITE_TOOLS_REGISTRY = ToolRegistry()

# Register allowed write tools (stub specs)
for _name, _desc in ALLOWED_WRITE_TOOLS.items():
    WRITE_TOOLS_REGISTRY.register(ToolSpec(
        name=_name,
        args_schema={},  # Will be defined when tools are implemented
        tool_class=CLASS_SENSITIVE_WRITE,
        permission=PERMISSION,
        executor=lambda args, name=_name: _execute_stub(name, args, None),
        description=_desc,
    ))
