# ADR-P17-001: Where the card experience is stored

Status: proposed (default taken, owner may change). Date: 2026-12-05.

## Context
Pack P17 A1 allows a nullable JSON field `Card.experience` or a 1:1 model. `Card` (`backend/api/courses/models.py`) already carries `details`, `details_ar`, `variant`, `phase`. The legacy `CardSerializer` returns the whole `details` to every client. A scene needs a draft state, an editor name and a version, because AI output stays draft until the owner approves.

## Options
1. `Card.experience` JSON. One column, no join. No status, no author, and every legacy read path touches it.
2. 1:1 `CardExperience(card, spec, version, status, updated_by)`.

## Decision
Option 2. A card with no row, or a row with status `draft`, renders as today. `public_card()` adds the scene only when the flag is on and the status is `published`. The legacy serializers are not changed, so a draft cannot leak through them.

## Consequences
- One new table (migration number from the Lead). Reversible: drop the table.
- The Studio can save drafts and publish with an audit row.
- `Card` stays small and its existing tests do not move.
- One extra query on the card read; use `select_related`.
