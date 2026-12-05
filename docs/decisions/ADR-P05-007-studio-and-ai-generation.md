# ADR-P05-007: Simulation Studio and AI generation

Status: proposed (default taken, owner may change). Date: 2026-12-05.

## Context

The pack (A4) asks for a Studio at `/admin/simulations`: list and filter, a visual editor with equation linter and live preview, a causal map, AI "generate with AI" that drafts a schema-validated definition and runs a balance job, playtest with a debug overlay, versioning with active sessions pinned, a diff view, and analytics. On main only `/admin/simulations/generate` exists (`AdminSimulationGenerator.tsx`, 697 lines; it generates legacy templates; internals not read). There is no definition model on main or on the T5 branch. `SimulationVersion` on main is a content update log. `@xyflow/react`, `recharts` and `@monaco-editor/react` are installed. The P04 expression language is a whitelisted AST evaluator (ADR-P04-001).

## Decision

1. **Studio is not in slice 1.** It needs the P04 definition store, validator and balance job. Slice 1 adds only a read-only admin list of presentation and advisors (T8) and a Daily Challenge override (T15).
2. **Studio order later:** (a) list and status; (b) JSON editor with schema errors and linter output using the P04 validator through an API (no second validator in the browser); (c) forms; (d) causal map read-only from the equations; (e) playtest; (f) diff; (g) AI draft.
3. **AI never publishes.** AI draft goes through the P04 schema check and a balance job. It lands as a draft with the balance report. A human with the right permission publishes. Publishing creates a new version. Active sessions keep their pinned version (decision S3).
4. **Permissions and audit.** Studio routes live in the P06 admin shell. Every write has a permission check and an audit row (global rule 6). New catalogue codes are asked from P06, not invented here.
5. **Debug overlay** (hidden variables, event probabilities) is served only to staff in playtest sessions, and playtest sessions never write rank rows, XP or certificates.

## Consequences

- No second definition store and no second validator.
- The legacy generator keeps working until a later removal phase.
- Cost of AI generation goes through the P18 AI budget controls; no direct provider call from Studio code.
