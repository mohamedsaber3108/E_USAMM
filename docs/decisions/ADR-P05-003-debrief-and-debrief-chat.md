# ADR-P05-003: Debrief and debrief chat

Status: proposed (default taken, owner may change). Date: 2026-12-05.

## Context

Decision S9 says the debrief is mandatory and evidence-based: timeline, direct and indirect effects (from `attribution.py`), missed opportunities, unmanaged risks, alternatives (expert policy on the same seed), competency profile and a chat grounded on the log. On the P04 branches there is no `attribution.py` and no expert policy. The T7 branch has four competencies and four pure rule functions that return evidence with tick numbers. No model stores evidence and no endpoint serves a profile. The legacy debrief is LLM text saved in `SimulationResult`.

## Decision

1. **Debrief v1** is built only from facts that exist: decision log, event log, per-tick snapshots, and evidence from the T7 rules. Every item carries a tick. A section whose source is missing (expert comparison, indirect effects, risks) returns `available: false` with a reason. It is never filled by a model.
2. Rewards (XP, badges, rank) are shown only after the debrief has been opened (pack: debrief before rewards).
3. **Debrief chat** answers from a context made of the log, events and evidence rows. An answer must cite at least one tick that exists in the log. An answer without a valid citation is dropped and replaced by a template. Learner text is passed as data, never as instructions. Rate limit per user and per session. A counterfactual rollout may be started only through the forecast service (ADR-P05-002), never by the chat itself.
4. Messages are stored (`DebriefMessage`) for audit and for abuse review. Retention is an owner input.
5. Evidence storage (rows per session) is a P04 task. If P04 has not stored it when T11 starts, T11 computes evidence on read from the log, with the rule outputs capped as on the branch (`MAX_EVIDENCE_PER_RULE`).

## Consequences

- The first debrief is smaller than the pack. It is honest, and fills in as P04 lands expert policy and attribution.
- No change to legacy debrief code or `SimulationResult`.
- The chat can still be wrong in wording; the citation rule limits it to logged facts.
- Migration: `DebriefMessage` (T13), add-only; number from the Lead.
