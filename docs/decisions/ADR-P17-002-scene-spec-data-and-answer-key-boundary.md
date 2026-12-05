# ADR-P17-002: Scene spec is data, and the answer-key boundary

Status: proposed (default taken, owner may change). Date: 2026-12-05.

## Context
Pack A2: AI never writes React or JS for cards. It writes a validated JSON scene spec. P02 ADR-P02-005 puts every answer key on the server. `card_public.strip_server_only()` (branch `eusam/feat-p02-card-public`) removes keys such as `explanation`, `answer`, `answers`, `solution`, `outcome`, `rubric`, `correctAnswer` at any depth, ignoring case. `predict_reveal` needs a truth that the learner must not see before committing.

## Decision
1. The spec is JSON only. The validator is pure Python (`services/scene_spec.py`), shaped like `card_variants.validate_details`: it returns a list of error strings. Limits: 3-9 beats, at most 24 elements, at most 8 ops per beat, 12x8 grid, both languages on every text, every op target exists, style values are design tokens only. No URLs, no HTML, no script text; text is rendered as text.
2. Spec key names must not match the strip list. The validator rejects them with a clear message, so the strip never silently deletes part of a scene.
3. Data that must stay hidden (the `predict_reveal` result) is stored in a separate server-only block of the spec. The learner read removes that block. The reveal comes from the beat complete response after the learner commits a prediction.
4. The same spec is checked on save, on publish and in tests. The browser trusts only what the learner read returns.

## Consequences
- A generator cannot make a scene that breaks the boundary.
- A new block that needs hidden data must say so in its schema, and the learner-read test lists it.
- Spec version number is stored so later schema changes can be migrated.
