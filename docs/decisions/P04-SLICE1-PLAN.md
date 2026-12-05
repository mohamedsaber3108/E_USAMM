# P04 slice 1: audit, plan and ADR index

Phase: P04 Simulation Engine Core. Base: main a811d9a. Docs only. No code, no tests run.
Sources read: `docs/kiro-pack/01_GLOBAL_RULES.md`, `02_FINAL_DECISIONS.md` (S1-S13, section 4), `07_CONSISTENCY_AND_OWNERSHIP.md`, `P04_SIMULATION_ENGINE_CORE.md`, and the code named below.

## 1. Audit of PART A (verified against code)

| Task | Status | Evidence |
|---|---|---|
| A1 engine package `backend/api/simulations/engine/` | MISSING | Directory does not exist. `git grep engine_version` finds nothing. |
| A2 `SimulationDefinition` model, `engine_version`, `current_definition`, session pin | MISSING | `backend/api/simulations/models.py` has `SimulationTemplate`, `SimulationPhase`, `SimulationSession`, `SimulationResult`, `SimulationWorld`, `SimulationTask`, `SimulationVersion` (a content-update log, not a definition). No `engine_version`. Last migration is `0010_backfill_learning_objectives.py`. |
| A3 runtime API `/api/v1/sim/v2/...` | MISSING | `backend/api/simulations/urls.py` has only legacy routers (`templates`, `sessions`, `dynamic`, and others). No `sim/v2`. |
| A3 tick snapshots, checkpoints, rewind | MISSING | No snapshot model. `SimulationSession` has no `parent_session` or seed. |
| A3 seeded RNG | MISSING | No seed field on session or world. |
| A4 competency engine, evidence, Performance Profile | MISSING | No competency model. `SimulationResult` holds `strengths`, `weaknesses`, `decision_patterns` JSON written from an LLM debrief (`views.py` `generate_debrief` call near line 624). |
| A4 `LearningEvent` as evidence source | MISSING | Not on main. P03 owns it and has not landed. |
| A5 `SimCertificationRule`, simulation-verified certificate | MISSING | No `simulation_verified`, `cert.sim_verified` or `cert_fee` anywhere in `backend` or `frontend/src`. `courses.Certificate` requires a non-null `course` FK and has `unique_together (user, course)` (`backend/api/courses/models.py` near line 1349). `CertificateService.generate_certificate(user, course, enrollment)` is course-only (`backend/services/certificate_service.py`). |
| A5 entitlement `cert.sim_verified` | MISSING | P13B (entitlement engine) is not on main. |
| A6 classifier, NPC, narrator, rubric | PARTIAL | `backend/services/simulation_ai_service.py` has narrative, hint and evaluation calls. All of them let the LLM return state changes. No decision classifier, no knowledge-scoped NPC, no anchored rubric. |
| A7 balancing job | MISSING | `django-rq` is installed and used (`backend/config/settings/base.py` `RQ_QUEUES`), but no balance job exists. `management/commands/check_simulation_quality.py` and `quality_checker.py` check content shape only. |
| A8 legacy defect: fallback score 12 | REAL (open) | `views_dynamic.py` `submit_task` (about line 505-514) sets `score: 12` when the AI call raises. Guided mode `views.py` `decide` uses `max_phase_score // 2` on failure. Parse failure in `evaluate_task_response` uses `max_score // 2`. |
| A8 legacy defect: unbounded `kpi_changes` | REAL (open). See section 2. |
| A8 `adapters/legacy_v1.py` | MISSING | Not started. |
| A9 tests | MISSING for the engine. Legacy has `backend/api/simulations/tests.py` (ending selection only). No test covers `submit_task`, `advance_time` or `decide`. |

Dependencies seen: `django-rq` present. `pydantic` and `jsonschema` are in `backend/uv.lock`; whether they are direct dependencies is not verified. No `numpy`. The engine needs none of them (ADR-P04-001).

## 2. P00 finding: `kpi_changes` bound check (still open)

P00 report item 9 (`docs/audit/P00_CODE_ONLY_REPORT.md` line 60) said no bound check was seen and the apply code was not read. Now read. Result: **open, and wider than P00 stated.**

| Where | What is applied | Bound |
|---|---|---|
| `views_dynamic.py` `submit_task` (about line 531-534) | `world.kpi_values[kpi_id] += change` for each `kpi_changes` entry | None. No clamp to the KPI range. `change` is not checked to be a number, so a string makes `+=` raise a 500. Keys are limited to existing KPIs. |
| same, stakeholders (about line 538-543) | `trust_level += trust_change` | None. The prompt asks for -10..+10 but the code does not enforce it. Trust can leave 0-100. |
| same, score (about line 502) | `task.score = evaluation.get('score', 0)`; `session.current_score += task.score` | None. Not clamped to 0..`task.max_score`. A negative or huge score is stored. `current_score` has `MinValueValidator(0)`, but validators do not run on `save()`. |
| `views_dynamic.py` `advance_time` (about line 650) | `world.kpi_values.update(world_update.get('kpi_updates', {}))` | None. Any key and any value from the LLM is written. New keys are allowed. Values can be strings. |
| same | `market_state.update(...)`, `stakeholder_updates` `trust_delta` | None. |
| `views.py` `decide` (guided) | `session.current_score += evaluation['score']`; `resources_state[id] += change` | None. `resources_config` declares `min` and `max` per resource but they are never applied. |

Also: the parse-failure fallback and exception fallback give a mid score as if the learner did something. The learner gets points for nothing.

Fix for A8 (task T1 below) is small and additive, and must land before any v2 work.

## 3. Conflicts and traps

1. **Certificate model shape.** `Certificate.course` is non-null and `(user, course)` is unique. A simulation-verified certificate has no course, and a learner may earn several. Options in ADR-P04-008. Default taken: a new `SimulationCertificate` model, not a change to `Certificate`. Reason: additive, no change to the course flow. Owner may change.
2. **Entitlement engine is not built.** `cert.sim_verified` and `cert_fee` belong to P13B, which runs before P04 in the order but is not on main. Issuance in this slice is behind a stub that denies by default. No direct plan checks (rule PR3).
3. **`LearningEvent`, `ConceptMastery`, FSRS** are P02/P03. P04 evidence must not wait on them. Evidence reads the engine's own `SimulationEventLog` first. Emitting `LearningEvent` is a later adapter task.
4. **Name clash.** `SimulationVersion` already exists (content update log). The new model is `SimulationDefinition`; sessions pin `definition_version` (an integer), not a FK to `SimulationVersion`.
5. **Migration 0007 removed fields** (`is_locked`, `min_score_to_unlock`, `requires_completion`, `unlock_message`, `version_number`). Fine on its own, but it shows why new migrations must be add-only. Rule 1 of the global rules.
6. **Two score meanings.** `SimulationSession.current_score` is an integer sum. Engine v2 must not write to it except through a deterministic mapper, so leaderboards and XP code that read it stay valid.
7. **Mount point.** Pack says API prefix `/api/v1/sim/v2/`. Legacy simulation routes are mounted by `urls.py` of this app; the mount point in the root URL conf was not read. Confirm in T3.
8. **Frontend legacy routes** (must keep working): `/simulations`, `/simulations/history`, `/simulations/result/:sessionId`, `/simulations/:slug`, `/simulations/play/:slug`, `/simulations/dynamic/:sessionId`, `/admin/simulations/generate` (`frontend/src/App.tsx` lines 186-200). New UI is P05, not this slice.

## 4. Ordered tasks for slice 1

All tasks are small and additive. One branch and one PR each. Flag: `SIM_ENGINE_V2_ENABLED` (default off; read through the P18 feature switch map once it exists, until then a Django setting read from env). "Migration" = new migration file, add-only.

| # | Task | Files | Migration | Tests |
|---|---|---|---|---|
| T1 | Bound and validate legacy AI output (fix A8). Add `backend/api/simulations/sanitize.py`: `clamp_score(value, max)`, `apply_kpi_changes(kpis, changes, ranges)`, `apply_trust(value, delta)`. Use it in `views_dynamic.py` `submit_task` and `advance_time`, and in `views.py` `decide`. KPI range comes from `ProfessionProfile.kpis` (`min`/`max` when set, else a per-step cap of 25 percent of the current value); resources from `resources_config` min/max. Non-numbers are dropped and logged. Replace score 12 and `//2` fallbacks with `evaluation_pending: true`, score 0, task stays active, retry allowed. | `backend/api/simulations/sanitize.py` (new), `views_dynamic.py`, `views.py`, `backend/services/simulation_ai_service.py` (parse fallback only) | No | Unit: clamps, string input, unknown key, negative score. API: AI raises, task stays active and score is not changed. |
| T2 | Data model, add-only: `SimulationDefinition`, `SimulationTickSnapshot`, `SimulationEventLog`; fields `engine_version` (default 1) and `current_definition` (null) on `SimulationTemplate`; `engine_version`, `definition_version`, `seed`, `parent_session`, `branch_point_tick` (all nullable or defaulted) on `SimulationSession`. | `models.py`, `migrations/0011_*.py`, `admin.py` (read-only registration) | Yes, add-only | Migration applies and reverses on a copy; existing sessions load; legacy tests still pass. |
| T3 | Engine core with no I/O: `engine/core/{state,clock,rng,expr,runner}.py`, schema check by hand-written validator. `expr.py` is a whitelisted AST walker (ADR-P04-001). Seeded RNG streams via `random.Random` with derived seeds (ADR-P04-001). | `backend/api/simulations/engine/core/*`, `engine/schema/definition_v2.py` | No | expr rejects attributes, calls, names not whitelisted; same seed and actions give identical states; 1,000 random action sequences give no NaN or inf. |
| T4 | First kind: `stocks_flows` (stocks, flows, delay1, lookup tables, clamps) and one seeded reference definition `marketing_budget_v2` as a fixture JSON. Events engine with state triggers, probability, scripted anchors (S5). | `engine/kinds/stocks_flows.py`, `engine/events/engine.py`, `engine/fixtures/marketing_budget_v2.json` | No | Equation fixtures; trigger and anchor tests; deterministic replay of 30 ticks. |
| T5 | Actions and runtime API behind the flag: `POST sim/v2/sessions`, `GET state`, `POST actions`, `POST advance`, `POST finish`. Idempotency by client action id. Rate limit and permission class. Flag off returns 404. | `engine/actions/levers.py`, `engine/actions/decisions.py`, `backend/api/simulations/views_v2.py`, `urls_v2.py`, mount in the app `urls.py` | No | Every endpoint: auth, owner-only, flag off, idempotent repeat, replay equality. Legacy URL tests unchanged. |
| T6 | AI skin, narrative only: `engine/ai/narrator.py` with template fallback; `classifier.py` with schema-checked output and confidence threshold; no AI output touches state. Inputs from learners are passed as data. | `engine/ai/narrator.py`, `engine/ai/classifier.py`; reuse `simulation_ai_service._call_model` | No | AI mocked to fail: numbers identical, template narrative used. Classifier unknown id is rejected. |
| T7 | Competency engine v1: competency list constants, 4 evidence rules (`used_data_before_decision`, `strategy_shift_after_shock`, `budget_burn_health`, `early_detection`), Beta update, `SimulationAssessment` and `CompetencyEvidence` models. | `engine/assessment/*`, `models.py`, `migrations/0012_*.py` | Yes, add-only | Rules on fixture event logs; scoring is monotone; profile lists evidence with tick numbers. |
| T8 | Certification rule model and evaluator only: `SimCertificationRule`, `SimulationCertificate` (ADR-P04-008), evaluator needs at least 3 distinct scenarios, minimum difficulty, no critical flag. Issuance calls an entitlement check that is a deny-by-default stub until P13B lands. No PDF in this slice. | `engine/assessment/certification.py`, `models.py`, `migrations/0013_*.py` | Yes, add-only | One easy run never passes; 2 scenarios fail; 3 scenarios at level pass; same scenario three times counts once; no entitlement means no issue. |
| T9 | Balance job (rq): 500 seeded rollouts with random, greedy, passive policies; expert policy from definition. Publish gate stored on the definition. | `engine/analysis/balance.py`, `backend/tasks/sim_balance_tasks.py` | No | Passive policy cannot win on the reference definition; report stored; job failure leaves the definition in draft. |
| T10 | Legacy adapter proof on 3 guided templates: read-only conversion to a v2 narrative layer. Legacy sessions are not touched. | `engine/adapters/legacy_v1.py` | No | Conversion of 3 seeded templates; legacy `start` and `decide` still pass. |

Order: T1 first (stand-alone fix, ships on its own). Then T2, T3, T4, T5. T6 to T10 follow. T7 and T8 can be built in parallel with T6 by a second helper. Stop after T5 if P13B is not ready and the owner wants a demo: T1 to T5 give a working deterministic simulation behind the flag.

Not in slice 1: `queue_ops`, `population`, `stakeholders`, `investigation`, `workspace` kinds; forecast, consult, rewind endpoints; debrief (P05); advisors; AI rival; frontend (P05).

## 5. What will not change

- Legacy templates, sessions, worlds and tasks keep their tables, URLs and pages. `engine_version` defaults to 1; every existing row is treated as v1.
- Legacy `submit_task`, `advance_time` and `decide` keep their request and response shapes. T1 adds `evaluation_pending` and `ai_estimated` keys only.
- `courses.Certificate` and `CertificateService` are not edited.
- `SimulationSession.current_score` keeps its meaning for v1.
- No deletion of models, fields or routes. No change to the 22 audit scripts or seed commands.

## 6. Owner inputs needed

1. Certificate model: new `SimulationCertificate` (default taken, owner may change) or extend `Certificate` with a nullable course. See ADR-P04-008.
2. First reference scenario domain. Default taken: marketing budget (pairs with the marketing pilot course, decision D12). Owner may change.
3. Pass levels for certification (minimum competency estimate, minimum difficulty). Default taken: estimate 0.7 on each required competency, difficulty `standard`. Owner may change.
4. Certificate price and validity period (P13A/B). Not invented here.
5. Confirm that `kpi_changes` clamping in T1 may start now, as a bug fix, ahead of the rest of P04.

## 7. Risks

- T1 changes live scoring behavior for dynamic sessions: scores that used to be unbounded become bounded. Rollback: revert the PR; no data change.
- T2 to T8 migrations are add-only. Back up the database before deploy (standing rule).
- Per-step cap in T1 when a KPI has no declared range may be too tight for some profiles. Check against `ProfessionProfile.kpis` rows in the live database before merge; not checked here.
- Not checked: the root URL mount for the simulations app, `ProfessionProfile.kpis` real contents, `views_risk_mitigation.py`, `views_admin.py`, the rest of `simulation_ai_service.py`, frontend player code.

## 8. ADRs (PART B)

| ADR | Topic | Decision in one line |
|---|---|---|
| `ADR-P04-001-expression-language-and-rng.md` | Item 4 | Own whitelisted AST evaluator and `random.Random`; linter and author spec in later slice. |
| `ADR-P04-002-pysd-import-only.md` | Item 1 | PySD: import-only, deferred, not a runtime dependency. |
| `ADR-P04-003-simpy-deferred.md` | Item 2 | Internal scheduler first; SimPy only if the 1,000 tick benchmark fails. |
| `ADR-P04-004-mesa-deferred.md` | Item 3 | Not now; segments in `population` first. |
| `ADR-P04-005-snapshot-storage.md` | Item 5 | Snapshot every tick for now, compressed JSON; revisit with measured size. |
| `ADR-P04-006-ai-rival-policy.md` | Item 6 | Rule-based rival policy in the definition; no LLM. |
| `ADR-P04-007-competency-to-mastery-no-double-count.md` | Item 7 | One-way, weighted, capped feed with source tags. |
| `ADR-P04-008-simulation-certificate-model.md` | A5 conflict | New `SimulationCertificate` model. |
