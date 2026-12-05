# P01 Slice 1 Plan: Learning Journey Foundation

Base: origin/main e3af7f0. Branch: eusam/feat-p01-learning-journey.
Method: read `backend/api/courses/models.py`, `views.py`, `guided.py`, `urls.py`, `frontend/src/App.tsx`, migrations. Status docs were not trusted.

## 1. PART A classification

| Task | Status | Evidence |
|---|---|---|
| A1.1 `LearningObjective` | MISSING | no such class in `backend/api/courses/models.py` |
| A1.2 Card `lesson`, `phase`, `variant`, `objectives`, `concept`, `estimated_seconds`, `icap_level` | MISSING | `Card` (models.py ~l.539) has only `course` FK, `card_id`, `card_type`, `details`, `order`, `is_preview` |
| A1.3 Lesson `objectives`, `summary`, `unlock_rule` | MISSING | `Lesson` (~l.498) has title, type, position, estimated_min, xp_reward |
| A1.4 CourseModule `objectives`, `mastery_threshold` | MISSING | `CourseModule` (~l.466) |
| A1.5 Course `unlock_policy`, `mastery_threshold`, `structure_version` | MISSING | no `structure_version` anywhere in backend. Only `Course.learning_mode` (browse or guided) exists, migration 0111 |
| A1.6 CardProgress `attempts`, `time_spent_sec`, `confidence`, ... | MISSING | `CardProgress` (~l.806) has reveal and complete fields only |
| A1.7 `CardAttempt` | MISSING | none. Note `AssessmentAttempt` is the course-final exam, a different thing |
| A1.8 `LessonProgress`, `ModuleProgress` | MISSING | none |
| `Lesson` and `CourseModule` tables | PARTIAL | models and admin exist (`courses/admin.py`). Cards do not link to Lesson. Only seeds and `seed_c56.py` touch them |
| A2 `journeyize_courses` command | MISSING | `backend/api/courses/management/commands/` has no such command |
| A3 `journey_service.py` | MISSING | not in `backend/services/` |
| A3 `can_access` unlock server-side | PARTIAL | `guided.py` `is_locked` is called in `CardActionView.post` (`views.py` ~l.250). It is card-order only, answers HTTP 403 `card_locked`, not 423 |
| A4 journey API | MISSING | `urls.py` has no `journey/` routes |
| A5 `/learn/:slug` player | MISSING | `frontend/src/App.tsx` l.165 only has `/player/:slug` to `CoursePlayer` |
| A5 Review mode (flip grid) | REAL | the existing `CoursePlayer` is the grid |
| A6 tests | MISSING for journey. Guided mode has tests: `tests_guided_mode.py`, `tests_learning_mode_admin.py` |

## 2. Pack versus code conflicts

1. Pack says `unlock_policy` default `mastery`. Code already has `learning_mode` browse or guided, default browse, live in prod. Resolution: new `unlock_policy` is read only when `structure_version=2`. For v1 courses `learning_mode` stays the only rule. See ADR-P01-001.
2. Pack says locked returns 423. Existing guided lock returns 403 `card_locked`. Keep 403 for v1. 423 only on v2 journey endpoints.
3. Pack says "Lesson exists but cards are NOT linked". Correct. Also no seed makes lessons for real courses.
4. Pack says the Lesson `unlock_rule` JSON. Not needed in slice 1 (see ADR-P01-002 on flags).
5. Pack says `Card.card_id` stays unique per course. Kept.
6. Global rules say flags via PlatformSettings/P06 registry. P06 is not built. Slice 1 uses an env/settings flag `JOURNEY_V2_ENABLED` (default off), to be mapped into the P06 registry later.
7. Pack A5 says the old player redirects to `/learn` for v2. No frontend in slice 1.

## 3. Ordered small additive tasks

| # | Task | Files | Migration | Test |
|---|---|---|---|---|
| 1 | `Course.structure_version` (int, default 1) and flag `JOURNEY_V2_ENABLED` (default off) and helper `journey_enabled(course)` | `courses/models.py`, `migrations/0112_course_structure_version.py`, `config/settings/base.py`, `courses/journey_flag.py` | yes, one AddField, with default | new `tests_journey_foundation.py`: default is 1, flag off means false, flag on + v2 means true, enroll and card reveal still work |
| 2 | Course `unlock_policy`, `mastery_threshold` | models, migration 0113 | yes, AddField | default values, guided v1 unchanged |
| 3 | `LearningObjective` model | models, migration | yes, CreateModel | create and order |
| 4 | Card `lesson` FK null, `phase`, `variant`, `estimated_seconds` | models, migration | yes, nullable AddField | existing card save and scaffolding validator unchanged |
| 5 | Lesson and Module additive fields | models, migration | yes | admin still loads |
| 6 | `CardProgress` extra fields and `CardAttempt` | models, migration | yes | reveal/complete still write the old fields |
| 7 | `LessonProgress`, `ModuleProgress` (decision in ADR-P01-003) | models, migration | yes | recompute is idempotent |
| 8 | `services/journey_service.py`: outline, next_card, recompute, can_access | new file | no | unlock matrix, resume |
| 9 | Journey API `/courses/<slug>/journey/...` behind flag, 404 when flag off or v1 | `courses/views_journey.py`, `urls.py` | no | unenrolled 403, v1 404 |
| 10 | `journeyize_courses` dry run, then `--apply` plus `JourneyMigrationLog` | command, model | yes (new table) | idempotent, content untouched |
| 11 | Frontend `/learn/:slug` player and sidebar (extract cards from `CoursePlayer.tsx`) | frontend | no | vitest reducer, Playwright smoke |
| 12 | Pilot courses JS Essentials and one Marketing course | data command | no | gate run EN and AR |

Slice 1 implements task 1 only.

## 4. What will not change

- URLs: `/player/:slug`, `/api/v1/courses/...`, card reveal and complete endpoints.
- `CoursePlayer.tsx` and the flip grid.
- Certificates, `CertificateTemplate`, orders, payments, bundles.
- Existing user data: enrollments, `CardProgress`, `learning_mode`, `progress_percentage`.
- `Card`, `Lesson`, `CourseModule` columns: nothing renamed, nothing dropped.
- Course `structure_version` stays 1 for all existing rows. The flag is off by default.

## 5. Risks and checks

- Adding a column with a default on `courses_course` is a quick metadata change on Postgres 11+. Undo: the migration is reversible (drop only the new column).
- Not run: full test suite, Postgres, frontend. Measurement for ADR-P01-003 (200 cards x 1,000 enrollments) not run yet.

## 6. ADRs written

- `ADR-P01-001-unlock-policy-vs-learning-mode.md`
- `ADR-P01-002-journey-feature-flag.md`
- `ADR-P01-003-lessonprogress-materialized.md`
