# ADR-P18-008: Kill switch, budgets and hot rotation without Redis

Status: proposed. Default taken, owner may change.

## Context
The pack asks for a global "AI paused" switch, a per-task switch, USD and token budgets, and a Redis message so every worker picks up a rotated key. Code facts (release 1):
- The resolver cache key holds the credential `version`; `resolve()` reads the database on every `.client` access. A rotation bumps `version`, so the next call rebuilds the client in every process. No Redis is needed.
- Real caps are env call counts in `services/ai_budget.py` (`AI_DAILY_CALL_MAX`, `AI_USER_DAILY_CALL_MAX`), counted in `AIUsageDay`.
- `AIBudget` rows exist but nothing reads them. `AIUsageLog` is never written (P08 task T1 adds the writer).
- The module registry (`admin_ai/flags.py`) has a kill-switch field in its evaluator (ADR-P06-006).

## Decision
1. **Hot rotation**: no Redis. Keep the database read per call. Add a short TTL cache only if a profile shows the read cost, and test that rotation still lands within that TTL.
2. **Global pause**: a new registry module `ai_core` (default on). The evaluator's kill switch turns AI off. No new table.
3. **Per-task pause**: new boolean `AITaskRoute.paused`. Pausing a task with no row creates a row from the code defaults, paused.
4. **Paused behaviour**: `AIService` makes no provider call and returns the same "AI not configured" result that callers already handle, with reason `ai_paused`. The learner UI shows one EN/AR message. Non-AI learning keeps working. It never raises.
5. **If the flag read fails** (database down): AI stays on and one warning is logged. Reason: a database fault must not turn off learning, and the env call caps still bound the cost. (The opposite choice, fail closed, is correct for payments and not for this.)
6. **Budgets**: `AI_BUDGET_V2_ENABLED` (env, default off). On: `reserve_call` also reads enabled `AIBudget` rows (calls, tokens, USD). USD uses a price table kept in code and shown to the admin. A breach falls to the next cheaper model in the chain, else refuses. An alert row is written at `alert_pct`. Env call caps remain the hard stop.
7. Budgets and the usage board wait for P08 T1 (usage rows). Without rows they would show zero and look healthy.

## Alternatives
- Redis pub/sub for rotation: adds a moving part for no gain here. Rejected.
- A new kill-switch table: duplicates the registry. Rejected.
- Fail closed on flag read error: one database blip would stop all AI. Rejected for this switch.

## Consequences
- Every AI call does a flag read. The registry read is one query; add caching only if measured.
- A price table in code can drift from real prices. Show "estimate" in the UI.

## Risks and undo
T14 touches the call path of every AI feature. Undo: revert it; the `ai_core` row has no effect then. `AI_BUDGET_V2_ENABLED=false` returns to env caps.
