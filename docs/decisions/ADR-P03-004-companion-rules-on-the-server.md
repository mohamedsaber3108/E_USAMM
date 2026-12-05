# ADR-P03-004: Companion rules run on the server

Status: proposed. Phase P03 (A3, decision D10). Default taken, owner may change.

## Context
Verified on main:
- `WorkspaceHintView` (`ai_workspace/views.py`) reads `level` (1 to 3) from the request body. A learner can ask level 3 first.
- Its prompt includes `card.details` as JSON. For quiz cards that JSON holds `correctAnswer`. The prompt tells the model not to give the answer, which is a request, not a control.
- `WorkspaceChatView` and `WorkspaceHintView` take any card id for any signed-in user: no enrollment check, no `ai_budget` call. `CoachChatView` has the per-user cap.
- `TutorHelpView` builds its prompt from `card_content` sent by the client. `SubmissionEvaluationView` uses a rubric sent by the client.
- `CardAttempt.hint_level_used` exists and is set from client input.
- `core.AIUsageLog` has no writer; ADR-P08-007 gives that to P08.
- P13B (`ai.masar.*`, `consume()`) is not on main. `services/ai_context.py` already exists for another job.

D10: four modes (Explain, Hint Ladder, Socratic Coach, Grader). Full solution only after 2 attempts. 07 says limits come from P13B features.

## Options
1. Move the rules (level, attempt count, key access, quota) to the server behind a flag; keep the prompts as the second line of defence.
2. Only improve prompts. Does not fix the leak or the level choice.
3. Wait for P13B and do everything at once. Leaves the leak open for a long time.

## Decision
Option 1.
- New `services/companion_context.py` (not `ai_context.py`). `build(user, card)` returns a public part and a private part. The private part (answer key, rubric, hidden tests) is never sent to the client and goes into a prompt only for the Grader mode, where it is required. Hint, Explain and Socratic prompts never contain it.
- Hint level is chosen by the server: count of this learner's hints on this card, plus the attempt rule. Level 3 and "worked step" need at least 2 failed `CardAttempt` rows on that card. The client `level` is ignored under the flag. A full solution is never produced in a hint.
- Enrollment check on chat, hint and evaluate (same rule as `CardActionView`: enrolled, or staff).
- `companion_quota.check(user)` wraps `ai_budget.for_user` today. P13B replaces the body with `consume("ai.masar.messages_per_day")` and nothing else changes. No new number is invented.
- `hint_level_used` is written by the server from its own count. Client values are ignored when a server count exists.
- Events: `hinted` and `asked_ai` carry ids and levels, never message text (ADR-P03-001). `AIUsageLog` is not written here (P08).
- Replies: at most 120 words by default (prompt rule and `max_tokens` cap), in the learner's language, technical terms in English. A cap on `max_tokens` is the control; the word limit is the prompt.
- Model tier: hints and Socratic use the cheap route, Grader the stronger one, through the existing task-type routing. Routing and keys belong to P18 (ADR-P08-004); P03 only picks the task type.
- Grader in slice 1 is not changed. Rubric-based grading with anchors is slice 2, after P02 grading tiers (ADR-P02-001).
- Roles (Guide, Tutor, Career Coach) are a P13B feature value `ai.masar.role`. Slice 1 has one default role (Tutor behaviour); no role switch in code.
- Flag `companion_v2` default off. With the flag off the endpoints behave as today.

## Consequences
- The key leak in the hint prompt is a live P1 today. A separate one-line PR that drops answer-key fields from the hint prompt can ship before this ADR is built.
- A learner who is stuck still gets help: level 1 and 2 are open from the first request; only the strongest help waits for 2 failed attempts. Progress is never blocked.
- Free chat (`WorkspaceChatView`) is covered by the enrollment check and quota only; mode selection in chat is slice 2.
- Tests assert on the built prompt string (key text absent), not on model output.
