# ADR-P02-003: ConceptMastery home and update rule

Status: proposed. Phase P02 (A4). Default taken, owner may change.

## Context
A4 names `learning.ConceptMastery(user, concept, p_mastery, attempts, last_seen, updated_at)`. There is no `learning` app on main. `knowledge.Concept` exists and has no user data. P03 owns LearningEvent and FSRS (07 ownership map) and also reads mastery. D9: rule-based now, pyBKT only after 10k attempts.

## Options
1. New app `api.learning` (matches the pack name). One INSTALLED_APPS line and one migration. P03 can add events and review state in the same app.
2. Put the model in `knowledge` (next to `Concept`). Mixes learner data into a content app that content managers edit.
3. Put it in `courses`. That app is already very large.

## Decision
Option 1: new app `api.learning`, model `ConceptMastery` with unique (user, concept). Created in task 8 of the plan, after P01 is merged.

Update rule (all numbers are settings with these defaults):
- Take the last 8 graded attempts for that user and concept, newest first.
- Weight of attempt i (0 = newest) is `0.8 ** i`.
- `p = sum(weight * score) / sum(weight)`; score is 0..1.
- Confidence adjust (ADR-P02-002): wrong with confidence >= 3 sets `misconception_flag` and counts as weight 1.5; right with confidence 1 counts as weight 0.5.
- Mastered when `p >= 0.8` (D9). Worked examples become optional when `p >= 0.85` (A4).
- With fewer than 3 attempts, `p` is stored but the concept is not "mastered".
- The same attempt id never counts twice.

## Consequences
- Pure function, no model call, same input gives same output (testable).
- Cross-app import: `learning` depends on `knowledge.Concept` and `courses.CardAttempt`; it must not be imported back from them (use a service call from the attempt view).
- If P03 prefers another home, only the model location changes; the rule lives in `services/concept_mastery.py`.
