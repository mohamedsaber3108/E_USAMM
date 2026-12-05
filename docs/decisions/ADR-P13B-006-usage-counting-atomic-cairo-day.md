# ADR-P13B-006: Usage counting: atomic in PostgreSQL, Cairo day, `ai_budget` stays as the outer fence

Status: proposed (slice 1). Default taken, owner may change.

## Context
`services/ai_budget.py` counts real model calls per day in `admin_ai.AIUsageDay` with one conditional UPDATE (`calls__lt=cap`). It fails closed. Caps come from env: `AI_DAILY_CALL_MAX` (1500, all users) and `AI_USER_DAILY_CALL_MAX` (50). It is applied inside `ai_service._call_api` through `reserve_call()`; the per-user part works only inside `ai_budget.for_user(...)`, which `ai_coach/views.py` and `admin_ai/views.py` use and `ai_workspace/views.py` does not. The day is `timezone.now().date()`, which is the **UTC** date (settings have `TIME_ZONE = "Africa/Cairo"` and `USE_TZ = True`, but `timezone.now()` returns UTC). Edge case 23 wants midnight Africa/Cairo, shown in the UI.

Redis is configured (`CACHES`, `django_rq`). Pack Part B asks whether hot counters should live in Redis.

## Decision
1. `UsageCounter` (unique `user`, `feature`, `period_key`) and `UsageEvent` (unique `idempotency_key`) live in PostgreSQL, the source of truth. `consume` is one conditional UPDATE (`used + n <= limit`), as `ai_budget` does today, inside one transaction with the `UsageEvent` insert. A duplicate `idempotency_key` returns the first result and counts once.
2. `period_key` for day features is the date in `FeatureDefinition.reset_timezone` (default `Africa/Cairo`), computed with `zoneinfo`. Month and week keys likewise. `resets_at` in the 402 body is the next boundary in UTC.
3. `ai_budget` is NOT replaced. It stays as the global cost cap and kill fence (PR5: "global spend cap + kill switch"). The entitlement quota is the per-user product limit. Both apply: the stricter one stops the call. Its UTC day is documented as a known difference; it is not changed in slice 1.
4. Redis counters are deferred (Part B 1). A benchmark task in slice 3 decides. Slice 1 uses no Redis for counters.
5. `refund_usage(idempotency_key)` decrements once, guarded by a `refunded_at` column on `UsageEvent`.
6. Credits: `CreditLedger` rows are immutable; the wallet balance is a cached sum. FIFO expiry is a query ordered by `expires_at`. `consume` takes allowance first, then credits, only when `FeatureDefinition.credit_cost` is set.

## Consequences
Two different "day" boundaries exist until `ai_budget` moves to the Cairo day. That is stated in the plan and in the UI copy task. Hot endpoints pay one extra UPDATE per call; this is acceptable at the pack's scale and is measured in slice 3.

## Rollback
Tables are additive. No endpoint calls `consume` in slice 1.
