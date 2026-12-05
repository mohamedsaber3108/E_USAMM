# ADR-P02-002: Confidence-based marking

Status: proposed. Phase P02 (Part B 3). Default taken, owner may change.

## Context
A4 wants "high confidence plus wrong" to flag a misconception. `CardProgress.confidence` (1-4) exists on the P01 branch, but no endpoint or UI writes it. Asking confidence on every card slows learners.

## Options
1. Ask on every graded card.
2. Ask only on Exit Tickets and Module Mastery Checks, as one optional tap after the answer.
3. Never ask; infer from time and hints.

## Decision
Option 2. After the answer is graded, show four buttons (1 guessing, 2 unsure, 3 fairly sure, 4 sure). The tap is optional and does not block "Continue". Formative in-lesson cards do not ask.
- Mastery rule input: wrong with confidence 3 or 4 sets `misconception_flag` and adds weight to the miss; right with confidence 1 counts less.
- No tap means weight 1.0 (neutral). No penalty for skipping.
- The confidence value is never shown to other learners.

## Consequences
- No extra step on most cards.
- Less data than option 1; enough for exit tickets, where the decisions happen.
- Needs an EN and AR label set and a screen-reader label per button.
- Stored learner data: follows the privacy rules of P06/P09 (not checked here).
