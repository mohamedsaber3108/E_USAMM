# ADR-P01-003: LessonProgress materialized or computed on read

Status: proposed, measurement pending. Phase P01 PART B item 1.

## Context
The sidebar needs status and mastery for every lesson on each page load. Pack scale: 200 cards per course, 1,000 enrollments.

## Options
1. Materialized `LessonProgress` and `ModuleProgress` rows, recomputed by a service after each attempt.
2. Compute on read from `CardProgress` with one grouped query.

## Decision (provisional)
Option 1, as the pack says, but only after task 7. Rows are written only by `recompute_progress`, never by hand. Before task 7 starts, run the benchmark (200 cards x 1,000 enrollments, local sqlite and Postgres) and write the numbers here. If option 2 answers in under 50 ms for one enrollment, switch to option 2 and skip the tables.

## Consequences
- Option 1 adds write cost per attempt and two tables to keep in sync.
- Option 2 adds no tables and cannot drift. This is why the benchmark comes first.
- Not measured yet. No number in this file is a result.
