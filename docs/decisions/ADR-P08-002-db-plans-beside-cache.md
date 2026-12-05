# ADR-P08-002: Agent plans and tool calls are stored in the database

Status: proposed (default taken, owner may change).

## Context

`AdminAIService.store_plan` keeps plans in `django.core.cache` for 600 seconds under `admin_plan:<uuid>`. A restart or cache flush loses them. They leave no record of who approved what. The pack says "keep plan storage" and also asks for audit and verify-from-DB.

## Decision

- Add `AgentPlan` and `AgentToolCall` in `admin_ai` (additive migration, numbered after P18's 0008).
- Behind flag `AGENT_PLANS_DB` (default off). Off means the cache path works exactly as today.
- Plan states move forward only: proposed, approved, running, done, failed, cancelled, expired.
- Rows hold redacted arguments and result summaries with record ids. Never the full prompt, never a secret.
- Approval is by a user other than the model; the approver id is stored. Duplicate approve runs the job once.

## Alternatives

- Keep cache only: no audit, lost plans. Rejected.
- Replace the cache code: breaks the "keep" line and old tests. Rejected.

## Risks and undo

One migration, two new tables, no change to old tables. Undo: set the flag off; tables stay unused.
