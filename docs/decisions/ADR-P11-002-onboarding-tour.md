# ADR-P11-002: Onboarding tour

Status: proposed (default taken, owner may change). Date: 2026-12-05.

## Context
P11 PART B item 2 asks for a tour of the new Player and the simulation command center. Neither screen exists yet (P01, P05). A tour engine already exists: `frontend/src/lib/onboarding/engine.ts`, `steps.ts`, `resetTour.ts`, test `engine.test.ts`, built on `driver.js`. RTL popover rules are in `index.css:495-505`. A migration removed `has_seen_tour` from the profile (`users/migrations/0008`, P00 F-09), so the seen-state lives elsewhere (not traced here).

## Decision
Reuse the engine. Add steps only when a screen ships. Rules for a new tour:
- 4 steps or fewer per screen, skippable, replayable from the help menu.
- Text from `en.json` and `ar.json`, never literals.
- Starts only after the first visit, never on top of a dialog, never when reduced motion is set and the step needs movement.
- Focus is trapped inside the popover and returns to the page on close.

## Consequences
- Nothing is built in slice 1.
- Where the seen-state is stored must be checked before the first new tour (not checked here).
