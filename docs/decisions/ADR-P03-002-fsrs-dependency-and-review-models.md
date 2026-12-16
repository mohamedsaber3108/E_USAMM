# ADR-P03-002: FSRS dependency and review models

Status: accepted (P27-01; build rules in ADR-P27-001: `py-fsrs` without the optimizer extra, `ts-fsrs` rejected). Phase P03 (A2, decision D8). Default taken, owner may change.

## Context
D8: `py-fsrs` (MIT) is the scheduler of record; `ts-fsrs` only for client preview. Global rule 8 requires a record of name, version, license, reason and alternatives before any dependency is added. No `fsrs` is in `backend/pyproject.toml`. The `learning` app is not on main; `ConceptMastery` lives in it only on `eusam/feat-p02-concept-mastery` (ADR-P02-003).

## Options
1. `py-fsrs` as the pack says.
2. Write a small SM-2 scheduler (about 40 lines, no dependency). Simpler, worse retention results; the pack picked FSRS on purpose.
3. Run the scheduler in the browser (`ts-fsrs`). The client could be changed by the learner; the server must own due dates.

## Decision
Option 1. One wrapper file, `services/fsrs_scheduler.py`, is the only importer of `fsrs`. It takes time as an argument and never calls the clock, so tests are exact. State is stored as JSON in `ReviewItem.fsrs_state`.

Models in `api.learning` (the home chosen in ADR-P02-003):
- `ReviewItem(user, source_type, source_id, fsrs_state, due_at, last_review_at, lapses, suspended)`. `source_type` is one of card, concept, takeaway, missed_question. Unique (user, source_type, source_id). Index (user, due_at).
- `ReviewLog(item, rating, reviewed_at, state_before, state_after, duration_ms)`. Append-only.

Rules:
- The app shell is created by P02 task 8. P03 adds models only after that PR is merged. If it slips, the Lead decides who creates the shell (plan section 3, rule 2). Never two apps.
- Dependency entry goes in `docs/decisions/DEPENDENCIES.md` in the same PR: name, version, MIT, why, alternatives above. The version is pinned in `uv.lock`. The version is read at install time, not guessed here.
- `GET /review/today` returns at most N items (setting, default 10), only from courses the learner is enrolled in, interleaved across courses. Grading input is the four ratings. A free-text answer is not stored on the log.
- Seeding is idempotent through the unique key.
- Retention test (30 days after completion) is slice 2.

## Consequences
- One new runtime dependency, license checked at PR time. The license text is verified from the package metadata in that PR, not assumed.
- Migration is additive.
- If FSRS parameters need tuning later, a per-user parameter field can be added; not in slice 1.
