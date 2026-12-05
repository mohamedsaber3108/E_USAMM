# ADR-P10-003: Completion rules and where program progress is stored

Status: proposed. Default taken, owner may change. Phase P10 (A1, A2, A3).

## Context
Three progress stores exist: `CourseEnrollment` (`status`, `progress_percentage`, `completed_at`; `require_assessment` can hold a finished course back from "completed"), P01 `LessonProgress` and `ModuleProgress`, and `bundles.UserBundle` (`progress_percentage` plus `completed_courses` JSON lists). The pack asks for "progress materialization" and for completion rules with attendance, assignments and a final assessment. `SimulationTemplate.is_capstone` says "required for course certificate" but nothing enforces it.

## Options
1. Program-owned rows (`ProgramEnrollment`, `ProgramItemProgress`) that are recomputed from sources on demand and on events.
2. Compute on every read from course rows, store nothing.
3. Reuse `UserBundle` JSON lists.

## Decision
Option 1.
- Source of truth for a course item stays `CourseEnrollment.status == "completed"`. Program code only reads it. It never sets a course complete.
- `recompute(enrollment)` is idempotent: it rebuilds `ProgramItemProgress` rows from sources and sets the program status. Same inputs, same rows.
- `completion_rules` JSON, checked on save: `min_required_items` (default: all items marked required), `ordered` (bool), `requires_sim_verified` (bool, default false), and, from slice 2 only, `min_attendance_pct`, `min_assignment_score`, `final_assessment_item`. Unknown keys are rejected. There is no fixed or capped number of items.
- Option 2 is slow for a list page and cannot show dates. Option 3 stores JSON that cannot be queried per item.
- The course-level `is_capstone` flag is not used. A program capstone is its own required item (slice 2).
- Spaced review items after a session need P03 and are not part of this rule.

## Consequences
- A short delay is possible between a course finishing and the program row updating if recompute runs on an event. Slice 1 calls `recompute` on read of the detail and the progress endpoints, so the learner sees the right state.
- The attendance, assignment and final-assessment keys are rejected by the validator in slice 1. They would have no data to act on, and a silent no-op could let a learner finish early. Slice 2 allows them when sessions exist.
