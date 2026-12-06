# P17 Slice 1 Plan: Card Experience Engine (beats, scene spec, guided path and explore)

Base: main 6ac52b4. Branch: eusam/docs-p17-plan. Docs only: no code, tests or migrations were changed.

Method: read the pack files (`P17_CARD_EXPERIENCE_ENGINE.md`, `07_CONSISTENCY_AND_OWNERSHIP.md` incl. the P17 addendum) and real code. Status docs were not trusted. Nothing was run: no tests, no build, no Postgres, no browser.

P17 starts only after the P02 renderers merge (pack 07, section 4). On main today the P02 card work is **not merged**, so it was read from branches with `git show`:

| Piece | PR | Branch (head read) | On main? |
|---|---|---|---|
| LearnPlayer, `learnReducer` | 111 | `eusam/feat-p01-learn-player`, also inside the three below | no |
| `card_variants.py`, `card_public.py`, `card_grading.py`, journey card endpoint | 119 | `eusam/feat-p02-card-public` (325f218) | no |
| `CardAttempt.result` (migration 0120), grader wired into the attempt view | 121 | `eusam/feat-p02-grade-attempt` (2a606c3) | no |
| Frontend card registry, `McqCard`, `DefaultCard` | 120 | `eusam/feat-p02-card-renderers` (d2f0d17) | no |

Read on main: `backend/api/courses/{models,urls,views_journey}.py`, `backend/services/{journey_service,parity_checker,terminology_resolver}.py`, `backend/api/knowledge/models.py` (class list), `frontend/package.json`, `frontend/src/components/admin/` (names), ADR-P09-004, ADR-P11-001, P02, P07, P13B and P16 plans. The P13B and P16 plans were read as documents only; their code is not on main.

## 1. Facts that change the plan (code against pack)

| # | Pack says | Code says | Effect |
|---|---|---|---|
| 1 | P17 adds a layer on the P02 registry and renderers | None of the four P02 PRs is on main. `frontend/src/components/cards/` does not exist on main. `Card.variant` exists on main (blank default, `courses/models.py:687`). Migration 0119 is the last on main; PR 121 adds 0120. | P17 code branches must start after PRs 111, 119, 120, 121 merge. Plan tasks name the PR they need. |
| 2 | Card types render "in a fixed layout" | True on the PR 120 branch: `getCardRenderer(type, variant)` returns `McqCard` for quiz and `DefaultCard` for all else. `CardRendererProps` has one `choice`, one `text`, `onChoice`, `onText`, `result`. It has no beat index, no completion callback, no language switch. | A beat card needs a wrapper component, not a new prop on every renderer (ADR-P17-003). |
| 3 | Cards without `experience` render as today | Holds if the registry only picks the experience wrapper when the public card carries a published scene. `public_card()` builds an explicit dict (id, titles, type, variant, phase, content, details); a new field never appears unless added. | Safe by construction. Test must pin it (task T4). |
| 4 | `Card.experience` JSON, "or `CardExperience` 1:1 if preferred" | `Card` is read by the legacy `CardSerializer` (whole `details` goes to every client, P02 plan conflict 1) and by the journey path. Admin edits, drafts and AI output need a status. | 1:1 model `CardExperience` with `status` draft or published (ADR-P17-001). |
| 5 | Scene spec has elements, labels, ops | `strip_server_only()` in `card_public.py` removes any key named `explanation`, `answer`, `answers`, `solution`, `outcome`, `rubric`, `correct*` at any depth, case-insensitive. | Scene spec key names must avoid that list, or a test must prove the spec survives (ADR-P17-002). `predict_reveal` truth is server-only until the learner commits. |
| 6 | Knowledge cards show body text | The same strip also runs on knowledge cards. `explanation` is in `_EXTRA_SERVER_ONLY`, and `DefaultCard` reads `details.explanation` for knowledge cards. From the code, the journey card read would drop the knowledge body text. Not run; the test file only pins quiz cases for `explanation`. | Flag to the P02 owner as a probable bug before P17 relies on `details`. P17 reads its own `experience`, so it is not blocked. |
| 7 | API: `/courses/<slug>/path/next`, `/path/map`, `/cards/<id>/beats/<i>/complete` | Real routes (main): `/courses/<slug>/journey/outline/`, `/journey/next/`, `/journey/card/<id>/attempt/`. PRs 119 and 121 add `/journey/card/<id>/`. Outline lists modules and lessons only, not cards. | Reuse `journey/`. Add `journey/map/` and `journey/card/<id>/beats/<i>/complete/` (ADR-P17-005). |
| 8 | `CourseNavigationPolicy(course, mode)` strict, soft, open | `Course.unlock_policy` (free, sequential, mastery) and `mastery_threshold` exist on main (ADR-P01-001). `learning_mode` (browse, guided) is v1 only. | A third knob would conflict. Map strict, soft, open onto `unlock_policy`; no new model (ADR-P17-005). |
| 9 | "Return to path" and "explored not completed" | `can_access()` decides open or locked per lesson; the attempt view marks a card completed on any attempt. No "explored" state exists. `LearnPlayer` only shows `next_card`; it does not read `?card=`. The PR 120 mcq link `review_card_id` points to `/learn/<slug>?card=<id>`, which `LearnPlayer` ignores, and the attempt response on PR 121 never sets `review_card_id` (grep, empty). | Both gaps become P17 tasks (T13, T14), with a note to P02. |
| 10 | Motion library, React Flow, recharts, dnd-kit, Monaco, XState, i18next installed | Confirmed in `frontend/package.json`: framer-motion 12.40, @xyflow/react 12.11, recharts 2.15, @dnd-kit/*, @monaco-editor/react, xstate 5, i18next. Not installed: rough.js, perfect-freehand, Mafs, shiki, shiki-magic-move, lottie-react, Rive, Playwright, axe. | Slice 1 adds no dependency (ADR-P17-003). The pack's "rough.js look" waits for a DEPENDENCIES.md entry. |
| 11 | Playwright visual regression per block in EN and AR | ADR-P09-004: no Playwright config or package, host disk and CI problems; vitest with jsdom first. | Slice 1 tests are vitest. The pack gate "Playwright snapshots green" moves to slice 2. |
| 12 | Reduced motion respected | `lib/motion.ts` has two reduced-motion references; `MotionRoot.tsx` has none. ADR-P11-001: motion tokens exist, no new library, each pattern needs a reduced form. | Blocks read the shared tokens and a `useReducedMotion` check; test sets reduced motion and expects no transform. |
| 13 | `knowledge.Term` TermBase, P15 and P16 generators must use it | No `Term` class in `knowledge/models.py` (class list read). Related, existing: `Concept` (with a terminology link), `terminology_resolver.resolve_terms_for_plan`, and `parity_checker._check_terminology_coverage`. P16 plan lists `KnowledgeAsset` as blocked on P17 TermBase. | Create a small `Term` model; read-only link from the resolver later (ADR-P17-004). |
| 14 | Parity: back-translation and LLM judge, AR/EN ratio, numbers identical | `parity_checker.check_parity` covers outcomes, card coverage, type distribution, terminology. No meaning check. LLM judge exists but is off by default (P16 plan). No ratio or number check. | Slice 1 does structural parity only. The meaning score is reported `not_run`, never `pass` (same rule as P16 conflict 10). |
| 15 | Narration with Polly, feature `cards.narration` | No TTS code or setting in `backend/` (not found in the files read). `cards.*` keys are not in the P13B plan (grep, empty). | Narration is slice 2 (ADR-P17-006). Ask the Lead to add `cards.*` to P13B T2 seed. |
| 16 | Card Grammar enforced inside P16 gates 5 and 7 | P16 `quality_bar.py` is not on main. `quality_assurance_service.validate_for_publishing` is the base (ADR-P16-001). P16 gate 8 (accessibility) is MISSING and has no owner in 07. | P17 ships `card_grammar.check()` as a pure function plus an import-guarded hook, and offers its alt-text check to gate 8. |

## 2. PART A classification

| Task | Status | Evidence |
|---|---|---|
| A1 `experience` layer on Card (data) | MISSING | no `experience` or `CardExperience` anywhere in `courses/models.py` |
| A1 Beat navigation (Next, Back, Replay, scrubber, dots, keys) | MISSING | no component; `LearnPlayer` has one Submit or Continue button per card |
| A1 Beat progress storage | MISSING | `CardAttempt`, `CardProgress` hold one attempt per card; no per-beat row |
| A1 `explainer_canvas` | MISSING | no SVG scene code. `animations/index.tsx`, `CardVisualElement.tsx` (chart, table, steps diagram) exist but have no beats |
| A1 `step_diagram` | PARTIAL | `@xyflow/react` installed; `CardVisualElement` shows a static `diagram` of steps; no per-beat evolution |
| A1 `code_walkthrough`, `math_plot`, `hotspot_image`, `analogy_bridge`, `compare_split`, `timeline`, `sketchnote_summary` | MISSING | no code; Mafs, shiki not installed |
| A1 `data_story` | PARTIAL | recharts installed and used by `CardVisualElement` (chart); no reveal steps |
| A1 `what_if_slider` | MISSING | needs the P04 formula engine (`docs/decisions/ADR-P04-001`); not on main |
| A1 `predict_reveal`, `micro_check` | PARTIAL | `predict` and `mcq` variants and their grader exist on the PR 119 and 121 branches (`card_variants.py`, `card_grading.py`); no beat host to place them in |
| A1 `character_moment` | PARTIAL | `MasarCharacter*.tsx` components exist; no animation runtime (Rive, Lottie) installed; character art is an owner input |
| A1 Renderer contract (pure, reduced motion, lazy load, size) | PARTIAL | tokens and a reduced-motion rule exist (ADR-P11-001); no lazy-loaded block, no size budget check |
| A2 Scene spec DSL and validator | MISSING | nothing named scene or beat in `backend/` |
| A2 Grid and style tokens (P11) | PARTIAL | motion tokens (`styles/motion-tokens.json`) exist; no scene grid or style tokens; P11 DESIGN.md not on main |
| A2 Icon set | REAL | `lucide-react` installed and used (`LearnPlayer.tsx`) |
| A2 Scene Studio | MISSING | `components/admin/AdminLayout.tsx` exists as the shell; no card editor page |
| A3 `docs/content/CARD_GRAMMAR.md`, `card_grammar.py` | MISSING | no `docs/content/` folder, no file in `backend/services/` |
| A3 Grammar hooked in the publish gate | PARTIAL | `validate_for_publishing` exists and returns blocking issues and warnings; no card-grammar call |
| A4 Single scene, two text tracks | MISSING | `Card` has `details` and `details_ar` as two parallel JSON fields; no scene |
| A4 TermBase | MISSING | see fact 13 |
| A4 Parity checks | PARTIAL | `parity_checker` (counts and terms). Missing: beats, elements, labels, numbers, length ratio, meaning, bidi |
| A4 RTL scene mirroring | MISSING | `mirror` is not declared anywhere. RTL for text is real (`dir`, logical CSS classes in `McqCard`) |
| A4 Arabic type tokens | PARTIAL | self-hosted fonts and logical CSS exist on branches (names `feat-self-hosted-fonts`, `feat-logical-css-2`); not read |
| A4 Language toggle per card, side by side | PARTIAL | the app language switch is real (i18next); no per-card toggle, no side-by-side |
| A5 TTS narration, captions | MISSING | no code |
| A6 Guided path (one card at a time, unlock) | REAL (on PR 111 and P01 main code) | `journey_service.next_card`, `can_access`, `LearnPlayer` |
| A6 Explore map of all cards | PARTIAL | `journey/outline` lists modules and lessons with status; no card list |
| A6 Return-to-path pill, explored state | MISSING | see fact 9 |
| A6 Navigation mode per course | PARTIAL | `Course.unlock_policy` (see fact 8) |
| A6 Today's path, finish screen | MISSING | no code |
| A7 Additive migrations | MISSING | none of the four tables or fields exist |
| A7 Beat events to analytics | MISSING | `LearningEvent` is P03, not on main |
| A8 Visual regression, axe | MISSING | no Playwright or axe (ADR-P09-004) |
| A9 Entitlement keys | MISSING | P13B code not on main; keys not in its plan |

Summary: only the installed libraries, the icon set, the P01 guided path and the PR 119/121 variant and grader code are REAL or PARTIAL. All of the experience data, beat player, scene validator, TermBase and grammar are MISSING.

## 3. Conflicts and the rule taken

1. **Where the scene lives.** Pack allows a JSON field or a 1:1 model. Rule: 1:1 `CardExperience` with `spec`, `version`, `status` (draft, published). Absent row or draft status means legacy rendering. Never delete either (ADR-P17-001).
2. **Scene spec versus the answer-key strip.** Rule: spec keys avoid the strip list; learner read returns the spec minus fields marked server-only (the `predict_reveal` truth). A test sends a spec with every banned word to prove which survive (ADR-P17-002).
3. **API names.** Pack `/path/*` versus real `/journey/*`. Rule: stay under `/journey/`; the pack names are not created (ADR-P17-005).
4. **Navigation knob.** Pack `CourseNavigationPolicy` versus `Course.unlock_policy`. Rule: no new model; strict is sequential, soft is mastery, open is free. P01 still decides access (access order in pack 07 section 2, step 4). P17 only draws the map and the pill.
5. **Completion rule.** Pack: card complete after all beats or a passed micro-check. P01 attempt view completes a card on any attempt. Rule: for a card with a published experience, the attempt view first checks that every required beat has a `CardBeatProgress` row for this enrollment; otherwise 400 with a reason. Cards without experience are unchanged. XP stays out (P03 owns it).
6. **Libraries.** Pack names rough.js, Mafs, shiki, Rive, Lottie, perfect-freehand, Motion Canvas, Remotion, tldraw. Rule: none in slice 1. Each needs a `DEPENDENCIES.md` entry (name, version, licence, why, alternatives) and an owner yes (global rule 8). The pack's own licence notes stay: GSAP is not used; Remotion and tldraw need a licence check; Excalidraw and Motion Canvas are MIT.
7. **Motion rules.** ADR-P11-001 says no new animation library and token-only durations. Rule: scene ops use `framer-motion` and the tokens; a literal duration in a block fails review.
8. **Tests.** Pack wants Playwright. Rule: vitest and jsdom now (ADR-P09-004). Layout, contrast and 60 fps are not provable in jsdom; each test file says so.
9. **TermBase owner.** 07 says P17 creates it and P15 and P16 generators use it. Rule: P17 task T9 creates the model; `terminology_resolver` is not changed in slice 1.
10. **Arabic generation.** Pack: generate Arabic natively from the outline and glossary. No generator code is in P17 slice 1 (it only defines the data and the checks). The generator prompt change is a slice 2 task that belongs with P15 grounded generation.
11. **Entitlements.** Rule: slice 1 enforces nothing. Flag `EXPERIENCE_ENGINE_ENABLED` (default off) hides every new route and the wrapper. `cards.*` keys wait for P13B T2 (ADR-P17-006). Core learning of a purchased course is never gated (pack A9).
12. **Pack gate.** "≥ 8 blocks live and 3 pilot lessons" is too large for one slice. Rule: slice 1 gate is 4 blocks (explainer_canvas, step_diagram, predict_reveal, micro_check) and 1 pilot scene as a draft fixture. The rest is slice 2.
13. **Migration numbers.** Not numbered here. Each migration task says "migration: yes (number from the Lead)", cut after PR 121 (0120) merges.

## 4. Ordered small additive tasks (each one branch, one PR, at most 1 day)

Precondition for every task: PRs 111, 119, 120, 121 are on main. Flag `EXPERIENCE_ENGINE_ENABLED` is read through the P06 flag service if it is on main by then; otherwise a plain Django setting, default false, same pattern as `JOURNEY_V2_ENABLED` (`courses/journey_flag.py`).

### Layer 1: pure Python (no migration)

| # | Task | Files | Migration | Tests | Depends on |
|---|---|---|---|---|---|
| T1 | Scene spec validator. Schema: elements (id, kind, grid x 0-11 and y 0-7, style token, label en and ar), beats (id, block, text en and ar, ops, optional check, reveal rule). Limits: 3-9 beats, at most 24 elements, at most 8 ops per beat, every op target exists, both languages present, text length caps. Returns a list of error strings, like `card_variants.validate_details`. Registry of block names and op names. | new `backend/services/scene_spec.py` | no | valid spec; each limit at edge and one over; missing AR; unknown op; unknown element; banned key names (ADR-P17-002); a label overlap on the grid | none |
| T2 | Card Grammar, human file and machine checks: beat count, words per beat (25 EN, 30 AR), hook first, takeaway last, one active moment every 3 beats, alt text per element, glossary terms present. Returns findings with a severity; mode warn. Import-guarded hook in `validate_for_publishing` (absent module is skipped). | new `docs/content/CARD_GRAMMAR.md`, `backend/services/card_grammar.py`; edit `services/quality_assurance_service.py` (one call) | no | good spec gives none; each rule fires once on a crafted spec; hook adds warnings and no blocking issue; existing QA tests unchanged | T1 |
| T3 | Parity checks on a scene spec: same beat, element and label counts; AR/EN length ratio 0.8 to 1.5 per beat; numbers and units and code text identical; glossary compliance against T9 when present; meaning score reported `not_run`. | edit `backend/services/scene_spec.py` or new `scene_parity.py` | no | each check passes and fails on a pair; `not_run` is never counted as pass; digit policy test (Western and Arabic-Indic numerals compared by value) | T1 |

### Layer 2: model and migration

| # | Task | Files | Migration | Tests | Depends on |
|---|---|---|---|---|---|
| T4 | `CardExperience` (OneToOne to Card, `spec` JSON, `version`, `status` draft or published, `updated_by`, timestamps). Admin with the T1 validator in `clean()`. A card with no row is unchanged. | `backend/api/courses/models.py`, `admin.py`; new `tests_card_experience.py` | yes (one table; number from the Lead) | save invalid spec refused; draft allowed; delete of the card cascades; existing card save unchanged | T1, PR 121 (migration 0120) |
| T5 | `CardBeatProgress` (enrollment, card, beat_index, completed_at, interactions JSON capped at 4 KB, unique enrollment+card+beat_index). | `backend/api/courses/models.py`; test file | yes (one table; number from the Lead) | unique constraint; interactions cap; cascade | T4 |
| T9 | `knowledge.Term` (en, ar, ar_variants JSON, definition_en, definition_ar, keep_english_in_parentheses, domain FK to `courses.Domain`, notes). Admin. No data seed. | `backend/api/knowledge/models.py`, `admin.py`; test file | yes (one table; number from the Lead) | create, unique (en, domain), Arabic variants list shape | none |

### Layer 3: API

| # | Task | Files | Migration | Tests | Depends on |
|---|---|---|---|---|---|
| T6 | Learner read: `public_card()` adds `experience` only when the flag is on and the row is published; fields marked server-only are stripped; `Cache-Control: no-store` kept. | edit `backend/services/card_public.py`; test in `tests_journey_card.py` | no | no experience means identical response to today; draft not shown; flag off not shown; reveal truth absent; spec with banned names handled as ADR-P17-002 says | T4, PR 119 |
| T7 | Beat complete endpoint `POST /journey/card/<id>/beats/<i>/complete/` (same auth, flag, enrollment and `can_access` order as the attempt view, body cap 4 KB, index range check, idempotent). Attempt view for a card with a published experience requires the required beats first. | `backend/api/courses/views_journey.py`, `urls.py`; test file | no | 401, 404 flag off, 403, 423; index out of range 400; repeat call returns the same row; attempt before the last beat is 400; cards without experience unchanged; no second route to completion | T5, T6, PR 121 |
| T8 | Card map endpoint `GET /journey/map/`: every active card of the course with id, title, type, phase, lesson id, lesson status, `explored` and `completed` flags, and the P01 `locked_reason`. No card bodies. Course `unlock_policy` returned as `navigation`. | `backend/api/courses/views_journey.py`, `urls.py`; `services/journey_service.py` (read helper); tests | no | locked lessons shown locked; no body or answer text in the payload; query count fixed (no N+1); non-enrolled 403 | PR 119 |

### Layer 4: frontend

| # | Task | Files | Migration | Tests | Depends on |
|---|---|---|---|---|---|
| T10 | Beat player shell `ExperienceCard`: beat state in a small `useReducer` (like `learnReducer`), Next, Back, Replay, dots, keys (left and right swap in RTL, Space), per-card EN/AR toggle that keeps the beat index, reduced-motion switch, calls the T7 endpoint on each beat. Registry returns it when `detail.experience` exists; otherwise the old renderer. `LearnPlayer` Submit enables after the last beat. | new `frontend/src/components/cards/experience/{ExperienceCard,experienceReducer,types}.ts(x)`; edit `registry.ts`, `types.ts`; `frontend/src/api/index.ts`; `i18n/en.json`, `ar.json` | no | vitest: no experience means McqCard or DefaultCard as before; beats advance; Back at beat 0 is a no-op; arrow keys swap in RTL; toggle keeps the index; reduced motion removes transforms; request fails shows retry, not a blank card | T6, T7, PR 120, PR 111 |
| T11 | Block `explainer_canvas` (SVG plus framer-motion): ops add, remove, move, highlight, pulse, label, connect, emitTokens along a path. Lazy-loaded. Pure: same spec and beat give the same render. | new `.../experience/blocks/ExplainerCanvas.tsx`, `ops.ts` | no | each op on a fixture; same input same output; reduced motion gives a crossfade; AR mirror flag flips a flow and leaves a chart; alt text present | T10 |
| T12 | Blocks `step_diagram` (React Flow), `predict_reveal`, `micro_check`. The last two call the existing attempt view with the P02 variant and show its feedback; truth is not in the payload before commit. | new `.../blocks/{StepDiagram,PredictReveal,MicroCheck}.tsx` | no | diagram adds a node per beat; reveal button disabled before commit; micro-check shows server feedback; keyboard path for each | T10 |
| T13 | Explore map and Return to Path: `?card=<id>` read in `LearnPlayer` (this also makes the P02 `review_card_id` link work), map page from T8, "Back to your path - next: <card>" pill, explored state in the map. Guided mode shows the map read-only for the current module; open mode links all. | edit `frontend/src/pages/LearnPlayer.tsx`; new `frontend/src/pages/learn/LearnMap.tsx`; `api/index.ts`; i18n | no | `?card` of a locked card shows the 423 text; pill appears when off path; pill target equals `next` result; open mode lists all; keyboard and RTL | T8, PR 111, PR 120 |

### Layer 5: admin

| # | Task | Files | Migration | Tests | Depends on |
|---|---|---|---|---|---|
| T14 | Scene Studio v0 API: `GET and PUT /admin/cards/<id>/experience/` (draft save runs T1 and T3; publish runs T2 and needs the course permission; reason and audit row on publish). | new `backend/api/courses/views_card_experience.py`, `urls.py`; test file | no | permission check; invalid spec returns the error list; publish blocked by a failing parity check; audit row written; non-staff 403 | T1, T2, T3, T4; P06 permission class and audit helper if on main, else the existing `core.AdminAuditLog` as P07 T1 does |
| T15 | Scene Studio v0 page `/admin/cards/:id/experience`: beat list, JSON editor (Monaco, already installed), validator panel, EN and AR side-by-side preview using `ExperienceCard`. No drag editor yet. | new `frontend/src/pages/AdminCardExperience.tsx`; edit `App.tsx`, `adminConfig.ts`; i18n | no | vitest: validator errors shown; publish disabled while errors exist; preview renders both languages | T10, T11, T14 |

### Layer 6: tests and content proof

| # | Task | Files | Migration | Tests | Depends on |
|---|---|---|---|---|---|
| T16 | One pilot scene as a fixture (technical: caching or load balancing), written by hand in EN and AR with a glossary, kept as a JSON test fixture and a draft in the test database only. Not seeded to any live course. | new `backend/api/courses/fixtures_experience/pilot_cache.json`; `tests_pilot_experience.py`; one frontend fixture test | no | passes T1, T2, T3; renders in `ExperienceCard` in EN and AR; completes all beats then the attempt view accepts | T3, T7, T10, T11, T12 |
| T17 | Read-only report command `experience_report`: per card with a published scene, replays and last beat reached from `CardBeatProgress`. Prints JSON; no writes. | new `courses/management/commands/experience_report.py`; test | no | fixture output; no database write | T5, T7 |

Slice 1 for coding: T1, T2, T3, T4, T5, T6, T7, T10, T11, T12, T16. T8, T13 (map and pill), T9, T14, T15, T17 follow. Task count: 17 (T1 to T17, with T9 listed in layer 2 for the model).

Slice 2 and later (named, not planned): remaining blocks (`code_walkthrough`, `math_plot`, `data_story` reveal, `what_if_slider` after P04, `compare_split`, `timeline`, `hotspot_image`, `analogy_bridge`, `character_moment`, `sketchnote_summary`); drag editor and op timeline in the Studio; TTS narration and captions with `cards.narration`; side-by-side mode; meaning judge and back-translation; Arabic native generation; Playwright snapshots; two more pilots (business with `what_if_slider`, soft skill with `character_moment`); Today's path; beat events into P03 `LearningEvent`; PART B items.

ADRs (same folder): ADR-P17-001 experience storage, 002 scene spec data and the answer-key boundary, 003 block renderer contract and dependencies, 004 TermBase and parity, 005 guided path and explore on P01, 006 flag, entitlements and narration, 007 PART B items.

## 5. What will not change

- Card families, variants, scoring, grading, mastery (P02). `card_variants.py`, `card_grading.py` are read, not edited. `public_card()` gets one additive field.
- P01 unlock rules, `Course.unlock_policy`, `mastery_threshold`, `learning_mode`, the existing `journey/` routes and their response keys. `CardActionView` and the legacy `CoursePlayer`.
- Existing card rows: no rewrite of `details`, `details_ar`, `content`. A card with no `CardExperience` row renders as it does today.
- No XP, badge or streak call (P03). No entitlement check (P13B). No payment code. No deploy. No flag is switched on.
- No new front-end or Python dependency in slice 1.
- No AI generation of scenes in slice 1. Any AI scene output would stay draft until the owner approves.
- No data migration of seed courses. No mass regeneration.
- No secret values anywhere.

## 6. Owner inputs

1. Confirm 1:1 `CardExperience` instead of a JSON field on `Card` (ADR-P17-001). Default taken, owner may change.
2. Approve front-end dependencies one by one before slice 2: rough.js, perfect-freehand, Mafs, shiki and shiki-magic-move, lottie-react or Rive. Each needs licence, version and bundle size.
3. Original USAM character art and the animation tool (Rive plan or Lottie export) for `character_moment`.
4. An Arabic reviewer role and name for scene text (pack A4 and P16 gate 9).
5. Arabic numeral policy: Western digits or Arabic-Indic in scenes. Default taken: keep the digits as written in the EN spec and compare by value.
6. Pilot topics: technical (caching or load balancing), business (unit economics), soft skill (negotiation). Default taken: as in the pack.
7. Narration: Amazon Polly Arabic voice availability and price in the existing account, plus whether free plan is text only (pack A5). Needed before slice 2 narration.
8. Autoplay default (pack says opt-in) and the AR word cap (30). Default taken: as in the pack.
9. Whether Playwright runs on a laptop or a runner (ADR-P09-004). Needed before the slice 2 gate.
10. Ask the Lead or P13B owner to add `cards.narration`, `cards.explore_mode`, `cards.bilingual_side_by_side` to the T2 registry seed.

## 7. Not checked

Tests, build, migrations, Postgres and a browser were not run. P13B and P16 code and P11 DESIGN.md are not on main; only their plans were read. Not read: `LearnPlayer.test.tsx` and `McqCard.test.tsx` bodies, `CardVisualElement.tsx`, `animations/index.tsx`, `App.tsx` admin routes, P06 admin shell and flag service branches, seed card data (so how many knowledge cards use `details.explanation` is unknown), the `docs-p15-plan` and `docs-p10-plan` branches, font and logical-CSS branches. Not verified: Polly Arabic voices, library licences and sizes, 60 fps on a phone, bidi behaviour of mixed text. Risks: the strip of `explanation` on knowledge cards (fact 6) is from reading code, not from a run. T4, T5 and T9 add tables; each needs an up/down/up check on Postgres. The PR heads read (325f218, 2a606c3, d2f0d17) may change in review; recheck field names before coding.
