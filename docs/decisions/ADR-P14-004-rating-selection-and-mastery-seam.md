# ADR-P14-004: Rating, selection and the mastery seam

Status: proposed. Phase P14 (A5). Default taken, owner may change. Related: D8, D9 in `02_FINAL_DECISIONS.md`, ADR-P02-003.

## Context
- Pack: Elo per concept for learner and item, target success 0.70 to 0.85, interleave 2 to 3 concepts, avoid the same template within N items, add due FSRS reviews, feed `ConceptMastery` with lower weight than lesson exit tickets.
- On main there is `knowledge.Concept` and nothing else: no `ConceptMastery`, no `LearningEvent`, no FSRS model, no `learning` app. ADR-P02-003 puts `ConceptMastery` in a new app `api.learning` (plan task 8). P03 owns events and FSRS (file 07).
- Pack gives no start rating or K-factor.

## Options
1. Build Elo and mastery both in `practice`. Duplicates P02 and breaks file 07.
2. Elo in `practice` (it is P14 data: a learner's rating on a practice concept), mastery only through the P02 service.
3. No rating in slice 1; random pick.

## Decision
Option 2, built in slice 2 (plan T13 and T14); slice 1 stores the data they need (instance, concept links, correctness, hints, time).
- `LearnerSkillRating(user, concept, rating, attempts)` and `ItemStats` live in `practice`. Start rating 1000. K is 32 and falls to 16 after 30 attempts. All are settings.
- Item rating starts from template features (steps, concepts, bloom) and is recalibrated by a nightly rq job from `ItemStats`. Auto-flag for review: p_correct under 0.15 or over 0.97, high hint rate, many reports (pack A3 step 5). Flagging never retires by itself; staff decides.
- Selector: among published templates linked to the learner's goal concepts, pick the one with predicted success nearest 0.78 inside the 0.70 to 0.85 band; skip the same template inside the last N items (N is a setting, default 5); interleave related concepts from `ConceptRelationship`.
- Mastery: after a graded attempt call the P02 `concept_mastery` service with weight 0.3 (setting). If the service or the `learning` app is absent the hook does nothing. The hook is idempotent by attempt id. Practice writes competency evidence only through the P04 service, when it exists, with a source label `practice`.
- Practice never issues a simulation certificate and never writes simulation state.
- FSRS due items join the selector only after P03 ships the scheduler.

## Consequences
- Slice 1 has no adaptivity: the drill shows templates in a fixed order per concept.
- Elo numbers are guesses until real attempts exist (same stance as D9). Recalibration runs only after a minimum attempt count per item (setting).
- If P02 changes the `ConceptMastery` home, only the hook import changes.
