"""Tool registry (P08 T2, ADR-P08-001): a typed view over operator_policy.

The 8 existing chat actions are registered as read or preview-draft tools.
Their argument rules come from operator_policy.PARAM_RULES, and validation
calls operator_policy.validate_params, so the two cannot drift apart.
operator_policy.READ_ONLY_ACTIONS stays the gate that runs first and stays
fail-closed; this registry adds no new behaviour.
"""

import os

from api.admin_ai.operator_policy import PARAM_RULES, READ_ONLY_ACTIONS, validate_params

from .base import (
    CLASS_DRAFT,
    CLASS_READ,
    CLASS_SENSITIVE_WRITE,
    ToolRegistryError,
    ToolSpec,
    UnknownToolError,
)

PERMISSION_USE = "ai_agent.use"  # code is added to the catalogue in P08 T3

# Preview tools: a plan is cached, nothing is saved. All others only read.
_DRAFT_PREVIEW = frozenset({"create_course", "create_bundle"})


def sensitive_write_enabled():
    """Switch for sensitive_write tools. Off unless the env value is exactly 1/true/yes/on."""
    return os.environ.get("AGENT_SENSITIVE_WRITE_ENABLED", "").strip().lower() in {"1", "true", "yes", "on"}


def schema_from_rules(rules):
    """Turn one PARAM_RULES entry into a JSON schema (additionalProperties false)."""
    props = {}
    for key, rule in rules.items():
        kind = rule[0]
        if kind is str:
            props[key] = {"type": "string", "maxLength": rule[1]}
        elif kind == "int":
            props[key] = {"type": "integer", "minimum": rule[1], "maximum": rule[2]}
        elif kind == "choice":
            props[key] = {"type": "string", "enum": list(rule[1:])}
        else:
            raise ToolRegistryError(f"unknown rule kind for {str(key)[:100]}")
    return {"type": "object", "properties": props, "additionalProperties": False}


class ToolRegistry:
    def __init__(self):
        self._tools = {}

    def register(self, spec):
        if not isinstance(spec, ToolSpec):
            raise ToolRegistryError("spec must be a ToolSpec")
        if spec.tool_class == CLASS_SENSITIVE_WRITE and not sensitive_write_enabled():
            raise ToolRegistryError("sensitive_write tools cannot register while the switch is off")
        if spec.name in self._tools:
            raise ToolRegistryError(f"tool already registered: {spec.name[:100]}")
        self._tools[spec.name] = spec
        return spec

    def lookup(self, name):
        """Return the spec, or raise UnknownToolError (fail closed, also for non-text names)."""
        if not isinstance(name, str) or name not in self._tools:
            raise UnknownToolError("unknown tool")
        return self._tools[name]

    def names(self):
        return frozenset(self._tools)

    def validate_args(self, name, args):
        """Clean args like operator_policy.validate_params. Unknown tool raises UnknownToolError."""
        self.lookup(name)
        return validate_params(name, args)


def _register_existing(reg):
    for name in sorted(READ_ONLY_ACTIONS):
        reg.register(ToolSpec(
            name=name,
            args_schema=schema_from_rules(PARAM_RULES.get(name, {})),
            tool_class=CLASS_DRAFT if name in _DRAFT_PREVIEW else CLASS_READ,
            permission=PERMISSION_USE,
            description="existing admin chat action (handler stays in admin_ai.views)",
        ))


registry = ToolRegistry()
_register_existing(registry)

register = registry.register
lookup = registry.lookup
