# ADR-P08-001: Tool registry wraps the existing allow-list

Status: proposed (default taken, owner may change).

## Context

The pack wants `services/agent_tools/` with a spec per tool. Today the only gate is `api/admin_ai/operator_policy.py`: `READ_ONLY_ACTIONS` (8 names) and `PARAM_RULES`. Tests depend on it (`tests_operator_policy.py`, `tests_tool_safety.py`).

## Decision

- Add a registry with `ToolSpec`: name, JSON-schema args, class (`read`, `draft`, `reversible_write`, `sensitive_write`), permission code, cost estimate, executor, verifier.
- Register the 8 existing actions first. A parity test fails if registry names and `READ_ONLY_ACTIONS` differ.
- Until parity holds, `operator_policy` stays the authority. After, it imports from the registry.
- Registration of `reversible_write` or `sensitive_write` is refused while no owner-approved flag exists. Slice 1 registers none.

## Alternatives

- Replace the allow-list at once: risks a gap in a security gate. Rejected.
- Two lists in parallel with no test: they drift. Rejected.

## Risks and undo

Small. Undo: remove the new package; the old file is untouched until parity.
