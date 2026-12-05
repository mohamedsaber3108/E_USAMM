# P01 — Learning Journey Foundation

Send with `01_GLOBAL_RULES.md`. Decisions: `02_FINAL_DECISIONS.md` D1–D5, D12.

## Goal
Turn the course from a flat grid of flip cards into a structured Learning Journey (Course → Module → Lesson → Card) with a new Player, sidebar, resume, and objectives — without breaking any existing course, enrollment, progress or certificate.

## PART A — EXECUTE

### A1. Data model (additive migrations only)
1. `courses.LearningObjective`: `course` FK, `module` FK null, `lesson` FK null, `text`, `text_ar`, `bloom_level` (remember/understand/apply/analyze/evaluate/create), `order`, `concept` FK null → `knowledge.Concept`.
2. `Card` new fields: `lesson` FK null → `Lesson` (related_name `cards`), `phase` CharField choices `hook, activate, explore, explain, worked_example, faded_example, check, practice, reflect, takeaways` (null), `variant` CharField default `""`, `objectives` M2M → `LearningObjective` (blank), `concept` FK null → `knowledge.Concept`, `estimated_seconds` int default 60, `icap_level` (passive/active/constructive/interactive, computed from type+variant on save).
3. `Lesson` new fields: `objectives` M2M, `summary`, `summary_ar`, `unlock_rule` JSON default `{}`.
4. `CourseModule` new fields: `objectives` M2M, `mastery_threshold` float null (falls back to course).
5. `Course` new fields: `unlock_policy` (`free|sequential|mastery`, default `mastery`), `mastery_threshold` float default 0.8, `structure_version` int default 1 (1 = legacy flat, 2 = journey).
6. `CardProgress` new fields: `attempts` int, `time_spent_sec` int, `confidence` smallint null (1–4), `first_attempt_correct` bool null, `last_attempt_at`.
7. New `courses.CardAttempt` (enrollment, card, answer JSON, is_correct, score float, time_spent_sec, hint_level_used, created_at) — full attempt history; `CardProgress` remains the summary.
8. New `courses.LessonProgress` (enrollment, lesson, status `locked|available|in_progress|completed|mastered`, mastery float, started_at, completed_at) and `ModuleProgress` (same idea) — materialized for fast sidebar; recomputed by a service, never edited by hand.

### A2. Legacy migration (data migration + management command)
- Command `python manage.py journeyize_courses [--course-id] [--dry-run]`: for courses with `structure_version=1`, create (if missing) one module per ~3 lessons and lessons of ~8 cards following existing `order`; assign `phase` heuristically (first knowledge → hook/explain, quiz → check, action → practice, discussion → reflect, power → takeaways); set `structure_version=2` only when `--apply`.
- Must be idempotent, reversible (store mapping in a `JourneyMigrationLog` table), and never change card content.
- Dry-run prints a table per course. Run on staging copy first.

### A3. Services (`backend/services/journey_service.py`)
- `get_course_outline(user, course)` → modules → lessons → card stubs with status, mastery, locked reason.
- `next_card(enrollment)` → resume point (first incomplete card in first unlocked lesson).
- `recompute_progress(enrollment)` → updates Lesson/ModuleProgress and `CourseEnrollment.progress_percentage` (keep existing field semantics for compatibility).
- `can_access(enrollment, card)` enforces `unlock_policy` server-side (also inside the existing reveal/complete endpoints — return 423 with reason when locked).
- Legacy courses (`structure_version=1`) keep current behavior exactly.

### A4. API (`/api/v1/courses/<slug>/journey/…`)
- `GET outline`, `GET resume`, `GET lessons/<id>` (cards in phase order), `POST cards/<id>/attempt` (writes CardAttempt, updates CardProgress, returns feedback payload), `GET objectives`.
- Existing endpoints unchanged; new ones documented in Swagger.

### A5. New Player (frontend)
- New route `/learn/:slug` (keep `/player/:slug` working; it redirects to `/learn` only when `structure_version=2`).
- Layout: left (right in RTL) **Sidebar** = modules/lessons with status icons, mastery ring, estimated time; top bar = course progress, XP, streak; center = **one card at a time** with phase label, objective chip, prev/next, keyboard navigation (←/→, Enter), and "Continue where you left off".
- Lesson start screen: objectives (Bloom verb highlighted) + estimated time. Lesson end screen: takeaways + mastery result + next lesson.
- Card renderers reuse current modal content components (extract them from `CoursePlayer.tsx` into `components/cards/*` without changing behavior).
- "Review mode" toggle shows the existing flip-grid for completed lessons.
- Mobile: sidebar becomes a bottom sheet (`vaul` is installed).
- Accessibility: focus management per card, ARIA live region for feedback, reduced-motion respected.

### A6. Tests
- Backend: unlock policy matrix, resume logic, journeyize idempotency, legacy course unchanged, permission (unenrolled cannot attempt).
- Frontend: vitest for sidebar state reducer and card navigation; Playwright smoke: open pilot course, complete a lesson, resume after reload.

### Gate
Both pilot courses (JavaScript Essentials + a Marketing course) run end-to-end in the new player in EN and AR; all legacy courses still open in the old player; reports written.

## PART B — THINK & EXTEND (write ADRs before implementing)
1. Should `LessonProgress` be materialized or computed on read? Measure with 200 cards × 1,000 enrollments locally; decide.
2. How should the sidebar express Bloom progression visually (e.g. objective chips coloured by Bloom level)? Propose 2 options with screenshots.
3. Propose how a learner can set a goal and weekly time budget at enrollment (from `onboarding`) and how the player uses it (session length, reminders).
4. Find any existing feature (`masar`, `learning paths`, `roadmaps`, `career paths`) that should show "you are here" inside the journey; propose integration without duplication.
