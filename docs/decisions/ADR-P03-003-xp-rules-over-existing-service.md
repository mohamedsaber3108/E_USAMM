# ADR-P03-003: XP rules table over the existing service

Status: proposed. Phase P03 (A4, decision D7). Default taken, owner may change.

## Context
XP amounts live in three code places: `XP_REWARDS` in `services/gamification_service.py`, `xp_map` inside `CardActionView._complete`, and the milestone dict in `tasks/gamification_tasks.update_daily_streak`. XP is granted from at least six call sites (`courses/views.py`, `core/engines/gamification.py`, `tasks/gamification_tasks.py`, `tasks/ai_tasks.py`, `practice/views.py`, simulation views). `award_xp` is idempotent on (user, source, source_type, source_id). D7: no XP for revealing; XP comes from mastery, correct retrieval, artifact quality, review streaks, simulation decision quality. P14 and P05 must send XP through the P03 rules engine (07 addendum).

## Options
1. New `XPRule` table and one entry function `xp_for_event`, with the old dicts as fallback. Call sites move one at a time.
2. Edit the dicts in place. No admin editing; fails the pack.
3. Replace `award_xp`. Breaks six callers and the idempotency tests.

## Decision
Option 1.
- `XPRule(verb, conditions JSON, xp, active, order, created_by, updated_at)`. `conditions` holds only: `min_score`, `first_attempt`, `card_type`, `max_hint_level`, `hint_multipliers`. Unknown keys are refused at save.
- `xp_for_event(user, verb, ctx)`: first matching active rule by `order`, else the old dict value, else 0 for unknown verbs from new code (old behaviour of `award_xp(..., amount=None)` defaulting to 10 is kept for old callers only).
- It always ends in `GamificationService.award_xp`, so the unique key and the level logic do not change.
- Under flag `gamification_v2`: knowledge, power and discussion cards with no graded answer give 0 XP. A card reveal already gives 0 on main. With the flag off, behaviour equals today.
- Hint multiplier: read `CardAttempt.hint_level_used` as set by the server (ADR-P03-004). Never below 0. Never blocks completion.
- Admin edits need a permission check, an audit row, and a range check (0 to 1000). Rows are deactivated, not deleted.
- Seed command writes today's values so turning the flag on changes nothing until an admin edits a rule.
- Badge XP, challenge XP and streak milestone XP keep their own paths in slice 1; they move to rules in a later task.

## Consequences
- One migration (table). No change to `XPTransaction`.
- Duplicate-source rule: a rule must give a stable `source_id` (card id, lesson id, session id). A rule with no stable id would pay once ever (the streak bug, ADR-P03-005).
- `check_all_badges` runs after each XP award and issues one query per active badge. It is not changed here; measure before adding evidence badges.
- Numbers for new verbs (module mastered, review session, artifact level 3) are owner inputs; defaults are the nearest existing value.
