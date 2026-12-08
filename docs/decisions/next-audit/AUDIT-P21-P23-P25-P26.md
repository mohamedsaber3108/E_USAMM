# AUDIT: P21 Live Card Decks, P23 Card Richness, P25 Simulations v3, P26 Admin AI Copilot

Branch `eusam/docs-next-phases-audit`, main `dd11b52`. Docs only. No code run; every "exists" line below was read in the files named. Inputs: `docs/kiro-pack/next/00`, `05`, `06`, `08`, `09`, `REF_P17`, `REF_07`, `REF_09`, `docs/decisions/ALL-SLICES-PLAN.md`.

Sizes: S = under half a day, M = about one day, L = several days or needs an owner input. Waves are from section 2 of the owner order (`00_SEND_FIRST_OWNER_ORDER.md`). Where the order gives no wave for an A-item, the wave here is marked **(proposed)**.

Note on ALL-SLICES-PLAN: it has no P19 to P26 rows (searched; 0 hits). Every task id below is new and must be added there by the Lead.

---------------------------------------------------------------------

## 0. Headline findings (read this first)

1. **Order text vs code, P25.** The order says "about 50 seed commands" and "one published v2 scenario". Code: about 156 guided templates plus 9 dynamic career-journey templates are created by seed commands (section 3.5). Only one v2 scenario exists, and it is **not stored in the database**: `views_v2.py` line 45 has `SCENARIOS = {'marketing_budget_v2'}` and `load_spec()` reads `engine/fixtures/<id>.json` from disk. A v3 scenario store does not exist. P25 A4 (migration) cannot publish anything until one is built. This is the largest hidden task in the four phases (P25-A0 below).
2. **Order text vs code, P25 `SimulationVersion`.** The order says "publish v3 as a new `SimulationVersion`". The existing `simulations.SimulationVersion` (`models.py` line 1181) is only a changelog row (template FK, `version_number` text, `changelog`, `reviewed_by`). It holds no definition. Two options in P25-A0; recommended: add nullable fields to it, do not create a second version concept.
3. **Order text vs code, P26.** The order says the chat has "a tool loop". Code: `AdminAIChatView` (`admin_ai/views.py` line 69) classifies one intent per message (`analyze_admin_intent`) and dispatches one handler from a dict (line 163). There is no multi-step loop. The allow-list is `operator_policy.READ_ONLY_ACTIONS` (8 names). `create_course` and `create_bundle` are in it as **preview only**; `confirm_plan` and `confirm_latest` handlers exist but are blocked (`views.py` lines 336 to 357). P26 must **promote these existing names**, not add `create_course_draft` beside them.
4. **P26 two-person rule conflict.** `AgentPlan.advance()` (`admin_ai/models.py` around line 250) refuses approval when `approver.pk == self.admin_id` ("The creator of a plan cannot approve it"). The copilot plan is created in the requesting admin's name, so the owner could never approve the copilot's plan for their own request. Decision D1 (section 6), changed in round 2: the refusal stays; no self-approval anywhere.
5. **P26 step-up MFA is a stub.** `views_ai_control.step_up_ok()` returns True when `ADMIN_MFA_REQUIRED` is off and **False always when on** (its docstring says the real check is in an unmerged PR). The real helper is `users/staff_mfa.require_recent_mfa()` / `requires_step_up()`, which is a no-op while `ADMIN_MFA_REQUIRED` is off. `ADMIN_MFA_REQUIRED` is off on live (launch_state lists it as a flag to turn on). P26 high-risk tools need the flag ON and one shared step-up check; they cannot ship before that.
6. **P21 has no real-time layer.** No `channels`, `daphne` or `uvicorn` in `backend/pyproject.toml`; `backend/config/asgi.py` is the plain Django ASGI stub; Docker runs gunicorn. Redis exists (cache `django.core.cache.backends.redis.RedisCache`, `django_rq`), `qrcode` and `reportlab` are installed, **WeasyPrint is not**. Real-time is new infrastructure (ADR + nginx + systemd), and it is also what P25 multiplayer and instructor-led runs depend on.
7. **P21 deck cards need a course.** `courses.Card.course` is a required FK (`models.py` line 623). A `DeckCard -> Card` link therefore needs a Course container. Recommended: a hidden container course per deck (section 1, A1).
8. **P23 richness gate needs a place.** `services/quality_bar.py` runs gates 1 to 10 per **course** and asserts `GATE_NUMBERS == _LIVE | _NOT_BUILT` at import. The richness score is per **card**. Add as gate 11, and extend that assert in the same PR (section 2, A4).
9. **P17 is the base for P21 and P23, and it is mostly not live.** `EXPERIENCE_ENGINE_ENABLED` is off. Server validator `services/scene_spec.py` knows 7 blocks (explainer_canvas, step_diagram, predict_reveal, micro_check, code_walkthrough, math_plot, data_story); P17 names 14. Frontend has 4 block components (`SceneBlock`, `CodeWalkthroughBlock`, `MathPlotBlock`, `DataStoryBlock`); the other names fall back to the plain scene block (`blocks/index.ts` line 22). P17 plan rows T11, T12, T14 to T17 are "not started" in ALL-SLICES-PLAN. P23 A2 (Element Kit v2) and P21 A3 (live blocks) both add blocks: they must share one registry (section 6).
10. **Frontend has no admin AI chat page.** The chat is a server-rendered Django template (`admin_ai/templates/admin_ai/chat.html`, route `/api/v1/admin/dashboard/`, linked from `backend/templates/admin/index.html` "Open AI Chat"). P26 A5 says "`/admin/ai` replaces the legacy generator chat": this is a new React route, not an edit. `frontend/src/pages/` has `AdminAIControl.tsx` and `AdminAIInsights.tsx` only.

---------------------------------------------------------------------

## 1. P21 Live Card Decks (`06_P21_LIVE_CARD_DECKS_AND_CLASSROOM.md`)

### What exists on main (reuse)
| Need | Exists | Path |
|---|---|---|
| Card + beats | `Card`, `CardExperience` (1:1, `spec` JSON, `status` draft/published), `CardBeatProgress` | `backend/api/courses/models.py` lines 602, 1120, 1155 |
| Scene validator, EN/AR | `validate_scene_spec`, `learner_view`, 7 blocks, max 24 elements, 3 to 9 beats | `backend/services/scene_spec.py` |
| Answer-key boundary | `card_public.public_experience`, `strip_server_only`, `SERVER_ONLY_KEYS` | `backend/services/card_public.py` |
| Card grammar checks | `card_grammar.py` | `backend/services/card_grammar.py` |
| Frontend renderer | `ExperienceCard`, `experienceReducer`, lazy block map | `frontend/src/components/cards/experience/` |
| Session record | `programs.ProgramSession` (title EN/AR, `starts_at`, `duration_minutes`, `join_url`, `is_published`, unique order per program) | `backend/api/programs/models.py` line 194 |
| Masar companion | `ai_coach`, `masar_personalization_service` | `backend/services/` |
| XP rules engine | `gamification.XPRule`, `gamification_service` | `backend/api/gamification/migrations/0009_xprule.py` |
| Queue / cache | Redis cache, `django_rq` | `backend/config/settings/base.py` lines 68, 914 to 921 |
| QR, PDF | `qrcode`, `reportlab` in pyproject | `backend/pyproject.toml` lines 47, 48 |
| Motion libs | `framer-motion`, `@xyflow/react`, `recharts`, `@dnd-kit/*` | `frontend/package.json` |
| Feature flags | `core/feature_registry.py` pattern (`Feature(...)`, entitlement key) | `backend/api/core/feature_registry.py` |

Not on main (verified absent): `LectureDeck`, `DeckCard`, `LiveSession`, `LiveResponse`, any `/present` or `/join` route in `frontend/src/pages`, any WebSocket or SSE code, Cohort model (P19 is not built; `programs` has only Program, ProgramItem, ProgramEnrollment, ProgramItemProgress, ProgramSession, ProgramCertificate).

### Additive migrations needed
Recommended home: **one new app `api/decks`** (LectureDeck, DeckCard, LiveSession, LiveResponse, LiveParticipant). Reason: `api/programs` is owned by P19 (REF_07), so P21 migrations there would collide with P19 numbering.
- `decks 0001`: `LectureDeck`, `DeckCard` (FK to `courses.Card`, FK to `programs.ProgramSession` nullable).
- `decks 0002`: `LiveSession`, `LiveParticipant`, `LiveResponse`.
- `courses 0126`: `Course.is_internal` BooleanField default False (hidden container course for deck cards; excluded from catalogue, search, sitemap, entitlements, bundles). Needs a grep of every `Course.objects` catalogue query when built (P21-A1-T2).
- `programs 0006` (P19-owned, coordinate): per-program deck settings (`lectures_count`, `lecture_minutes`, `cards_per_lecture`, `interaction_level`) as a JSON field on `Program` or a 1:1 `ProgramDeckSettings`. Recommended: 1:1 model in `api/decks` to avoid touching `programs`.
- Feature keys `programs.live_decks`, `programs.live_audience_max`, `programs.deck_ai_builder` go in the P13B registry (data migration in `billing`/entitlements, number assigned by the coordinator).

### Conflicts and how they are avoided
- One card engine: `DeckCard.card -> courses.Card` plus `CardExperience`. No second card model. Live fields (`live_kind`, `audience_visibility`, `speaker_notes`) live on `DeckCard`, never on `Card`.
- Answer keys: live blocks keep keys in the `server` block of the beat (same boundary as P17). `public_experience` must be extended to also strip `speaker_notes` and any live key for audience payloads (P21-A3-T3). Add the live key names to `SERVER_ONLY_KEYS` so `scene_spec._banned_names` rejects reuse.
- Block registry shared with P23: both add names to `scene_spec.BLOCKS` and to `blocks/index.ts`. Avoid a double edit by making P23-A2-T1 (block registry refactor to one table: name, schema, renderer, lazy chunk, `live` flag) the first block task. P21 live blocks then register through it.
- Container course: `Card.course` is required, so deck cards live in a hidden `Course(is_internal=True)` created per deck. This also lets `run_quality_bar(course)` and the P23 richness gate run on a deck unchanged.
- Real-time: new ASGI service, not a replacement of gunicorn. WSGI stays for REST. Deploy block updates nginx + a new systemd unit (`deploy/systemd/` has only the rq worker and synthetic timer units today).
- XP: room points convert through `XPRule`/`gamification_service` only. No parallel XP.
- Programs: `ProgramSession` is the only session record. `LectureDeck.session` links to it; no second schedule.
- Slides/PPTX: none. PDF handout only, built with `reportlab` (already installed) instead of adding WeasyPrint (new system dependency in the Docker image). Open decision D4.

### Tasks
| Id | Task | Done when | Size | Wave |
|---|---|---|---|---|
| P21-A1-T1 | ADR: container course for deck cards (`Course.is_internal`) vs snapshot cards | ADR in `docs/decisions/` | S | W3 |
| P21-A1-T2 | `courses 0126 is_internal` + exclude from catalogue/search/sitemap/entitlement/bundle queries; grep all `Course.objects` listings | Test: internal course never listed | M | W3 |
| P21-A1-T3 | New app `api/decks`: `LectureDeck`, `DeckCard`, admin, serializers | Migration 0001, model tests | M | W3 |
| P21-A1-T4 | Program deck settings model + admin form | Settings saved, defaults per spec | S | W3 |
| P21-A2-T1 | Deck grammar validator `services/deck_grammar.py` (hook + agenda first, interaction every 5 to 8 min, recap + exit ticket last, notes EN/AR on every card, timing sum within 10 percent) | Unit tests per rule | M | W3 |
| P21-A2-T2 | Hook deck grammar into `quality_bar` as part of gate 5 (pedagogy) or new gate for decks | Deck publish refused on grammar fail | S | W3 |
| P21-A3-T1 | Live block schema: `live_kind` enum (poll, quiz, predict, debate, word_cloud, rank, case_decision, team_challenge, think_pair_share, confidence_check, exit_ticket) in `scene_spec` registry | Validator tests with server-only keys | M | W4 |
| P21-A3-T2 | Frontend live block components (audience input + presenter result view) behind the shared block registry | Vitest EN/AR + RTL | L | W4 |
| P21-A3-T3 | Extend `public_experience` to strip speaker notes and live keys for audience payloads | Leak test: no key, no notes in audience JSON | S | W4 |
| P21-A4-T1 | Presenter view `/present/:deckId` (keyboard, B black, T timer, QR + code) | Vitest keyboard flow | L | W3 |
| P21-A4-T2 | Presenter console `/present/:deckId/console` (notes, timer vs plan, controls) | Vitest | L | W3 |
| P21-A4-T3 | Audience view `/join/:code` (low bandwidth, text first) | Vitest, no key in payload | L | W4 |
| P21-A4-T4 | Self-study view: deck as guided sequence in the learner program path; interaction cards become self-check | Notes and instructor-only cards hidden, test | M | W3 |
| P21-A5-T1 | ADR: Django Channels + `channels-redis` vs SSE-only first release; licence and version check | ADR with decision (recommended in D3) | S | W4 |
| P21-A5-T2 | ASGI service, `channels` routing, nginx WebSocket proxy, systemd unit, deploy block text | Owner-run block reviewed by chat-3 | L | W4 |
| P21-A5-T3 | `LiveSession` / `LiveParticipant` / `LiveResponse` models, server-authoritative state, join code rotation | Model + consumer tests | L | W4 |
| P21-A5-T4 | Resync on reconnect, rate limits, moderation queue for open text | Tests | M | W4 |
| P21-A5-T5 | Fallback: 2 s poll endpoint when WebSocket fails | Test with sockets off | M | W4 |
| P21-A5-T6 | Offline presenter bundle (cached deck, interactions skipped) | Opens without network, Playwright | M | W4 **(proposed)** |
| P21-A6-T1 | Room points, team points, streak, badges through `XPRule` caps | No XP outside rules engine, test | M | W4 **(proposed)** |
| P21-A6-T2 | Feed attendance, participation, exit-ticket into tracking (P20 A1) | Rows visible in Learner 360 once P20 lands | M | W5 **(proposed, needs P20)** |
| P21-A7-T1 | AI deck builder: outline to deck (cards, beats, interactions with keys, notes, timing), grounded by KB, Quality Bar gate | Generated pilot deck passes grammar + gate | L | W3 |
| P21-A7-T2 | Instructor tools: simplify, add example, add interaction, rehearsal mode, run-of-show | Scene Studio actions, tests | L | W3 |
| P21-A7-T3 | PDF handout from static card frames with `reportlab` (no PPTX route) | Test: no `.pptx` code path exists | M | W4 **(proposed)** |
| P21-A8-T1 | Admin: deck list, approve/publish, assign instructor, schedule link to `ProgramSession` | Page + permission tests | M | W4 **(proposed)** |
| P21-A8-T2 | Live monitor + post-lecture report | Report numbers match fixtures | L | W5 **(proposed)** |
| P21-A8-T3 | Feature keys + kill switch `PROGRAMS_LIVE_DECKS_ENABLED` registered in `feature_registry.py` | `audit_feature_wiring` green | S | W3 |
| P21-A9-T1 | Load test: 200 simulated audience clients | Result recorded in `docs/` | M | W4 **(proposed)** |
| P21-A9-T2 | Playwright: presenter + console + 3 audience devices, RTL | Spec green | L | W4 **(proposed)** |

Order-given waves: A1, A2, A4, A7 = W3. A3, A5 = W4. The rest are proposed.

---------------------------------------------------------------------

## 2. P23 Card Richness (`05_P23_CARD_RICHNESS_PATTERNS_AND_ELEMENTS.md`)

### What exists on main (reuse)
| Need | Exists | Path |
|---|---|---|
| Card grammar (12 rules) | `card_grammar.py` + tests | `backend/services/card_grammar.py`, `services/tests/test_card_grammar.py` |
| Scene spec validator | 7 blocks, 8 ops, limits | `backend/services/scene_spec.py` |
| EN/AR scene parity | `scene_parity.py` | `backend/services/scene_parity.py` |
| Quality Bar | gates 1, 3, 4, 5, 7, 9 live; 2, 6, 8, 10 not built; `REQUIRED_GATES = (1, 4, 5, 7)`; modes warn / enforce | `backend/services/quality_bar.py` |
| Quality rules, QA | `card_quality_rules.py`, `quality_assurance_service.py` | `backend/services/` |
| TermBase | `knowledge.Term` (migration 0011) | `backend/api/knowledge/models.py` line 820 |
| KB asset / source notes | `KnowledgeAsset` (0012), `kb_retrieval`, `kb_blueprint` | `backend/api/knowledge/` |
| Generators | `course_generator.py`, `enhanced_course_generator.py`, `practice_generator.py` | `backend/services/` |
| Frontend libs installed | `framer-motion`, `@xyflow/react`, `recharts`, `@dnd-kit/*` | `frontend/package.json` |
| Frontend libs NOT installed | KaTeX, Shiki, rough.js, Cytoscape, xterm.js, MapLibre, Matter.js, three.js, dagre, Vega-Lite, mafs | verified by `git grep` of `package.json` (0 hits) |
| Pattern docs | `docs/content/PATTERNS.md` and `services/card_patterns.py` | **not present** |
| Admin gallery | `/admin/content/patterns` | **not present** (`AdminContentStandards.tsx` exists as a neighbour) |

Note: the order says Motion and React Flow are "installed". True (`framer-motion ^12.40`, `@xyflow/react ^12.11`). It also says Recharts and dnd-kit are installed; true. `mafs`, `shiki`, `rough` named by P17 are **not** in `package.json`, so `code_walkthrough` and `math_plot` exist in code with their own implementation, not those libraries. Verify before promising "Shiki + Mafs".

### Additive migrations needed
- `knowledge 0013`: `CardPattern` registry (code, name EN/AR, objective types, domains) **only if** the pattern list must be admin-editable. Recommended: keep patterns as code + YAML (`services/card_patterns.py`), no table, as with `kb_canon.yaml`. Admin gets an override per card only.
- `courses 0126+`: `CardExperience` gets `pattern` (CharField, blank) and `richness` (JSONField: score, breakdown, judged_at, judge_version) and `richness_score` (PositiveSmallIntegerField, null, indexed). Additive, nullable. No new table.
- `courses`: `Course.visual_style` (clean / whiteboard) and `Course.domain_pack` (CharField) additive, or store in a `CourseNavigationPolicy`-style small model. Recommended: two nullable fields.
- `knowledge`: `Exemplar` flag as a boolean on `CardExperience` (`is_exemplar`) instead of a new model. Exemplars are normal cards in a protected "exemplar" course.
- Gate: no table; code in `quality_bar.py`.

### Conflicts and how they are avoided
- One card engine: patterns and elements extend `CardExperience.spec`. No new card type, no new renderer outside the shared block registry.
- Block registry: P23 A2 (13+ new blocks), P21 A3 (11 live kinds) and the P17 backlog (7 missing of 14) all add block names. One table (name, JSON schema, generation template, EN/AR fixture, static fallback frame, lazy chunk, `live` flag, licence field). P23-A2-T1 builds it first. Without it three PRs edit `scene_spec.BLOCKS` and `blocks/index.ts` at once.
- Dependencies: every new library is a `DEPENDENCIES.md` row with licence. Theatre.js studio (AGPL) is never bundled; the order already says so. Penrose and Idyll are references only. Licence scan is ADR task (W5) so licence check at adoption is a manual line in each PR until then.
- Quality Bar: richness is added as **gate 11** (`_LIVE[11]`, `_LIVE_NAMES[11]`, `GATE_NUMBERS = range(1, 12)`; the import-time assert must be updated in the same PR). Start in `warn` mode (existing `QUALITY_BAR_MODE`). It scores cards of a course and averages per lesson; `Lesson` FK exists on `Card.lesson`. Do **not** add it to `REQUIRED_GATES` until the exemplars calibrate the judge (A6), otherwise every old course fails publish.
- Existing content: old cards have no `CardExperience`. The gate applies to cards that have one, and to any new generated card. Old plain cards are listed in a report only (never blocked retroactively). Order rule 2 "no thin cards" holds for new output.
- AI judge: needs P18 AI Control routing (`AITaskRoute`) and budget (`ai_budget`). New task type `card_richness_judge` registered there, not a hardcoded model id (AGENTS.md: model lists are dynamic).
- Pattern selector is called by P02/P17/P19/P21 generators. It lives in `services/card_patterns.py`; generators import it, none re-implements.
- Pilot lessons: three pilot lessons use real course content. They need a course to rebuild; none is named in the order (D5).

### Tasks
| Id | Task | Done when | Size | Wave |
|---|---|---|---|---|
| P23-A1-T1 | `docs/content/PATTERNS.md` (24 patterns: use-when, beats, elements, instruction, validator, 2 EN/AR examples) | File reviewed, 24 entries | L | W2 |
| P23-A1-T2 | `services/card_patterns.py`: pattern registry + validators + `select_pattern(objective_type, domain, history)` | Unit tests; variety rule (no 3 in a row, 4+ per lesson) | L | W2 |
| P23-A5-T1 | Objective classifier (concept, principle, procedure, decision, fact, skill, attitude) and the objective-to-pattern table | Tests per class | M | W2 **(proposed, belongs with A1)** |
| P23-A2-T1 | Block registry refactor: one table for server and frontend; reuse by P21 live blocks | Existing 7 blocks pass unchanged tests | M | W2 |
| P23-A2-T2 | First element batch using installed libs only: `metric_panel`, `toggle_compare`, `scale_stepper`, `failure_injector`, `layered_zoom`, `timeline_scrub`, `tradeoff_matrix`, `confidence_slider`, `expert_tip`, `common_mistake`, `source_note`, `persona_card` | Schema + generation template + EN/AR test + fallback frame per block | L | W2 |
| P23-A2-T3 | Second batch needing new libs: `annotated_chart`, `equation_build` (KaTeX), `decision_tree` (dagre), `framework_builder` (dnd-kit), `document_annotate`, `conversation_sim`, `self_explanation` (P14 rubric grader) | `DEPENDENCIES.md` row + licence per lib, lazy chunk size budget | L | W2 |
| P23-A2-T4 | Heavy blocks: `code_trace_stepper`, `terminal_sim`, `network_graph`, `map_layer`, `physics_mini`, `model_3d` | Lazy only on cards that use them; bundle budget test | L | W5 **(order puts A3/A6/A7 in W5; A2 heavy tail proposed)** |
| P23-A4-T1 | Richness scorer, deterministic part (one claim, example count, visual changes state, active moment within 2 cards, why-it-matters, caps, parity) | Unit tests, fixtures | L | W2 |
| P23-A4-T2 | AI judge with anchored levels, route through AI Control, cached per card version | Judge calibration test on exemplars (offline fixture) | L | W2 |
| P23-A4-T3 | Gate 11 in `quality_bar.py` (warn mode), `CardExperience.richness` fields, migration | Gate result shown in admin Quality Index | M | W2 |
| P23-A4-T4 | Lesson rule: average >= 80, variety, one interactive element per lesson | Test | S | W2 |
| P23-A4-T5 | Generator loop: card below 75 goes back with reasons, bounded retries | Test with stub generator | M | W2 |
| P23-A3-T1 | Domain packs as data (`docs/content/domain_packs.yaml`) read by the selector | 11 packs, test: unknown domain falls back | M | W5 |
| P23-A6-T1 | 30 exemplar cards (2 to 3 per domain) scoring >= 90 | Scores stored, protected course | L | W5 |
| P23-A6-T2 | Admin `/admin/content/patterns` (browse, EN/AR preview, insert into lesson or deck) | Page + permission test | L | W5 |
| P23-A6-T3 | CI regression: exemplar scores must not drop on prompt or model change | CI job | M | W5 **(proposed)** |
| P23-A7-T1 | Diagram style system: semantic shapes, colour meaning, motion grammar tokens, two looks (clean / hand-drawn), Arabic diagram typography, projector-safe variant | Tokens in DESIGN.md + renderer reads them | L | W5 |
| P23-A8-T1 | Playwright EN/AR RTL snapshots + reduced motion + lazy-load budget | Specs green | L | W5 **(proposed, per block batch from W2)** |
| P23-GATE | Three pilot lessons regenerated with patterns, all cards >= 75, lessons >= 80 | Release notes with URLs | M | W5 |

---------------------------------------------------------------------

## 3. P25 Simulations v3 (`08_P25_SIMULATIONS_V3_UPGRADE_AND_MIGRATION.md`)

### 3.1 What exists on main (reuse)
| Need | Exists | Path |
|---|---|---|
| v1 models | `SimulationTemplate` (`engine_version` default 1, `simulation_mode` guided/dynamic), `SimulationPhase`, `SimulationSession` (`engine_version`, `seed`, `parent_session`), results, certificates | `backend/api/simulations/models.py` |
| v2 engine | `engine/core` (expr, rng, world, lint), `events`, `actions`, `assessment` (competencies, certification, scoring, rules), `analysis` (attribution, **balance**, **expert**), `schema/definition_v2`, `snapshots` | `backend/api/simulations/engine/` |
| Kinds | **only** `kinds/stocks_flows.py`. `kinds/__init__.py` is **empty**: there is no registry. `stocks_flows.py` defines `KIND`, expects a spec `{'kind', 'definition', 'sections'}` | `engine/kinds/` |
| Legacy adapter | `adapters/legacy_v1.py::to_narrative_layer(template)`. Read-only, guided only, narrative layer only. It does not carry scoring criteria or KPIs | `engine/adapters/legacy_v1.py` |
| Playtest base | `analysis/balance.py` (`rollout`, `analyse`, `balance_config`), `analysis/expert.py` (`run_expert`, `expert_win_rate`). Rollouts are policy-driven | `engine/analysis/` |
| v2 experience | briefing, advisors, debrief, debrief chat, daily, ranking, rewind, forecast, series | `simulations/experience/*.py` |
| Presentation data | `ScenarioPresentation` (scenario string id, locale, briefing JSON, draft/published), `AdvisorProfile`, `DebriefMessage`, `SimulationRunRank`, `DailyChallenge` | `simulations/models_experience.py` |
| v2 API | allow-listed `SCENARIOS = {'marketing_budget_v2'}`, fixture file loading, template auto-created on start (`description 'Engine v2 scenario'`) | `simulations/views_v2.py` lines 45, 63, 187 |
| Frontend | `SimulationPlayV2.tsx`, `features/simplay/*` (Briefing, Operate, Debrief, Advisors, Rewind, WhatIf, Lever, KpiChart, EventInbox, DailyCard, V2ScenarioList), v1 `components/simulation/*` | `frontend/src/` |
| Flags | `SIM_ENGINE_V2_ENABLED` (ON live), `simulations/flags.py` | `backend/config/settings/base.py` line 114 |
| Admin | `AdminScenarios.tsx` (presentations), `AdminSimulationGenerator.tsx`, `views_admin_scenarios.py`, Django admin | `frontend/src/pages/`, `simulations/` |

Not on main: any kind except `stocks_flows`; `numpy`, `simpy`, `mesa`, `pysd`, `inkjs` (no hits in `pyproject.toml` or `package.json`); instructor/cohort run mode; rounds; multiplayer; stakeholder agents with memory; bot playtests in CI as a publish gate; DB-backed scenario definitions; v1-to-v3 mapping; any `SIM-V3-MIGRATION-INVENTORY.md`.

Correction to the order's "Verified starting point": `SimulationVersion` is a changelog table, not a definition store (finding 2). Dynamic templates (9 profession journeys) are also in the v1 family and are not "scenarios" in the v3 sense.

### 3.2 Additive migrations needed (latest simulations migration is 0018; coordinator numbers)
- `simulations 0019`: extend `SimulationVersion` (nullable, additive): `engine_version` (small int), `kind` (char), `definition` (JSON), `status` (draft/review/published), `playtest_report` (JSON), `source_template` stays the existing FK. Alternative: new `ScenarioDefinition` model. Recommended: extend `SimulationVersion` (D2).
- `simulations 0019` (same file): `SimulationTemplate.v3_scenario` (char, blank) and `SimulationTemplate.upgrade_state` (char: none, queued, in_review, upgraded) for the "upgraded" badge and "new sessions use v3".
- `simulations 0019`: `SimulationSession.version` FK to `SimulationVersion` (nullable) to pin the definition used. Needed for "v1 stays runnable for in-progress sessions".
- `simulations 0020`: rounds: `SimulationRound` (session or run, index, state snapshot ref, closed_at), team/run model for multiplayer and instructor runs: `SimulationRun` (instructor, cohort or session link, scenario, state, round, params JSON) and `SimulationRunMember` (team, user). Wait for P19 cohort/P21 `LiveSession` FK target; keep FKs nullable and string-referenced.
- `simulations 0021`: stakeholders: `StakeholderState` is **not** a table; trust/mood meters live in the engine world state (deterministic), dialogue memory in a JSON field on the session. Avoids a new table and keeps replay deterministic.
- `simulations 0022`: `TeachingNote` (scenario, locale, content JSON, status) or reuse `ScenarioPresentation` with a `kind` column. Recommended: extend `ScenarioPresentation` with `kind` (`briefing`, `teaching_note`), unique constraint updated.
- `simulations`: `MigrationJob` (template, archetype, status, reviewer, playtest result, created_at) for the migration queue.
- No migration touches or drops v1 tables. All existing columns stay.

### 3.3 Conflicts and how they are avoided
- One simulation engine: kinds register in `engine/kinds/` through a new registry (`__init__.py` is empty today). `stocks_flows` is registered first, unchanged. Every kind implements the same interface (validate, init state, tick, actions, attribution hooks, expert policy).
- **Determinism rule** (order rule 4): numbers only from the kind model with seeded RNG (`engine/core/rng.py`). LLM text goes through schema-validated narrative slots. Test: the LLM stub changing text never changes state hash.
- `queue_ops`: SimPy is MIT but `ALL-SLICES-PLAN` P04-S2-T14 (ADR-P04-003) says SimPy only if a 1,000-tick benchmark fails. Do that benchmark first (P25-A1-T2). If a pure-Python discrete-event loop with the existing RNG passes, skip SimPy and avoid a dependency. `agent_market` with Mesa needs `numpy`/`pandas` stack: heavy image change. Prefer in-house agent loop first; take Mesa only if an ADR shows a need.
- `investigation`, `workspace`, `stakeholders`, `queue_ops`, `population` already exist as **P04-S2-T01..T05** rows (ALL-SLICES-PLAN) with different names (`population`, `stakeholders`). P25 kind names (`agent_market`, `stakeholder_roleplay`) are the same work. Use P25 names and mark the P04-S2 rows as superseded to avoid building two. Also P05-S2 rows (Studio editor, versioning, AI generation) overlap with P25 A6; P25-A6 tasks must say "extends P05-S2-T13..T16", not build a second studio.
- Legacy adapter limit: `to_narrative_layer` drops scoring criteria and KPIs. Conversion (A4 step 3) needs a richer extractor: `resources_config` (KPIs with min/max/initial), `endings`, `random_events`, `personas`, `learning_objectives`, `target_skills`, plus phase `available_actions` and `transitions`. All of those fields exist on `SimulationTemplate` (`models.py` lines 98 to 312). The extractor is new code on top of the adapter, not a replacement.
- Certificates and history: `SimulationCertificate` is unique per user and rule (`sim_certificate_user_rule_unique`) and keyed on rules, not template, so a v3 run can satisfy the same rule. `SimulationResult`, `CompetencyEvidence` rows are never rewritten. Migration only adds.
- v1 and v3 side by side: `views_v2.start` currently creates a template row `v2-<scenario>` per scenario (`_scenario_of`). For v3 the upgraded v1 template keeps its row; the new scenario gets its own `v2-` style row. Catalogue shows one card: list endpoint returns the upgraded flag and routes "play" to v3.
- Real-time (multiplayer, instructor-led): depends on P21-A5. P25-A3 modes cannot start until P21-A5-T3 exists. Instructor-led without live sync can start in async form (rounds closed by instructor, results polled); noted in tasks.
- Playtest gate is a publish gate: `analysis/balance.py` already has `rollout/analyse` and `expert.py` has expert policy. Extend them with the four bot policies and 1,000-run budget; reuse, do not write a new harness. `P04-S2-T15` ("balancing report blocks publish") is the same gate: do once.
- 1,000 runs per scenario in CI is a cost. Use 200 seeds in CI and 1,000 in the nightly/pre-publish job (D6).
- Numpy: not installed. `portfolio_project` Monte Carlo can use the standard library `random` through the existing RNG; avoid adding numpy for this.
- Admin copilot (P26) calls the same migration and draft services; no separate path.
- ProgramItem can point to simulations (typed FK, PROTECT, per `programs/models.py` docstring). Template rows must never be deleted by migration; v1 stays. Good.

### 3.4 Tasks
Kind tasks include JSON schema, validators, balance harness, expert policy, tests (per order).

| Id | Task | Done when | Size | Wave |
|---|---|---|---|---|
| P25-A0-T1 | ADR: DB-backed scenario definitions (extend `SimulationVersion` or new model), allow-list replaced by published-status lookup | ADR + decision | S | W2 |
| P25-A0-T2 | Migration 0019 (version fields, template link fields, session pin) | `makemigrations --check` clean | M | W2 |
| P25-A0-T3 | `load_spec` reads published DB definition first, fixture file as fallback; keep `SCENARIOS` behaviour for `marketing_budget_v2` | Existing `tests_views_v2*` stay green | M | W2 |
| P25-A1-T1 | Kind registry in `engine/kinds/__init__.py`, kind interface, `stocks_flows` registered | Existing `tests_engine_stocks_flows` green | M | W2 |
| P25-A1-T2 | `queue_ops` (discrete event, in-house; 1,000-tick benchmark vs SimPy decision) | Determinism + balance tests | L | W2 |
| P25-A1-T3 | `stakeholder_roleplay` (trust/power meters in engine state; bounded LLM dialogue slots; memory JSON) | LLM cannot change numbers test | L | W2 |
| P25-A1-T4 | `investigation` (evidence graph, hypotheses, test cost) | Hidden-cause fixture tests | L | W2 |
| P25-A1-T5 | `supply_chain` on `stocks_flows` (Beer-Game style, original design) | Bullwhip fixture | L | W4 **(proposed)** |
| P25-A1-T6 | `competitive_rounds` (firms x segments x rounds) | Rounds + shared market tests | L | W4 **(proposed, needs A2-T? rounds)** |
| P25-A1-T7 | `agent_market` (in-house agent loop; Mesa only after ADR) | Seeded determinism | L | W4 **(proposed)** |
| P25-A1-T8 | `crisis_timeline` (branching events; Ink via `inkjs` only after licence/ADR check) | Branch coverage test | L | W4 **(proposed)** |
| P25-A1-T9 | `portfolio_project` (resource allocation, risk events, Monte Carlo with std RNG) | Distribution test | L | W4 **(proposed)** |
| P25-A1-T10 | `workspace` (artefact graded by P14/P20 graders) | Grader fixtures; hidden keys not in payload | L | W4 **(proposed)** |
| P25-A2-T1 | v3 command dashboard: KPI targets, sparklines, alerts (extends `features/simplay/OperateStage`, `KpiChart`) | Vitest EN/AR | L | W3 |
| P25-A2-T2 | Charts and reports (P&L, funnel, queue, risk, forecast bands) via Recharts | Vitest | L | W3 |
| P25-A2-T3 | Progressive lever unlock (implicit scaffolding) | Test unlock rules | M | W3 |
| P25-A2-T4 | Stakeholders panel with trust meters and chat | Test + injection fence | L | W3 |
| P25-A2-T5 | Rounds: practice, scored, report card (`SimulationRound`) | Round tests | L | W3 |
| P25-A2-T6 | Debrief upgrade: evidence timeline, expert-path comparison, practice recommendations, optional second run | Tests | L | W3 |
| P25-A2-T7 | P23 element kit in briefing and debrief cards | Needs P23-A2-T1 | M | W4 |
| P25-A5-T1 | Bot policies (random, greedy, cautious, expert) on `analysis/balance.py` | Unit tests | M | W3 |
| P25-A5-T2 | Playtest checks (no dominant trivial strategy, expert in top band, random low, variance, no impossible state, round time 5 to 15 min, attribution explainable) | Report JSON | L | W3 |
| P25-A5-T3 | Publish gate wired to status change (blocks publish) + CI job (200 seeds) | Test: failing report refuses publish | M | W3 |
| P25-A5-T4 | Content checks on briefing/debrief: P16 Quality Bar + P23 richness + EN/AR parity | Test | M | W4 **(proposed)** |
| P25-A6-T1 | Studio per-kind editors (params, events, levers, stakeholders, rubrics, teaching note); extends P05-S2-T13..T16 | Draft save/load test | L | W4 **(proposed)** |
| P25-A6-T2 | Playtest report page, version diff, publish, rollback, migration queue view | Page + permission tests | L | W4 **(proposed)** |
| P25-A3-T1 | Instructor-led run (`SimulationRun`): configure, open/close rounds, inject events, class dashboard | Async version first | L | W4 |
| P25-A3-T2 | Teaching note generator (objectives, timing, debrief questions, common strategies) | Educator-only visibility test | M | W4 |
| P25-A3-T3 | Teams / multiplayer on the P21 real-time layer | Needs P21-A5-T3; sync test | L | W4 |
| P25-A4-T1 | Inventory job `simulation_inventory` writing `docs/decisions/SIM-V3-MIGRATION-INVENTORY.md` (domain, phases, KPIs, usage, ratings, certificates linked) | File produced from real DB on staging | M | W4 |
| P25-A4-T2 | Richer v1 extractor (KPIs, endings, events, personas, objectives, actions, transitions) on top of `legacy_v1` | Fixture test on 3 domains | L | W4 |
| P25-A4-T3 | Archetype classifier (AI + human confirm), merge-by-difficulty proposals | Review queue | L | W4 |
| P25-A4-T4 | Convert pipeline: draft v3 version per template, EN/AR, calibrate, playtest, reviewer approve, publish | End-to-end on 1 template | L | W4 |
| P25-A4-T5 | Migration batches in usage order (section 3.5); each batch is a PR or an admin job run | First 30 percent published | L | W4 |
| P25-A4-T6 | "Upgraded" catalogue flag and v1 fallback for in-progress sessions | Test: old session resumes on v1 | M | W4 |
| P25-A4-T7 | PROGRESS.md migrated / total per domain | Updated by job | S | W4 |
| P25-A7-T1 | 22 exemplar scenarios (list in order section A7) | Each passes playtest, 2 per domain | L | W4 (W2 for the first three, per order) |
| P25-A8-T1 | Test suite: kinds, determinism, "LLM cannot change numbers", migration keeps sessions and certificates, EN/AR snapshots | Green | L | W4 **(proposed)** |
| P25-GATE | 10 kinds; 22 exemplars pass; 30 percent migrated; one instructor-led run with class debrief; pre/post gain report | Release notes | L | W4/W5 |

Order-given waves: A1 `queue_ops`, `stakeholder_roleplay`, `investigation` = W2. A2 and A5 = W3. A4 and A7 = W4. A3 = W4. The seven other kinds have no wave in the order; proposed W4 so the "all 10 kinds" gate is possible in W4/W5.

### 3.5 Existing simulations to migrate (from seed commands)

Counted by `git grep "slug="` in `backend/api/simulations/management/commands/*.py` at `dd11b52`. Each `seed_*_simulations.py` has 1 domain row plus the template rows listed. **Seed commands are not the live database.** Some may not have been run live, some rows may have been edited. Exact count and usage come from P25-A4-T1 (inventory job on staging or live read-only). Treat the numbers as "templates defined in code".

| Domain (seed file) | Templates | Slugs (abbreviated) |
|---|---|---|
| Marketing (`seed_marketing_simulations`) | 12 | facebook-ads-campaign-setup, google-ads-optimization, landing-page-conversion-optimization, multi-touch-attribution, retargeting-campaign-strategy, channel-mix-optimization, content-strategy-planning, seo-content-optimization, viral-content-creation, social-media-strategy, influencer-partnership-campaign, social-media-crisis-management |
| Business strategy (`seed_business_strategy_simulations`) | 15 | swot-analysis, five-forces, corporate-strategy, process-optimization, supply-chain, lean-six-sigma, budgeting, financial-analysis, investment-analysis, partnership-id, deal-structuring, strategic-alliance, risk-identification, risk-mitigation, crisis-management |
| Data analysis (`seed_data_analysis_simulations`) | 15 | eda-basics, statistical-analysis, causal-inference, dashboard-basics, kpi-design, predictive-analytics, etl-basics, data-warehouse, data-governance, ml-basics, feature-engineering, deep-learning, viz-basics, narrative-building, exec-presentation |
| Cybersecurity (`seed_cybersecurity_simulations`) | 15 | ir-basics, malware-analysis, apt-response, vuln-scanning, web-pentest, network-pentest, code-review-basics, arch-review, compliance-audit, indicator-analysis, behavioral-analysis, advanced-hunting, gdpr-basics, soc2-audit, multi-compliance |
| Product management (`seed_product_management_simulations`) | 15 | user-interviews, market-research, product-market-fit, feature-prioritization, roadmap-planning, strategic-trade-offs, user-stories, prd-writing, acceptance-criteria, stakeholder-comms, stakeholder-alignment, executive-buy-in, metric-definition, funnel-analysis, cohort-analysis |
| Entrepreneurship (`seed_entrepreneurship_simulations`) | 15 | problem-discovery, startup-idea-evaluation, market-sizing-tam-sam-som, mvp-definition, early-customer-acquisition, product-market-fit-signals, pitch-deck-creation, investor-pitch-meeting, term-sheet-negotiation, growth-channels-testing, unit-economics-optimization, scaling-team-culture, pivot-or-persevere, competitive-response-strategy, acquisition-offer-evaluation |
| Freelancing (`seed_freelancing_simulations`) | 15 | freelance-profile-optimization, cold-outreach-clients, niche-positioning-strategy, discovery-call-freelance, winning-proposal-writing, value-based-proposals, setting-freelance-rates, rate-negotiation-freelance, raising-rates-existing-clients, project-kickoff-freelance, managing-scope-creep, difficult-client-resolution, requesting-testimonials, generating-client-referrals, retainer-conversion-strategy |
| Design / UX (`seed_uiux_design_simulations`) | 15 | user-interview-basics, persona-development, journey-mapping-workshop, information-architecture-basics, interaction-patterns, microinteractions-design, visual-hierarchy, color-systems-design, design-system-creation, usability-test-planning, moderated-usability-test, usability-findings-analysis, accessibility-fundamentals, accessibility-audit, inclusive-design-strategy |
| Soft skills (`seed_soft_skills_simulations`) | 15 | team-motivation, delegation, vision-strategy, negotiation-basics, win-win-negotiation, high-stakes-negotiation, active-listening, difficult-conversations, exec-communication, early-conflict, mediation, crisis-conflict, priority-setting, deep-work, time-blocking |
| AI / ML (`seed_ai_ml_simulations`) | 9 | prompt-basics, chain-of-thought, multi-agent, dataset-prep, fine-tuning, hyperparameter-optim, model-deployment, ml-monitoring, ml-cicd |
| Diverse types (`seed_diverse_types`) | 12 | debug-api-authentication-flow, debug-database-performance, debug-data-pipeline, mission-quarterly-campaign, mission-product-launch, mission-social-media-campaign, case-study-market-entry, case-study-merger-analysis, case-study-system-architecture, project-fullstack-app, project-api-design, project-brand-identity |
| Other guided | 3 | startup-crisis-taskflow (`seed_simulations`), feedback-delivery, feature-validation (`create_remaining_simulations`) |
| **Guided total** | **156** | |
| Dynamic career journeys (`seed_dynamic_templates`) | 9 | one per profession: marketing, business, project-management, entrepreneurship, sales, human-resources, finance, programming, ux-ui-design |
| v2 | 1 | `marketing_budget_v2` (fixture, not in the seed commands; `engine_version=2`) |

Also in code: phase seed commands exist for AI/ML, business (3 files), cyber (5), data (3), design (3), diverse (3), entrepreneurship (3), freelancing (3), marketing (2), product (3), soft skills (3). The three "Other guided" templates have no phase seed file in the folder; check their phases in the inventory job. A guided template with no phases cannot be converted by the adapter (it returns an empty phase list).

**Usage-order guess (before real data).** Usage counts are in the DB (`SimulationTemplate.completion_count`, `average_score`, `is_featured`, `course`/`is_capstone` links), not in the repo, so this is a guess from the owner's domain order (A4 step 6) and must be replaced by the inventory job output:
1. Paid-path first: any template with `course` set or `is_capstone=True`, then `is_featured=True` (from DB).
2. Batch 1 (order's first 30 percent, 47 of 156): Marketing 12, Business strategy 15, Data analysis 15, plus the first 5 Cybersecurity (ir-basics, malware-analysis, apt-response, vuln-scanning, web-pentest). Within a domain: highest `completion_count` first.
3. Batch 2: remaining Cybersecurity 10, Product management 15, Entrepreneurship 15.
4. Batch 3: Freelancing 15, Design/UX 15, Soft skills 15.
5. Batch 4: AI/ML 9, Diverse types 12, Other guided 3.
6. Dynamic journeys (9): not part of the 156; handle as a separate batch after Batch 4 or as "journey series" (P25 Part B item 3). Recommend excluding them from the 30 percent denominator (D7).
7. Merge candidates (one richer scenario with difficulty levels), by topic overlap, to confirm in A4-T3: `channel-mix-optimization` with `growth-channels-testing`; `crisis-management` with `social-media-crisis-management`; `stakeholder-alignment` (PM) with `stakeholder-comms` and `executive-buy-in`; `negotiation-basics`, `win-win-negotiation`, `high-stakes-negotiation` as one three-level scenario; `rate-negotiation-freelance` with `raising-rates-existing-clients`; `user-interview-basics` (Design) with `user-interviews` (PM). These are guesses from slugs only; no phase content was read.

Archetype hints for the classifier (guess from slugs): budgeting, financial-analysis, unit-economics-optimization, setting-freelance-rates => `stocks_flows`; supply-chain => `supply_chain`; ir-basics, apt-response, advanced-hunting, indicator-analysis => `investigation` or `crisis_timeline`; negotiation-*, difficult-*, mediation, term-sheet-negotiation, stakeholder-* => `stakeholder_roleplay`; roadmap-planning, risk-* => `portfolio_project`; dashboard-basics, pitch-deck-creation, prd-writing, winning-proposal-writing => `workspace`; support-style ops => `queue_ops`.

---------------------------------------------------------------------

## 4. P26 Admin AI Copilot (`09_P26_ADMIN_AI_COPILOT_FULL_ACCESS.md`)

### What exists on main (reuse)
| Need | Exists | Path |
|---|---|---|
| Chat endpoint | `AdminAIChatView` (superuser-only: `IsSuperuser`), one intent per message, dict of handlers | `backend/api/admin_ai/views.py` lines 41, 69, 163 |
| Allow-list and arg rules | `READ_ONLY_ACTIONS` (8 names), `PARAM_RULES`, `validate_params`, kill switch `ADMIN_AI_OPERATOR_ENABLED` | `backend/api/admin_ai/operator_policy.py` |
| Tool registry | `ToolRegistry`, `ToolSpec` (name, schema, class read/draft/sensitive_write, permission, cost, executor, verifier); `sensitive_write` cannot register unless env `AGENT_SENSITIVE_WRITE_ENABLED` is 1 | `backend/services/agent_tools/registry.py`, `base.py` |
| Untrusted fence | `agent_tools/untrusted.py` + `tests_untrusted_fence.py` | `backend/services/agent_tools/untrusted.py` |
| Plans | `AgentPlan` (status machine proposed to approved to running to done/failed/cancelled/expired, `steps`, `risks`, `cost_estimate`, `rollback_note`, `approved_by`), `AgentToolCall` (tool, redacted args, ids, status) | `backend/api/admin_ai/models.py` lines 195 to 295, migration 0010 |
| Plan recording | `agent_plans.record_plan`, `record_tool_call` (refuses write tools unless plan approved/running; staff actor only), `redact`, `get_plan_for`; behind `AGENT_PLANS_DB` | `backend/api/admin_ai/agent_plans.py` |
| Cache plan path | `AdminAIService.store_plan/get_plan` (cache) still the real store while `AGENT_PLANS_DB` is off | `backend/services/admin_ai_service.py` line 104 |
| Caps | `ai_budget.reserve_agent_call` per admin and per tool, per-day | `backend/services/ai_budget.py`, `views_agent_caps.py` |
| Permissions | `ai_agent.use`, `ai_agent.plan`, `ai_agent.approve` (role-only, critical for approve) | `backend/api/core/permission_catalogue.py` lines 51 to 53 |
| MFA | `staff_mfa.require_recent_mfa`, `requires_step_up`, `StaffMFAState`; `ADMIN_MFA_REQUIRED` env | `backend/api/users/staff_mfa.py`, `base.py` line 104 |
| Audit | `core/audit.py`, `_audit_log(...)` in chat view (tool refused, bad args, caps) | `backend/api/core/audit.py` |
| AI Control | vault, routes, budgets, switches, discovery, insights pages | `admin_ai/views_ai_*.py`, `AdminAIControl.tsx`, `AdminAIInsights.tsx` |
| Existing tools to promote | `create_course`, `create_bundle` (preview), `improve_course`, `create_roadmap`; handlers also exist for `expand_course`, `bulk_generate`, `edit_course`, `switch_mode` that are **not** on the allow-list (refused today) | `views.py` lines 163 to 178 |
| Course pipeline | `curriculum_planner`, `course_generator`, `enhanced_course_generator`, `quality_bar` | `backend/services/` |
| Notifications | `AdminNotification`, `admin_notifications.py` | `admin_ai/` |
| Flags | `AdminFeatureFlag` (`FeatureFlag` model, evaluator) | `admin_ai/models.py`, `views_flags.py` |

Not on main: any write tool; plan UI; autonomy settings; undo; per-step approval; bundle/simulation/program/promo/campaign/import services behind tools (P19, P20, P24 are not built; P25 studio pipeline is not built). `AdminDashboardView` serves a Django template; no React chat page.

### Additive migrations needed (latest `admin_ai` migration is 0013)
- `admin_ai 0014`: `AgentPlan`: `autonomy` (char, blank), `requested_via` (`chat` / `recipe`), `proposed_by_ai` (bool), `mfa_verified_at` (datetime null), `recipe` FK (null). `AgentToolCall`: `step_index` (int), `risk` (char), `undo` (JSON: how to undo, e.g. object ids and handler name), `undone_at` (datetime null), `approved_by` (FK null), `mfa_verified_at` (null). All nullable or defaulted.
- `admin_ai 0015`: `AgentRecipe` (admin FK, name, prompt/plan template JSON, created_at) for "saved recipes".
- `admin_ai 0015`: `CopilotToolPolicy` (tool name unique, autonomy level, daily cap override) for `/admin/ai-control` Copilot tab. Alternative: store in `AdminFeatureFlag` JSON. Recommended: small own table.
- `admin_ai`: conversation memory per admin: new `AdminChatMessage` (admin, role, content, plan FK null, created_at). Today chat history is passed from the client (`conversation_history`); there is no stored memory. Needed for "conversation memory per admin".
- No change to other apps. Each tool calls services owned by other phases.

### Conflicts and how they are avoided
- One admin chat: keep `/api/v1/admin/chat/`. New React page `/admin/ai` calls it; legacy Django template route `dashboard/` becomes a redirect (A5) only after the React page is live. Do not add a second chat endpoint.
- One tool registry: the registry is built from `READ_ONLY_ACTIONS` (`_register_existing`). P26 adds specs for write tools through `registry.register`, which needs `AGENT_SENSITIVE_WRITE_ENABLED=1` for `sensitive_write` class. The two lists must not drift: today `operator_policy` is the first gate. Plan: make the registry the single source and derive `READ_ONLY_ACTIONS` from `tool_class == read` plus a separate `WRITE_ACTIONS` set (P26-A1-T1). Keep fail-closed behaviour and its tests (`tests_agent_tool_registry`, `tests_tool_safety`).
- Names: promote `create_course` and `create_bundle` from preview to draft/real in place (class `draft`, then `sensitive_write` for priced bundle). Do **not** add `create_course_draft` as a second name; map the order's names as aliases only in the planner prompt.
- Plan storage: cache path and DB path both exist. Make DB plans the only store for write tools (`AGENT_PLANS_DB` on). Cache plans stay for the old preview text only. Retire the cache path in P26-A2-T1.
- Two-person rule (finding 4): D1.
- Step-up MFA (finding 5): one shared `require_recent_mfa` used by plan approval; remove the `step_up_ok` stub in `views_ai_control` in favour of it (same PR as the first high-risk tool). Owner order rule 7: money, publish, imports, sends and flags need approval + step-up MFA, so `ADMIN_MFA_REQUIRED` must be ON before any of those tools run. Enrolment of staff first (`staff_mfa_views`). Round 2 makes this three tasks, in order, in W1: P26-A0-T1 staff TOTP enrolment; P26-A0-T2 replace the `step_up_ok` stub with the shared `require_recent_mfa` (turning the flag on with the stub in place refuses every vault write, because the stub returns False when the flag is on); P26-A0-T3 turn `ADMIN_MFA_REQUIRED` on. They come before any P26 high-risk tool and before P20-A2-T2 vault writes need step-up.
- Permissions: copilot plan cannot exceed the requester's permissions. `IsSuperuser` on the chat today makes this trivially true; if non-superuser staff get chat access later, each tool needs `has_permission(user, tool.permission)` from `permission_catalogue`. Add a test that iterates registered tools and checks the permission code exists in the catalogue.
- Untrusted content: tools read imported files, sources and emails. The `untrusted.py` fence wraps them; P26 test A6 must cover each new read tool that returns user or file text. Tool args come from the model and go through `validate_params` (`PARAM_RULES`, EDU-SEC-15), extended per new tool (no free-form keys).
- Forbidden tools (secrets, delete user data, refunds, roles, audit off, bypass Quality Bar) are enforced by absence from the registry plus a test listing them. `redact()` keeps secret-looking keys out of `AgentToolCall.args`.
- Dependencies on unbuilt phases: `import_people` (P24), `create_promo_codes`, `set_price`, `toggle_promo_field` (P24 A4/A5), `create_campaign`, `create_series`, `send_now` (P20), `create_program`, `create_cohort`, `generate_lecture_decks` (P19, P21), `create_simulation_draft`, `migrate_simulation_to_v3` (P25). Each tool task below is "blocked until" its service exists. The order puts P26 A1 to A2 in W3 "read-only first, then drafts", and high-risk tools in W5. W3 can only ship the framework plus tools whose service exists: `create_course`, `revise_course` (`improve_course`/`edit_course`), `create_bundle` (as draft), `report`, `toggle_flag` (needs approval), `publish`/`unpublish` of courses.
- Existing promo engine: the P07 promo engine (`PromoCode`, `PromoRedemption`) exists per REF_07; P24 adds bulk and switches. `create_promo_codes` must call the P07 service, never create rows directly.
- Quality gates: the copilot calls the same generation pipeline and the same `run_quality_bar`; it never calls `Course.save(status=published)` directly. `publish` is one function shared with the manual publish flow. In `warn` mode the gate does not block, so the copilot must treat a non-pass as "report and stop" itself (A3), independent of `QUALITY_BAR_MODE`.
- Models: copilot model routing through `AITaskRoute` (P18); no model id in code. Cost estimate in the plan comes from `ai_budget` task budgets; today `AgentPlan.cost_estimate` exists but nothing fills it.
- Background execution: `django_rq` is installed and there is an rq worker systemd unit; plan execution runs as rq jobs. Progress via polling endpoint (no WebSocket needed; keeps P26 independent of P21-A5).

### Tasks
| Id | Task | Done when | Size | Wave |
|---|---|---|---|---|
| P26-A1-T1 | Registry as single source: derive allow-list from registry; add `WRITE` set; keep fail-closed + existing tests | All `tests_agent_tool_registry`, `tests_tool_safety` green | M | W3 |
| P26-A1-T2 | Promote `create_course` to real draft creation through `course_generator` + `quality_bar`; keep preview text | Draft course created, Quality Bar report attached, test | L | W3 |
| P26-A1-T3 | `revise_course` (new version) from `improve_course` / `edit_course` handlers | Test: version reverted by undo | M | W3 |
| P26-A1-T4 | `create_bundle` draft + `set_price` path (money = high) | Needs approval + MFA test; bundle goes through `BundleAdapter` rule in REF_07 | L | W3 draft, W5 priced |
| P26-A1-T5 | `report(query)` read-only analytics tool | Test | S | W3 |
| P26-A1-T6 | `publish` / `unpublish` / `toggle_flag` (high) | Approval + MFA + Quality Bar test | L | W5 |
| P26-A1-T7 | `create_simulation_draft`, `migrate_simulation_to_v3` | Blocked until P25-A6 studio services; tests | M | W4/W5 **(proposed)** |
| P26-A1-T8 | `create_program`, `create_cohort`, `generate_lecture_decks` | Blocked until P19 / P21-A7 | M | W5 **(proposed)** |
| P26-A1-T9 | `import_people` (preview first) | Blocked until P24 Import Service | M | W5 |
| P26-A1-T10 | `create_promo_codes`, `toggle_promo_field` | Blocked until P24 A4/A5; calls P07 promo service | M | W5 |
| P26-A1-T11 | `create_campaign`, `create_series`, `send_now` (send modes respected) | Blocked until P20; never auto for money, disputes, legal | L | W5 |
| P26-A2-T1 | Plan lifecycle on `AgentPlan`: turn request into plan (steps, objects, cost, time, risk, approvals); DB-only store | Plan JSON schema test | L | W3 |
| P26-A2-T2 | Autonomy levels per tool (`CopilotToolPolicy`) + `/admin/ai-control` Copilot tab | Defaults: medium plan_approval, high step_approval; test | M | W3 |
| P26-A2-T3 | Approval flow with step-up MFA; resolve D1 (two-person rule) | Test: money/publish/import/send/flag refuse without recent MFA | L | W3 (needs `ADMIN_MFA_REQUIRED` ON) |
| P26-A2-T4 | Background executor on rq with per-step status, stop on failure, explain + propose fix | Failure test | L | W3 |
| P26-A2-T5 | Undo: discard draft, revert version, disable promo, revert price from history, import 24 h undo from P24 | One undo end to end | L | W3 draft/version, W5 rest |
| P26-A2-T6 | Audit completeness: who asked, plan, approvals, calls with sanitized args, results | Test: every executed step has an audit row | M | W3 |
| P26-A3-T1 | Quality loop: bounded retries, report remaining issues, never publish below gate | Stub-generator test | M | W3 |
| P26-A3-T2 | Pricing helper: suggest from market data and P13A rules, then ask owner for the number | Test | S | W5 **(proposed)** |
| P26-A4-T1 | Read tools: catalogue, analytics, quality reports, KB, pricing, cohorts, mailbox status (no secrets), flags, PROGRESS | Each wrapped by untrusted fence test | L | W3 **(proposed)** |
| P26-A4-T2 | Per-admin conversation memory + saved recipes (`AdminChatMessage`, `AgentRecipe`) | Test | M | W3 **(proposed)** |
| P26-A4-T3 | Route copilot models through AI Control; log cost per plan | Test | S | W3 **(proposed)** |
| P26-A5-T1 | React `/admin/ai`: chat, plan cards (Approve/Edit/Reject), progress timeline, created-objects panel, quick actions, Arabic-first | Vitest EN/AR | L | W3 **(proposed)** |
| P26-A5-T2 | Redirect legacy template chat route once new page is live; keep banner link updated in `backend/templates/admin/index.html` | Test | S | W3 **(proposed)** |
| P26-A6-T1 | Blocking security tests: injection from imports/sources/emails, forbidden tools unreachable, args validated, approvals + MFA, per-tool caps, plan within requester permissions, audit completeness | Suite green in CI | L | W3 (start), W5 (high-risk set) |
| P26-GATE | Owner gate: course draft, bundle, simulation draft, import 20 people, 50 promo codes, each high-risk step with MFA, one undo | Screenshots + test output | L | W5 |

---------------------------------------------------------------------

## 5. Cross-phase order and dependencies (what blocks what)

1. P23-A2-T1 (block registry) before P21-A3 and P25-A2-T7.
2. P21-A5 (real-time) before P25-A3-T3 (multiplayer) and before P21 live blocks can be tested end to end.
3. P25-A0 (DB-backed scenarios) before P25-A4 (migration), before P26-A1-T7.
4. P24 Import Service before P26-A1-T9; P24 promo/price before P26-A1-T4/T10; P20 before P26-A1-T11 and P21-A6-T2.
5. `ADMIN_MFA_REQUIRED` ON + staff enrolment before any P26 high-risk tool.
6. P19 cohort model before P25 instructor-led cohort link and P21 session-to-cohort link (use nullable FKs by string reference until then).
7. P17 live (flag `EXPERIENCE_ENGINE_ENABLED` on, 7 block names live, rest) before P23 pilots and P21 pilot deck show to learners. The release notes must say the P17 flag state at each release.

## 6. Decisions needed (defaults taken, owner may change)

| Id | Decision | Default taken | Why |
|---|---|---|---|
| D1 | Who may approve a copilot plan? | **Changed in round 2 (default taken, owner may change): no self-approval anywhere.** The requester can never approve their own plan, AI-proposed or human; `advance()` keeps its refusal and matches P20-A5. Preferred: a second approver account holding `ai_agent.approve`. If the owner is the only superuser: step-up TOTP plus a one-time code to a second verified contact, after a 30-minute cooling delay, audited as the sole-owner path. `AgentPlan.proposed_by_ai` is still added, for audit only. (The earlier default let the requesting superuser approve AI plans with step-up MFA; that is withdrawn.) | A single owner cannot approve own plan today; the fix is a second person or a second factor with a delay, not self-approval |
| D2 | Where do v3 definitions live? | Extend `simulations.SimulationVersion` with nullable fields | One version concept, no second table |
| D3 | Real-time transport | Django Channels + `channels-redis` for live decks; SSE/poll fallback required either way | Order asks for Channels; Redis already present. Licence/version check at adoption in ADR |
| D4 | PDF handout library | `reportlab` (installed) | WeasyPrint adds system packages to the image |
| D5 | Three pilot lessons for P23 | Owner names the courses; default: one cloud/software, one marketing, one sales course from the 5 most-enrolled published courses (query in DB) | No course named in the order |
| D6 | Playtest run count | 200 seeds in CI, 1,000 in the pre-publish job | CI time |
| D7 | Denominator for the 30 percent migration gate | 156 guided templates (dynamic 9 handled separately); first 47 templates | Dynamic journeys are not scenarios |
| D8 | Hidden container course for deck cards | `Course.is_internal` flag | `Card.course` is required |
| D9 | Mesa, SimPy, inkjs, numpy | In-house first; add a dependency only after an ADR and licence check | Image size, order rule 10 |

## 7. Risks

1. **Largest unplanned item:** P25-A0 (DB-backed scenarios). Without it, migration cannot publish. Estimate 1 to 2 weeks of one agent.
2. **P25 content volume:** converting 156 templates with AI plus human review is the long pole. The 30 percent gate (47) needs about 47 reviewer approvals. The order's reviewer is "a human"; a named reviewer and review time per scenario are an owner input.
3. **Real-time in production:** a new ASGI service, nginx and systemd changes. Memory on the host is tight (known, other runs). Channels plus gunicorn on the same box needs a memory test before W4 deploy.
4. **P17 is not live.** P21 and P23 both build on a flag that is off and a block set that is half built. Risk of building on a moving base. Mitigation: P23-A2-T1 first, and pin each task to a P17 task id.
5. **Quality gate in warn mode.** `QUALITY_BAR_MODE` defaults to warn, so gate 11 would not block anything. Needs an explicit switch to enforce per course family, after exemplar calibration.
6. **MFA enforcement.** Turning `ADMIN_MFA_REQUIRED` on locks out any staff member without MFA enrolled; the owner must enrol first. Lockout risk for the owner account.
7. **Prompt injection through copilot reads** (imports, sources, emails). Mitigated by the fence + approvals, but each new read tool needs its own test.
8. **Two plan stores** (cache and DB) during transition can show different state. Retire the cache path in P26-A2-T1.
9. **Slug-based counts.** Seed command counts are not DB counts. The inventory job result replaces section 3.5 before any batch is planned.
10. **Migration number clashes** with P19, P20, P24 (all touch `programs`, `admin_ai`, `courses`). Coordinator numbers them; keep each task's migration in its own file.
11. **AI cost:** deck builder, richness judge, migration conversion and copilot all spend AI credits. No spend outside existing accounts (hard stop 5 in the owner standing approval). Budgets via P18 must be set before W3 runs.
12. **Not checked:** no test was run; frontend routes were checked by file listing, not by reading `App.tsx` route table; `Card.is_preview`, entitlement and catalogue queries were not grepped for `Course.objects` (needed for P21-A1-T2); phase content of each v1 template was not read.

## 8. File ownership (per REF_07; files each phase may edit)

Rule: a task edits only files its phase owns. A shared file has one owner; others send a task to the owner or add through the registry.

### P21 (decks, live)
Owns: new `backend/api/decks/**` (models, views, consumers, serializers, tests, migrations), `backend/services/deck_grammar.py`, `backend/services/deck_builder.py`, `frontend/src/features/decks/**`, `frontend/src/pages/Present*.tsx`, `Join*.tsx`, `AdminDecks*.tsx`, `deploy/systemd/eusam-asgi.service` (new), nginx WebSocket block in `deploy/nginx-eusam.conf`, `backend/config/asgi.py`, `docs/decisions/ADR-P21-*.md`.
Edits with permission (small, listed): `backend/services/card_public.py` (strip live keys, owner P02/P17), `backend/api/courses/models.py` (`Course.is_internal`, owner P01/P02), `backend/api/core/feature_registry.py` (owner P18).
Never edits: `programs/models.py` (P19), `scene_spec.py` block list except through the P23-A2-T1 registry.

### P23 (richness)
Owns: `docs/content/PATTERNS.md`, `docs/content/domain_packs.yaml`, `backend/services/card_patterns.py`, `backend/services/card_richness.py`, `frontend/src/components/cards/experience/blocks/**` (new blocks only, via the registry), `frontend/src/pages/AdminPatterns.tsx`, exemplar fixtures, `DESIGN.md` diagram section.
Edits with permission: `backend/services/quality_bar.py` (gate 11, owner P16), `backend/services/scene_spec.py` (registry refactor, owner P17), `backend/api/courses/models.py` (`CardExperience` fields, owner P17), `frontend/package.json` (new libs, one PR per batch with licence rows in `DEPENDENCIES.md`).

### P25 (simulations)
Owns: `backend/api/simulations/engine/kinds/**`, `engine/analysis/**` (extends balance/expert), `engine/adapters/**`, `simulations/experience/**`, `simulations/management/commands/simulation_inventory.py`, migration job code, `frontend/src/features/simplay/**`, `frontend/src/pages/SimulationPlayV2.tsx`, `AdminScenarios.tsx`, `docs/decisions/SIM-V3-MIGRATION-INVENTORY.md`, exemplar fixtures in `engine/fixtures/`.
Edits with permission: `simulations/models.py` and migrations (owner P04), `simulations/views_v2.py` (`SCENARIOS`, `load_spec`), `core/feature_registry.py`.
Never edits: v1 views, v1 seed commands, v1 models' existing columns. No deletes.

### P26 (copilot)
Owns: `backend/api/admin_ai/views.py` (chat view), `operator_policy.py`, `agent_plans.py`, `admin_ai/models.py` (`AgentPlan`, `AgentToolCall`, new recipe/policy/message models), `backend/services/agent_tools/**` (including new `tools/` modules, one per tool group), `backend/services/admin_ai_service.py`, `frontend/src/pages/AdminAI*.tsx` (new `AdminAIChat.tsx`), `backend/templates/admin/index.html` link.
Edits with permission: `users/staff_mfa.py` (owner P06; only to export a single step-up helper), `core/permission_catalogue.py` (owner P06; new permission codes), `views_ai_control.py` (owner P18; remove stub).
Never edits: the services each tool calls (course generation, bundles, promo, import, campaigns, simulations studio). Tools are thin wrappers that call them.

### Shared files with a single serial owner (coordinator numbers and merges)
`backend/api/courses/models.py` and its migrations, `backend/api/simulations/models.py` and migrations, `backend/api/admin_ai/models.py` and migrations, `backend/services/scene_spec.py`, `backend/services/quality_bar.py`, `backend/api/core/feature_registry.py`, `backend/api/core/permission_catalogue.py`, `frontend/src/App.tsx` (routes), `frontend/package.json`, `deploy/nginx-eusam.conf`, `docs/decisions/ALL-SLICES-PLAN.md`, `PROGRESS.md`. Two tasks in the same wave must not edit the same shared file in parallel; the coordinator sequences them.
