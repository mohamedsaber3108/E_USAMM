# P02 Slice 1 Plan: Interactive Cards, Assessment and Mastery

Base: main 5a4ff4c. Branch: eusam/docs-p02-plan. Docs only: no code, tests or migrations were changed.

Method: read the pack files (01, 02, 07, P02) and real code. P01 is not on main, so P01 was read from the unmerged branches `eusam/feat-p01-journey-service` (models.py, journey_service.py, views_journey.py, P01-SLICE1-PLAN.md) and `eusam/feat-p01-learn-player` (LearnPlayer.tsx). `eusam/feat-p01-journeyize` was only listed. Status docs were not trusted. Nothing was run: no tests, no Postgres, no browser.

Main code read: `backend/api/courses/{models,views,serializers}.py`, `backend/api/knowledge/models.py`, `backend/services/{ai_service,quality_assurance_service}.py`, `backend/tasks/ai_tasks.py`, `backend/api/sandbox/`, `frontend/src/pages/CoursePlayer.tsx`, `frontend/src/components/CodeSandbox.tsx`, `frontend/package.json`.

## 1. What P01 gives P02 (from the branches, not from main)

| Need | P01 branch has | Path |
|---|---|---|
| Card family, variant, phase, lesson | `Card.lesson` FK, `Card.phase`, `Card.variant` (blank default), `estimated_seconds` | `backend/api/courses/models.py` |
| Attempt history | `CardAttempt` (answer JSON, is_correct, score, time, hint level) | same |
| Summary fields | `CardProgress.attempts`, `confidence` (1-4), `first_attempt_correct` | same |
| Lesson and module status | `LessonProgress`, `ModuleProgress`, `Course.unlock_policy`, `mastery_threshold` (course and module) | same |
| Gate | `can_access(user, card)`, `outline`, `next_card`, `recompute` | `backend/services/journey_service.py` |
| Attempt endpoint | `JourneyAttemptView` at `/api/v1/courses/<slug>/journey/...`, flag `JOURNEY_V2_ENABLED` (default off) | `backend/api/courses/views_journey.py` |
| Player | `/learn/:slug` with a card body for knowledge, quiz and action only | `frontend/src/pages/LearnPlayer.tsx` |

P01 left out on purpose (so P02 must add them): `Card.objectives`, `Card.concept` FK, `Card.icap_level`, `Lesson.unlock_rule`. `LearningObjective` has no Concept FK (its own comment says so).

## 2. PART A classification

| Task | Status | Evidence |
|---|---|---|
| A1 `frontend/src/components/cards/registry.ts` | MISSING | `frontend/src/components/` has no `cards/` folder |
| A1 `backend/services/card_variants.py` (schema per variant, validate on save and AI generation) | MISSING | not in `backend/services/`. `Card.details` is free JSON; the only shape doc is the `help_text` in `courses/models.py` |
| A1 `Card.variant` field | PARTIAL | exists only on P01 branch `eusam/feat-p01-journey-service`, default blank, nothing reads it |
| A1 knowledge variants (`visual_explainer`, `worked_example`, `case_study`, `concept_map`) | MISSING | `CoursePlayer.tsx` renders `explanation`, `example`, `whyItMatters` and `visualElements` (chart, table, diagram) via `components/CardVisualElement.tsx`. No step-reveal, no concept map renderer |
| A1 quiz `mcq` | PARTIAL | grading works: `courses/views.py` `_complete` (~l.329) compares `details.correctAnswer`. Player shows only `details.explanation`. `wrongAnswerExplanations` is written by generators but never read by any renderer (grep: only `ai_service.py`, `enhanced_course_generator.py`, `fix_placeholder_content.py`) |
| A1 other quiz variants (`predict`, `order_steps`, `match`, `categorize`, `fill_blank`, `short_answer`, `spot_the_error`) | MISSING | no code. `@dnd-kit/core`, `sortable`, `utilities` are installed (`frontend/package.json`) but not used by any card |
| A1 action `code_challenge` | PARTIAL | `CodeSandbox.tsx` (Monaco + `POST /sandbox/execute/`) runs code and compares one `expectedOutput` string. No `starter_files`, no hidden tests, no server re-validation |
| A1 action `scenario`, `build_artifact`, `sketch` | MISSING | `xstate` is installed; no scenario card code |
| A1 discussion variants | PARTIAL | `discussion` type renders `discussionGoal`, `followUp` (`CoursePlayer.tsx`). `components/AIWorkspace.tsx` exists. No `reflection` save, `debate`, `peer_review`, `ai_socratic` |
| A1 power variants (`boss_challenge`, `flashcard_deck`, `skip_if_known`) | MISSING | `ts-fsrs` and `py-fsrs` are not installed. Owner P03 (D8) |
| A1 Sandpack, Pyodide, Excalidraw | MISSING | not in `package.json` (the pack lists them as renderers, not as installed). Global rule 8 needs a `DEPENDENCIES.md` entry first; that file is not on main |
| A1 React Flow, Monaco, dnd-kit, react-markdown | REAL (installed) | `@xyflow/react`, `@monaco-editor/react`, `@dnd-kit/*`, `react-markdown` in `package.json`. Only Monaco is used in a card |
| A1 "Todo List" bug | PARTIAL, not reproduced | seed card `a1` "Build an Interactive Todo List" is in `courses/management/commands/seed_c37.py` (~l.73). It has no `language`, `starterCode` or tests, so the player falls to the plain textarea path. The "# Write your code here" Python text is in `CodeSandbox.tsx` `DEFAULT_CODE.python` (l.32), used when `initialCode` is empty. Exactly how a JavaScript label shows a Python comment was not found in code. It needs a manual repro on the live card |
| A1 EN/AR, RTL, keyboard, labels | PARTIAL | `LearnPlayer.tsx` quiz buttons use `role="radio"` and `min-h-11`; `details_ar` is switched by language. `CoursePlayer.tsx` quiz options are `div onClick` with no keyboard or role |
| A2 feedback contract | PARTIAL | P01 `JourneyAttemptView` returns `card_id, is_correct, score, feedback, attempts, lesson, next_card_id`. Missing: `per_option_feedback`, `misconception_id`, `review_card_id`, `next_step`, `mastery_delta` |
| A2 server-side grading | PARTIAL | inline in two places (legacy `_complete`, P01 attempt view), `mcq` only |
| A3 Knowledge Check (formative) | REAL (as a card) | any quiz card; P01 counts it toward lesson mastery |
| A3 Exit Ticket, confidence 1-4 | PARTIAL | `CardProgress.confidence` field exists on the P01 branch; no endpoint writes it, no UI |
| A3 Module Mastery Check, remediation | MISSING | P01 gate is "passed cards / active cards" only (`journey_service._build`). No item draw, no remediation |
| A3 final assessment by objective coverage | PARTIAL | `CourseAssessment`, `AssessmentQuestion`, `AssessmentAttempt` exist (`courses/models.py` ~l.1840+) and `services/assessment_generator.py` builds from cards. `AssessmentQuestion` has free-text `topic`, no objective/concept/bloom FK, no interleaving, no per-objective count |
| A3 `QuestionItem` or `Card.is_bank_item` | MISSING | neither exists. `generate_quiz_variants` exists in `ai_service.py` (l.1188) and `tasks/ai_tasks.py` (l.149) but only returns the list; grep finds no caller and nothing saves it |
| A4 concept mastery | MISSING | no `ConceptMastery`, no `learning` app. `knowledge.Concept`, `ConceptRelationship`, `CourseConceptMap` exist (`knowledge/models.py` l.471-). `Concept` has only domain, names, description, terminology. `CourseConceptMap` links a concept to a Course or Card by generic FK |
| A4 skip-if-known pre-check | MISSING | |
| A5 `QualityStandard` machine rules | PARTIAL | `QualityStandard` is one row per `courses.Domain`: min sources, min cards, min score, `card_distribution`. No per-card rule fields |
| A5 rules in `quality_assurance_service` | PARTIAL | `validate_for_publishing` (l.704) returns `blocking_issues` and `warnings`, so a publish block already exists. Its checks are card count, score, sources, peer review, source authority. None of the pack rules exist (120 words, knowledge then constructive within 2 cards, objective/concept/bloom on items, ICAP 50%) |
| A6 generation emits journey schema | MISSING | four generator paths hold their own quiz prompt: `ai_service.generate_course_with_schema` (l.1377), `services/course_generator.py` (l.43), `services/enhanced_course_generator.py` (l.388-405, 725-737), `tasks/course_generation_tasks.py` (l.249, no `wrongAnswerExplanations`). Only the first has a post-validator (`ai_service.py` ~l.1530 adds `correctAnswer: 0` if missing, which hides a bad output) |
| A6 `GenerationAudit` retry record | PARTIAL | model exists (`knowledge/models.py` l.379), generic FK |

Summary: no task in A1-A6 is fully REAL. Only the installed libraries and the plain knowledge-check card are REAL. Most rows are MISSING; the PARTIAL rows are the mcq grader, the code sandbox, the QA publish check, the assessment models and the P01 fields.

## 3. Pack versus code conflicts

1. Answer key leak. `CardSerializer` and `CardWithProgressSerializer` (`courses/serializers.py` l.127-196) return the whole `details`, including `correctAnswer` and `explanation`, to every client. `CoursePlayer.tsx` (l.674) uses it to colour options. P01 `LearnPlayer` loads cards through `coursesApi.fetchContent` (the same serializer). The pack and PE2 say server scoring is authoritative and hidden tests/solutions are server-only. Resolution: a new learner-safe card endpoint for the journey player that strips answer keys; legacy serializer and `CoursePlayer` stay as they are. See ADR-P02-005.
2. Answer shape. Legacy `_complete` and P01 `JourneyAttemptView` accept only a quiz answer of an int (P01 limits to 0-3). The pack variants need objects (order, pairs, text). Resolution: the grader takes the answer shape per variant; the 0-3 check stays for family `quiz` with variant blank or `mcq`. Note: legacy `_complete` (l.307) has a weak check (`not isinstance(int) and not in [0..3]`) that accepts any int. Not touched.
3. `wrongAnswerExplanations` index. Generators write N-1 strings for N options and skip the correct one (`fix_placeholder_content.py` l.277-286: 4 options, `correctAnswer` 1, 3 explanations). The pack says "per option". Resolution: normalise to a per-option list in `card_variants.py` (insert `None` at `correctAnswer`). Cards with an N-length list are accepted too.
4. Two option shapes. Card quiz: `options: [str]` + `correctAnswer: int`. `AssessmentQuestion.options`: `[{text, text_ar, is_correct}]`. Keep both; the grader adapts, no data move.
5. `learning.ConceptMastery`. There is no `learning` app on main. P03 also owns events and FSRS (07 ownership map). See ADR-P02-003 for the home of the model.
6. ICAP rule. A5 needs "50% constructive" but P01 dropped `icap_level`. Resolution: derive ICAP from family+variant in the registry (no column). A column is optional later.
7. Dependencies. The pack lists Sandpack, Pyodide, Excalidraw, ts-fsrs. None is installed. Global rule 8 requires a `docs/decisions/DEPENDENCIES.md` entry (name, version, licence, why, alternatives) first. Slice 1 adds none.
8. Code runner. The pack says "restricted rq runner". The only server runner is `api/sandbox/views.py`: a local subprocess with limits, its own docstring says production needs a container sandbox, and `SANDBOX_STAFF_ONLY` defaults on (`config/settings/base.py` l.192). Learners cannot use it today. See ADR-P02-001.
9. Mastery numbers. D9 says mastery at weighted accuracy >= 0.8. A4 says skip-if-known at p >= 0.85. P01 gate default is 0.8 per module. Not a conflict, but three numbers: all must be settings, not literals.
10. XP. D7: no XP for revealing. Legacy `CardActionView._complete` gives XP on every completion (knowledge 10). P01 attempt view gives none. P03 owns XP rules. P02 adds no XP calls.
11. Publish block. A5 says publishing is blocked on errors. `validate_for_publishing` already blocks, but it also only runs from some paths (admin, `views_ai_generator`, `generate_course_ai`). Teachers editing a card by other paths are not checked. Slice 1 only adds checks in warning mode; blocking is a later flag.
12. Migration numbers. P01 branches use courses 0112-0118 and `journeyize` adds more. P02 migrations must be cut after P01 merges and numbered then. Do not pre-number.

## 4. Ordered small additive tasks (build on the P01 branches)

Precondition: P01 `journey-service`, `learn-player` and `journeyize` are merged to main, or P02 branches start from the `learn-player` merge. Each task is one branch from the current base.

| # | Task | Files | Migration | Tests |
|---|---|---|---|---|
| 1 | Variant registry + schemas, pure Python. Families, variant names, ICAP level per variant, `details` validators for `concept`, `mcq`, `order_steps`, `match`, `categorize`, `fill_blank`, `spot_the_error`, `predict`. `normalize_options_feedback()` for conflict 3. Blank variant = family default. | new `backend/services/card_variants.py` | no | valid and invalid JSON per variant; legacy seed card shapes pass; EN and AR `details_ar` validate with the same schema |
| 2 | Grader, pure Python, deterministic. Returns the A2 shape without `mastery_delta`. `mcq`, `order_steps`, `match`, `categorize`, `fill_blank`, `spot_the_error`. `predict` is ungraded. No LLM. | new `backend/services/card_grading.py` | no | every variant right, wrong, partial, bad shape; no answer key in output except explanation text |
| 3 | Learner-safe card read: strip `correctAnswer`, `solution`, hidden tests, rubric from `details` for v2 courses. Endpoint under the P01 journey URLs, flag `JOURNEY_V2_ENABLED`. `LearnPlayer` reads it instead of `fetchContent`. | new `backend/services/card_public.py`; `courses/views_journey.py`, `urls.py`; `frontend/src/api`, `LearnPlayer.tsx` | no | answer key absent from response; 404 when flag off or course v1; 403 not enrolled; 423 locked |
| 4 | Wire the grader into `JourneyAttemptView`. Keep the old response keys; add `per_option_feedback`, `next_step`. Legacy `CardActionView` unchanged. Store the full result on the attempt. | `courses/views_journey.py`; `CardAttempt` gets nullable `result` JSON | yes, one AddField (null) | old keys unchanged; wrong answer returns per-option text; size and depth limits still apply |
| 5 | `Card.objectives` M2M and `Card.concept` FK (nullable), admin fields. | `courses/models.py`, `admin.py` | yes, nullable FK + M2M | existing card save unchanged; objective of another course rejected |
| 6 | Frontend card registry and the `mcq` renderer with per-option feedback and a link "review the card that taught it" (uses `review_card_id` when set). EN and AR strings. `LearnPlayer` quiz block moves into the registry. | new `frontend/src/components/cards/registry.ts`, `McqCard.tsx`; `LearnPlayer.tsx`; `i18n/en.json`, `ar.json` | no | vitest: renders feedback; keyboard select; RTL class check; unknown variant falls back to family default |
| 7 | Quality rules in warning mode: words on card face, knowledge-then-constructive, graded item has objective, concept and per-option feedback, ICAP share per lesson. Result goes in `warnings`. A setting turns warnings into blocks later. | `services/quality_assurance_service.py` (new function called from `validate_for_publishing`); new `services/card_quality_rules.py` | no | a deliberately bad lesson yields warnings; good lesson none; existing `QualityStandardDomainScoringTest` still passes |
| 8 | `ConceptMastery` model and rule update `p = weighted accuracy of last 8 attempts`, confidence adjusted, misconception flag. Called after a graded attempt. Adds `mastery_delta`. | model in the app chosen by ADR-P02-003; new `services/concept_mastery.py`; `views_journey.py` | yes, CreateModel | same input gives same p; wrong with confidence >= 3 sets flag; idempotent for a repeated attempt id |
| 9 | Drag and drop renderers `order_steps`, `match`, `categorize` (dnd-kit, keyboard sensor), `fill_blank`, `spot_the_error`, `predict`. One PR per two variants. | `frontend/src/components/cards/*` | no | vitest per variant; keyboard reorder |
| 10 | Exit ticket (3-5 items + confidence tap) as a lesson-end set, using task 8. See ADR-P02-002. | `views_journey.py`, `frontend` | maybe one field; decide in the task | confidence stored; no slow-down: confidence is optional |
| 11 | `code_challenge` JavaScript, practice-only scoring, client run in a sandboxed iframe or worker, no new dependency. `language`, `starter_files`, visible and hidden tests, `solution` server-only. Result labelled "practice only". See ADR-P02-001. | `cards/CodeChallengeCard.tsx`, `card_variants.py` | no | tests run in jsdom-safe runner; hidden test not in payload |
| 12 | Module Mastery Check, remediation path, question bank, objective-coverage blueprint for `CourseAssessment`. Needs an ADR for `QuestionItem` versus `Card.is_bank_item`. | later slice | yes | later |
| 13 | Generation update (A6): journey schema in the four generator paths, validate with task 1, retry once, record in `GenerationAudit`. Remove the silent `correctAnswer = 0` fill. | `ai_service.py`, `course_generator.py`, `enhanced_course_generator.py`, `tasks/course_generation_tasks.py` | no | schema failure retried once; failure recorded |
| 14 | Read-only remediation list for old seed courses against the new rules (Part B 4). A management command that prints, never edits. See ADR-P02-004. | new command | no | output on a fixture course |
| 15 | Legacy answer-key leak follow-up. Separate PR after tasks 1-3. Strip `correctAnswer` and other server-only keys from the legacy `CardSerializer` and `CardWithProgressSerializer` for non-staff users; move the legacy `CoursePlayer` to server-side grading through `CardActionView`. | `backend/api/courses/serializers.py`, `backend/api/courses/views.py` (`CardActionView`), `frontend/src/pages/CoursePlayer.tsx` | no | non-staff response has no `correctAnswer`; staff still has it; `CoursePlayer` shows feedback from the server result |

Recommended slice 1 for coding: tasks 1, 2, 3, 4, 6 (in that order). They give correct grading, feedback with reasons, and no answer leak, with one nullable column. Tasks 5, 7, 8 follow. Tasks 9-14 are later slices.

## 5. What will not change

- Legacy `CardActionView` (`reveal`, `complete`) and its XP, streak, badge and certificate calls.
- `CardSerializer`, `CardWithProgressSerializer` and the flip grid `CoursePlayer.tsx` (it becomes Review mode, D5).
- Existing card JSON: no rewrite of `details`, `details_ar`, `correctAnswer`. Blank variant means the family default.
- `CourseAssessment`, `AssessmentQuestion`, `AssessmentAttempt`, certificate rules, orders, payments, bundles.
- `api/sandbox` behaviour and its staff-only default (OD-02).
- XP rules (P03), spaced repetition (P03), entitlement checks (P13B), the simulation engine (P04).
- No dependency is added in slice 1. No deploy. No flag is switched on.
- No mass regeneration of seed courses (Part B 4).

## 6. Risks and checks

- Journey endpoints are behind `JOURNEY_V2_ENABLED` (off), so tasks 3-4 change nothing for current learners until the flag is on.
- Task 4 adds a column to `CardAttempt` (P01 table, empty until the flag is on). Reversible by dropping the column.
- Task 8 stores learner data; its retention and export need the P06/P09 privacy rules. Not checked here.
- Not run: any test, Postgres, frontend build. P01 branch code was read, not executed. The P01 branches may still change in review; recheck field names before coding.
- The Todo-list bug cause is unconfirmed (section 2).

## 7. Owner inputs needed

1. Approve that learners do not get server-run code until a container runner exists; code challenges are "practice only" in slice 1 (ADR-P02-001). Needed before task 11, not before slice 1.
2. Approve new front-end dependencies one by one (Sandpack, Pyodide, ts-fsrs): licence check and `DEPENDENCIES.md`. Not needed for slice 1.
3. Give the mastery numbers as settings: gate 0.8 (default from D3), skip-if-known 0.85, window of 8 attempts. Default taken, owner may change.
4. Confirm confidence marking is optional and shown only on exit tickets (ADR-P02-002). Default taken, owner may change.
5. Confirm the home of `ConceptMastery` (ADR-P02-003): recommended new app `api.learning`.
6. Name an Arabic reviewer for the new variant strings before they ship.

## 8. ADRs written (docs/decisions/)

- `ADR-P02-001-code-grading-tiers.md` (Part B 1)
- `ADR-P02-002-confidence-based-marking.md` (Part B 3)
- `ADR-P02-003-concept-mastery-home-and-rule.md` (A4)
- `ADR-P02-004-seed-course-remediation-list.md` (Part B 4)
- `ADR-P02-005-answer-key-boundary-and-attempt-contract.md` (A2)
- `ADR-P02-006-item-analysis-later.md` (Part B 2, deferred)
