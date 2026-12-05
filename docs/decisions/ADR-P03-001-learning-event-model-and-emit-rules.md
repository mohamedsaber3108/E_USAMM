# ADR-P03-001: LearningEvent model and emit rules

Status: proposed. Phase P03 (A1). Default taken, owner may change.

## Context
A1 asks for `analytics.LearningEvent` (xAPI style) as the base for review, analytics, simulation evidence and win-back scoring. No such model is on main. P04, P07 and P10 plans all wait for it. ADR-P02-003 says P03 may put events in `api.learning`, which is not on main either. The pack says learner free text must never be stored in events.

## Options
1. `analytics.LearningEvent`, as the pack says. The app exists on main. No wait on P02.
2. `learning.LearningEvent` next to `ConceptMastery`. Needs the unmerged P02 task 8 first.
3. Reuse `analytics.UserActivity`. It has a different shape and is used by existing admin views; changing it risks them.

## Decision
Option 1. Fields: `id` uuid, `actor` FK, `verb`, `object_type`, `object_id`, `context` JSON, `result` JSON, `timestamp`, nullable `dedupe_key` (unique when set). Indexes (actor, timestamp) and (object_type, object_id).

Rules:
- `verb` is a fixed list in code (attempted, answered, completed, mastered, reviewed, hinted, asked_ai, started_sim, decided). A new verb is a code change, not data.
- `context` and `result` pass a validator: keys from an allow-list (course, lesson, card, concept, session, seed, difficulty, score, success, duration_sec, hint_level, rating), values only ids, numbers, booleans or short enum strings (at most 32 characters). Anything else is refused.
- `emit()` never raises into the caller. A failure is logged with the verb and object type only.
- `emit()` is called after the main write commits (`transaction.on_commit`), so a rolled back attempt leaves no event.
- Events are append-only. No update or delete path in code. Retention policy is open (owner input; legal for minors).
- Simulation events are emitted later by a P04/P05 adapter. P04 evidence reads its own log first (P04 plan).

## Consequences
- Additive migration, one table, no change to existing models.
- Write cost: one insert per attempt. Table growth needs a size check on staging before the flag is on for all users. If it grows too fast, partition by month in a later ADR.
- `UserActivity` stays. Nothing is migrated into events.
- If the owner prefers option 2, only the model location and one import change.
