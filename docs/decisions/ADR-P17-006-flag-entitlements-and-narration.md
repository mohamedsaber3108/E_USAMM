# ADR-P17-006: Flag, entitlement keys and narration

Status: proposed (default taken, owner may change). Date: 2026-12-05.

## Context
Pack A5 and A9: TTS narration (Amazon Polly or similar), feature keys `cards.narration`, `cards.explore_mode`, `cards.bilingual_side_by_side`. Real code: no TTS code in `backend/`; P13B is not on main and its plan has no `cards.*` key. Journey routes use the setting `JOURNEY_V2_ENABLED` (default off).

## Decision
1. One flag `EXPERIENCE_ENGINE_ENABLED`, default off, same pattern as `JOURNEY_V2_ENABLED`. Off means no new route answers (404 after auth) and the learner read omits the scene.
2. Slice 1 enforces no entitlement. The three `cards.*` keys are requested for the P13B registry seed (T2). Enforcement waits for P13B `has()` and `consume()`.
3. Never gate the core lesson of a purchased course. Free plan: guided path plus a map of the current module; the map code in slice 1 shows everything the unlock policy allows.
4. Narration is slice 2. Before it: confirm an Arabic neural voice, price and cache plan in the existing account, and write captions first (captions are always on, so text is the source).

## Consequences
- Nothing changes for learners until the flag is on.
- No spend, no new account, no secret in slice 1.
