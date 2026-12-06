# ADR-P05-001: Presentation data and scenario source

Status: proposed (default taken, owner may change). Date: 2026-12-05.

## Context

The learner shell needs a briefing (role, context, objectives, constraints, success criteria), advisor profiles, a tutorial flag and difficulty labels, in EN and AR. The P04 engine schema (T5 branch) holds only `vars`, `equations`, `noise`, `actions` and `sections`. A grep of `engine/` finds no NPC, rubric, objective or difficulty keys. The T5 runtime reads a fixture through an allow-list of one id (`SCENARIOS`). Decision S3 says definitions will live in the database with a version, owned by P04.

## Options

1. Put presentation inside the engine definition JSON. One artifact, but it changes the P04 schema and couples text edits to engine versions.
2. A separate additive record keyed by scenario id and locale. P04 schema stays untouched. Two records must be kept in step.
3. Hard-code text in the frontend. Fails rule 3 (backend is the source of truth) and the bilingual rule.

## Decision

Option 2. `ScenarioPresentation` (scenario id, locale, briefing JSON, tutorial flag, difficulty labels, status draft or published) and `AdvisorProfile`. Only published rows are served. A function `list_v2_scenarios()` is the one place the UI learns which scenarios exist. Today it reads the allow-list. When P04 stores definitions in the database, only that function changes.

## Consequences

- No change to the engine schema or to P04 files.
- Text is editable without a new engine version. A published presentation must still match a definition id; a check in the loader command rejects unknown ids.
- AI-drafted text stays draft until a human publishes it.
- Migration: yes (number from the Lead), add-only.
