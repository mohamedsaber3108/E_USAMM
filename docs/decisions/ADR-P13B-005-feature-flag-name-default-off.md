# ADR-P13B-005: Flag `entitlements.enforce`, default off

Status: proposed (slice 1). Default taken, owner may change.

## Context
Flags live in `backend/api/admin_ai/flags.py` (`MODULES` = (key, group, default_enabled)). The evaluator (ADR-P06-006) returns False for a key not in `MODULES` and uses the listed default when there is no row. `ADR-P06-001` extends this table and keeps one flag store. Settings also hold `PlatformSettings.feature_*` (P18 bridges later).

## Decision
- One new key `entitlements.enforce`, group `billing`, default **off**, added to `MODULES` in task T1. A second key is not added.
- Off means: every existing endpoint behaves exactly as today. The engine functions still exist and still deny unknown keys when called (ADR-P13B-003), but no existing view calls them.
- On means: the wired endpoints (slice 2, one task per endpoint group) consult the engine. A wired endpoint reads the flag per request through `is_enabled("entitlements.enforce", user)`, so `rollout_pct` can enable it for a few users first.
- Kill switch: the existing `kill_switch` column (P06 branch) turns enforcement off at once.
- The flag is NOT sent to the browser (`client_visible` False). The browser learns about locks from the 402 body and from `/api/v1/me/entitlements`.
- Go-live (P18) turns it on only after `audit_feature_wiring --strict` passes and the owner approves a package seed.

## Why one flag
Per-feature flags would make 40+ keys. Per-feature switching is already a data change: set a feature's default value or a package value in the admin (no code change, pack gate).

## Rollback
Set the flag off or enable the kill switch. No data change.
