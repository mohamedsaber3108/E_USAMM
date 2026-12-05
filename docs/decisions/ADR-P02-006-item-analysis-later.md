# ADR-P02-006: Item-analysis dashboard (deferred)

Status: proposed, not for slice 1. Phase P02 (Part B 2).

## Context
A3 wants a question bank with discrimination stats updated nightly. There is no question bank and no attempt volume yet. `CardAttempt` exists only on the P01 branches, with the flag off.

## Decision
Defer until the question bank exists (plan task 12) and attempts have collected. Design to follow then:
- Per item: p-value (share correct), discrimination (point-biserial against total score of the same lesson check), distractor efficiency (share choosing each wrong option).
- Computed by a nightly django-rq job into a read model (A8 style), never on the request path. Needs at least 30 attempts per item before a number is shown.
- Auto-flags for content managers: p-value under 0.2 or over 0.95, discrimination under 0.1, a distractor chosen by under 5%. A flag opens a review task; it never edits or hides an item by itself.
- Shown in the admin content area owned by P07.

## Consequences
- Nothing is built now. No schema change.
- Plan task 4 stores the full attempt result so these numbers can be computed later without a data change.
