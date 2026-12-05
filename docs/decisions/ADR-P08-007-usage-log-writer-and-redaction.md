# ADR-P08-007: Write AIUsageLog from the call path, with redaction

Status: proposed (default taken, owner may change).

## Context

`core.AIUsageLog` (feature, model_id, tokens, latency, user, success, error_message) is read by the admin dashboard and admin screen, but nothing in `backend/` writes it. Real counting is `AIUsageDay` (calls per day). The pack asks for per-tool and per-admin cost and redacted prompts and results.

## Decision

- Write one `AIUsageLog` row per model call from the Bedrock call path. `feature` is the task type value. `user` comes from the existing `ai_budget.for_user` context.
- Tokens come from the model response `usage` field when present, else zero. Not checked whether the current parser reads it.
- Prompts and answers are never stored in this table. `error_message` is cut to 200 characters and passed through the P18 log scrubber when it is available.
- Agent-level detail (tool name, redacted args, ids) goes to `AgentToolCall` and `AdminAuditLog`, not here.
- A failed log write is logged and ignored. It must never fail the model call.
- `AIUsageDay` caps stay as the hard stop. USD comes from P18 `AIBudget` later.

## Alternatives

- New usage table: duplicates a model that exists. Rejected.
- Log prompts for debugging: may hold learner text or secrets. Rejected.

## Risks and undo

One extra insert per AI call. Undo: remove the hook; the model stays.
