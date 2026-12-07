"""Agent tool spec (P08 T2, ADR-P08-001).

A ToolSpec describes one tool the admin AI agent may call. The registry
(registry.py) wraps the existing allow-list in api.admin_ai.operator_policy;
it adds no new behaviour.
"""

from dataclasses import dataclass, field
from typing import Any, Callable, Optional

# Tool classes. Slice 1 has no sensitive_write tool; one cannot register
# while the switch is off (see registry.sensitive_write_enabled).
CLASS_READ = "read"
CLASS_DRAFT = "draft"
CLASS_SENSITIVE_WRITE = "sensitive_write"
TOOL_CLASSES = frozenset({CLASS_READ, CLASS_DRAFT, CLASS_SENSITIVE_WRITE})


class ToolRegistryError(ValueError):
    """A tool could not be registered or found. Never echoes argument values."""


class UnknownToolError(ToolRegistryError):
    """The tool name is not registered: refuse it."""


@dataclass(frozen=True)
class ToolSpec:
    name: str
    args_schema: dict  # JSON schema (draft 7 subset) for the arguments
    tool_class: str  # read | draft | sensitive_write
    permission: str  # permission code, e.g. "ai_agent.use"
    cost_estimate: float = 0.0  # rough USD per call; 0 = no model call
    executor: Optional[Callable[..., Any]] = None  # None: the view handler still runs it
    verifier: Optional[Callable[..., Any]] = None  # None: nothing to re-check for read tools
    description: str = field(default="", compare=False)

    def __post_init__(self):
        if not isinstance(self.name, str) or not self.name:
            raise ToolRegistryError("tool name must be non-empty text")
        if self.tool_class not in TOOL_CLASSES:
            raise ToolRegistryError("unknown tool class")
        if not isinstance(self.args_schema, dict):
            raise ToolRegistryError("args_schema must be an object")
        if not self.permission:
            raise ToolRegistryError("permission code is required")
