# ADR-P10-001: Program app and how items point at content

Status: proposed. Default taken, owner may change. Phase P10 (A1, decision D13).

## Context
D13 says one `Program` model with `kind = diploma | training`, and bundles stay the commercial wrapper. There is no `programs` app. Existing groupings: `bundles.Bundle` (unordered M2M lists, no required flag), `courses.CourseBundle`, `simulations.CareerJourney` with ordered `JourneySimulation`, and `careers.Roadmap`. The pack writes `ProgramItem(... ref id ...)`.

## Options
1. One new app `api.programs`; items use typed nullable FKs (`course`, `simulation_template`) plus a check that exactly one is set for those types.
2. Same app; items use `item_type` plus an untyped integer `ref_id`.
3. Extend `bundles.Bundle` with order and required flags.

## Decision
Option 1.
- An untyped id (option 2) can point at a deleted row and cannot use `on_delete=PROTECT`. Typed FKs use `PROTECT`, so a course in a published program cannot be deleted by mistake.
- Option 3 changes a live commercial model and mixes selling with learning structure.
- Item types session, assignment and capstone are added later as their own tables or new typed FKs. Slice 1 allows only `course` and `simulation`.
- `Program` has no price. Price and access come from P07 and P13B (ADR-P10-006).
- `CareerJourney` and `Roadmap` are not reused or changed.

## Consequences
- Each new item type needs a migration. This is a small cost for safe references.
- A later admin may want to turn a `Bundle` into a program. That is a data task, not part of slice 1.
- Course counts are never fixed in code (repo rule: minimum 35 courses, not a fixed target). The number of items is whatever admin sets.
