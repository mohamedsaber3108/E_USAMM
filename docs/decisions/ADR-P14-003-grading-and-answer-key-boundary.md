# ADR-P14-003: Grading and answer-key boundary

Status: proposed. Phase P14 (A2, A4, A10). Related: PE2, ADR-P02-005, rule 4 in `01_GLOBAL_RULES.md`.

## Context
- Legacy `PracticeSubmitView` scores with the AI (`_evaluate`) and trusts client output. Passing is `score >= pass_score` decided by the server; an unevaluated answer never passes (`tests_standard.py`).
- `PracticeProblemDetailSerializer` returns `expected_output` and `starter_code` to everyone. `solution` and `evaluation_guidance` are not returned.
- ADR-P02-005 chose a separate learner-safe read for new card variants and left legacy serializers unchanged.
- Pack: deterministic first; AI rubric only for open text; hidden tests and keys never reach the client.

## Options
1. Change the legacy view to grade deterministically when it can. Mixes two contracts in one endpoint and breaks old tests.
2. New endpoints under `/practice/v2/` with their own serializers; legacy untouched.
3. Keep AI scoring for everything.

## Decision
Option 2.
- Deterministic graders live in `services/practice_graders.py` (pure Python, no LLM, no network). Same input gives the same output.
- `ItemInstance.answer_key` and the template `answer_spec` are never put in a learner serializer. Learner serializers use an allow-list of fields, not a deny-list, so a new field is hidden by default.
- The attempt response returns: `correct`, `score`, `per_part` (right or wrong per part), a message key and text, `attempts`, and the worked solution only after a pass or after reveal. It never returns the expected value, the distractor tags or the tolerance.
- The `mcq_param` shuffle seed stays server-side and is never sent to the learner; the learner gets only the shown option positions and texts. `multi_select` returns no per-option marks to the learner by default (`per_part` is empty), because per-option marks over retries reveal the whole key. Integer input over about 100 digits is refused with `too_large` before any conversion.
- Attempts are idempotent: a header `Idempotency-Key` is unique per user; a replay returns the stored result and pays no second XP.
- Open-text families later use the legacy AI path as a rubric step. Its score never sets `correct` alone; deterministic checks (length, required elements) run first. That is a later ADR.
- Staff preview shows the key, in a staff-only endpoint, and is audited.

## Consequences
- Tests must assert, for each family, that no key field appears in any learner response (instance, attempt, hint, history).
- Two grading contracts exist side by side until legacy problems are moved to templates (later).
- The legacy `expected_output` leak is a separate REMAINING row; this ADR does not fix it.
