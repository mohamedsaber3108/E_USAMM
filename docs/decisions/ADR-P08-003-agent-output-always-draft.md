# ADR-P08-003: Agent output is always draft; no publish path in slice 1

Status: proposed. Follows the owner rule "AI-created content stays draft until the owner approves".

## Context

`AdminAIChatView._execute_course_plan` publishes a generated course when `publish_mode` is `auto`. `_handle_switch_mode` changes that mode. Both are blocked today only because `confirm_plan`, `confirm_latest` and `switch_mode` are not in `READ_ONLY_ACTIONS`. One edit to that list would let the model publish.

## Decision

- New draft tools use their own executors. They set `status="draft"` and never read `publish_mode`.
- The verifier re-reads the record from the database and fails the plan if status is not `draft`.
- Slice 1 has no tool that publishes, unpublishes, prices, activates a promo, refunds, deletes, archives or changes permissions. Duties (A6) later follow the same rule.
- Publish stays a human action in the existing admin screens.
- A test asserts that, with `publish_mode="auto"`, an agent-made course is `draft`.
- The old handlers are kept and not called by new code. A later PR may add a guard inside them.

## Alternatives

- Delete the old confirm path: forbidden (no deletes) and not needed.
- Let `auto` mode publish agent drafts: breaks the owner rule. Rejected.

## Risks and undo

Admins who expect auto-publish will see drafts. That is the intended behaviour.
