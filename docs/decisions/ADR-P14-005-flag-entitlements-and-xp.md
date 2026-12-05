# ADR-P14-005: Flag, entitlements and XP

Status: proposed. Phase P14 (A7, A9). Default taken, owner may change. Related: PR3 in `02_FINAL_DECISIONS.md`, P13B plan, ADR-P13B-005.

## Context
- No flag exists for the new practice paths. The nearest pattern is `SANDBOX_STAFF_ONLY` (`sandbox/flags.py`): an env value parsed fail closed.
- P06 flag evaluator (ADR-P06-006) is not the live mechanism on main for new code in this app.
- No `billing` app (P13B) on main. P13B plan T2 seeds the `practice.*` keys and says `practice.problems_per_day` is an alias of `practice.items_per_day`; wiring "practice submit" is slice 2 of P13B behind `entitlements.enforce` (default off).
- Today practice list and detail are public and submit needs sign-in; there is no limit except the global DRF throttle (user 1200/min).
- Legacy XP pays on every pass, keyed by attempt id (`views.py`).

## Options
1. Wait for P13B and P06 before shipping anything.
2. Ship v2 behind a local flag and a one-function seam that asks P13B when it exists and allows when it does not.
3. Hard-code limits in practice.

## Decision
Option 2.
- Flag `PRACTICE_V2_ENABLED`, env parsed fail closed (only an explicit on value turns it on), default off. When off, every v2 URL answers 404 and the Drill tab hides. A second flag `PRACTICE_ADAPTIVE` (default off) gates slice 2 selection.
- Seam `practice/entitlements.py`: `check(user, key)` returns allowed when `api.billing` is not installed; otherwise it calls the P13B service and maps a denial to the 402 body defined in ADR-P13B-003. Keys used: `practice.items_per_day` (consume on `next/`), `practice.families`, `practice.server_grading`, `practice.exam_prep`, `practice.interview_prep`, `practice.ai_review`, `practice.solution_gallery`. Slice 1 uses the first two only. Free-tier defaults equal today (unlimited), so nothing locks out.
- Access order follows file 07 section 2: sign-in, then entitlement (402), then unlock policy if the template is tied to a course lesson (423).
- XP: through `get_gamification_service().award_xp` only. For v2: source `practice_item`, source id = instance id (one payment per instance). Amount: base from the template difficulty, minus 25 percent per hint used, floor 1 on first pass; zero after reveal. No XP for repeat passes. Rule values are settings and are replaced by the P03 rules engine when it exists.
- Throttle: new scope `practice_v2` (default 60/min per user) so a script cannot spin instances.
- `/admin/practice` and staff endpoints use staff permission now; they move to P06 `practice.*` catalogue codes once P06 merges.
- No billing data, no price and no package value is written by P14.

## Consequences
- Production behaviour is unchanged until the owner turns the flag on.
- When P13B enforcement turns on, only `entitlements.py` changes.
- v2 XP rules differ from legacy (legacy pays repeat passes). A REMAINING row records the legacy behaviour; it is not changed here.
- Owner can change defaults (limits, XP, throttle) without code changes once they are settings.
