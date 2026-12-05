# P05 Slice 1 Plan: Simulation Experience, Domain Packs, Simulation Gamification, Studio, Certificates

Base: main 6ac52b4. Branch: eusam/docs-p05-plan. Docs only: no code, tests or migrations were changed.

Method: read `docs/kiro-pack/P05_SIMULATION_EXPERIENCE_AND_PACKS.md`, `01_GLOBAL_RULES.md`, `02_FINAL_DECISIONS.md` (S3, S9, S11, S13, D7, D11, PE1) and `07_CONSISTENCY_AND_OWNERSHIP.md`. Checked real code. Status docs were not trusted. Nothing was run: no tests, no Postgres, no browser, no network.

Code read:
- main: `backend/api/simulations/{models,urls}.py`, grep of `views.py` and `views_dynamic.py`, `backend/api/gamification/models.py` (class list), `backend/api/courses/models.py` (`CertificateTemplate`, grep), `frontend/src/App.tsx` routes, `frontend/package.json`, the file list of `frontend/src/pages` and `frontend/src/components/simulation`.
- Unmerged P04 branches, read with `git show`: `origin/eusam/feat-p04-t5-runtime-api` (`views_v2.py`, `urls_v2.py`, `engine/fixtures/marketing_budget_v2.json`, migrations 0011 and 0012, grep of `engine/`) and `origin/eusam/feat-p04-t7-competency` (`engine/assessment/{competencies,scoring}.py`, function list of `rules.py`).
- Docs: `docs/decisions/P04-SLICE1-PLAN.md`, `docs/decisions/P07-SLICE1-PLAN.md` (shape).

Dependencies on PRs: the task named PRs 156, 158 and 170 as the P04 PRs P05 needs. No network was available, so their titles and merge state were not read. The P04 code was read from the two branches above. This plan assumes 156 = engine core and runtime API (T5 branch), 158 = competency engine (T7 branch), 170 = the PR that completes the engine pieces P05 needs. **OWNER/LEAD: check this mapping.** Every P05 task below that uses engine code is blocked until those three are on main.

## 1. Facts that change the plan (code against pack)

| # | Pack says | Code says | Effect |
|---|---|---|---|
| 1 | Route `/simulations/:slug/play` for `engine_version=2` | `/simulations/play/:slug` is the legacy guided player and `/simulations/:slug` is the detail page (`App.tsx` lines 186-191). `/simulations/:slug/play` does not exist. React Router ranks `/simulations/:slug` and `/simulations/:slug/play` differently, so no clash, but `FULL_SCREEN_ROUTES` (line 244) matches by prefix `'/simulations/play'` and `'/simulations/dynamic'`, so the new route probably would not be full screen (how the list is matched was not read). | New route is added; `FULL_SCREEN_ROUTES` needs a matching rule (T4). |
| 2 | Engine on main | `backend/api/simulations/engine/` does not exist on main. It exists only on the T5 and T7 branches. `SimulationSession` on main has no `engine_version`, `seed`, `parent_session`. | P05 cannot start code before PRs 156, 158, 170 merge. This slice is plan only. |
| 3 | Runtime API at `/api/v1/sim/v2/` (P04 plan) | The T5 branch mounts it at `simulations/sim/v2/` (comment in `urls_v2.py`): `sessions/`, `sessions/<id>/`, `.../actions/`, `.../advance/`, `.../finish/`. Flag off gives 404. | Frontend uses the real mount. Full path depends on the root URL conf (not read). |
| 4 | Six stages incl. What-if, Rewind, Debrief; advisors; inbox; free-text action | The T5 API has no forecast, consult, rewind, branch, debrief, inbox or free-text endpoints. Actions are levers only (`{id: {var, min, max}}`). `SCENARIOS = {'marketing_budget_v2'}` is a hard allow-list of one fixture. The state response is `session_id, scenario, status, tick, ticks_total, state, events, pending`. | Inbox maps to `events`. Advisors, forecast, rewind, debrief are new work (T6 to T11). Scenario list needs a data source before more than one scenario can play (T1). |
| 5 | Decision cards with cost/time, NPCs, objectives, difficulty profiles, rubrics, briefing | The v2 definition schema has `vars, equations, noise, actions` and `sections` (`lookups, delays, flows, clamps, events`). A grep of `engine/` finds no difficulty, NPC, rubric or objective keys. | Briefing and difficulty cannot come from the engine yet. Slice 1 adds an additive `presentation` block next to the definition, not inside the engine schema (ADR-P05-001). |
| 6 | Debrief: effects from `attribution.py`, expert policy on same seed, Performance Profile radar | No `attribution.py` and no expert policy on either branch. The T7 branch has pure functions only: 4 competencies (`data_driven_decisions`, `adaptability`, `financial_management`, `risk_awareness`), Beta(1,1) update, 4 rules. `SHOCK_EVENTS` is a fixed set of two ids. No model stores evidence and no endpoint serves a profile (the P04 plan said T7 adds `SimulationAssessment` and `CompetencyEvidence`; the branch file list shows no model change). | Debrief v1 uses what exists: decision log, event log, snapshots, evidence from the rules. Expert comparison and indirect effects wait for P04 (ADR-P05-003). |
| 7 | Snapshots every N ticks, rewind creates a new attempt | `SimulationTickSnapshot` (migration 0012) stores one snapshot per tick, `state` compressed binary, unique (session, tick). State can also be rebuilt by replay from seed and decision log (`decisions.rebuild`). The session has no `parent_session` or `branch_point_tick`. | Rewind is feasible without new engine work. Needs a way to link the new attempt to the old (ADR-P05-002). |
| 8 | Certificate: extend `CertificateTemplate` with `kind=simulation_verified` | `CertificateTemplate` has no `kind` field (grep for "kind" in `courses/models.py` finds nothing). It has `show_qr_code`. `Certificate.course` is non-null and unique with user (P04 plan, verified there). P04 plan chose a new `SimulationCertificate` model by default. | Layout is a template concern, issuance is a P04 concern. P05 adds only a rendering path (ADR-P05-006). |
| 9 | Fair leaderboard by seed, difficulty, definition version | Gamification models on main: `Badge, UserBadge, XPTransaction, Challenge, UserChallenge, GlobalChallenge, ChallengeParticipant, DailyStreak, WeeklyGoal`. A grep for "seed" and "difficulty" in `gamification/models.py` and `views.py` finds nothing. `GlobalChallenge` and `Challenge` have a `daily` type. | No keys exist to group a leaderboard by seed and difficulty. New model needed. P03 rules engine is not on main, so XP and badges stay behind an adapter (ADR-P05-005). |
| 10 | Limits through P13B `sim.*` and `consume()` | P13B is not on main. No `consume` or `requires_feature` exists for simulations. | One seam `sim_access.py` that allows only tutorial scenarios and the daily challenge until P13B lands. Default deny for others (rule PR3: no direct plan checks). |
| 11 | Studio at `/admin/simulations` | Only `/admin/simulations/generate` exists (`AdminSimulationGenerator.tsx`, 697 lines). It generates legacy templates. Not read in depth. | Studio is a new route family. The generator stays. |
| 12 | Workspace tab with Monaco, Sandpack, Pyodide, Excalidraw | `frontend/package.json` has `@monaco-editor/react`, `@xyflow/react`, `recharts`, `framer-motion`, `i18next`, `vitest`. Sandpack, Pyodide and Excalidraw are not listed. | Packs 7 and 8 (incident, data analysis) need new dependencies. Not in slice 1. Needs `DEPENDENCIES.md` entries first (global rule 8). |
| 13 | Incident Response pack is in the Gate | It needs `investigation` and `workspace` kinds. P04 slice 1 explicitly leaves those kinds out. | The Gate is not reachable in slice 1. Marketing pack only. Incident pack is slice 3 and depends on a P04 slice 2. |
| 14 | Free tier has tutorial + Daily Challenge | There is no scenario marked as tutorial and no daily selector. | Needs a flag on the presentation block and a seeded daily pick (T12). |

## 2. PART A classification

| Task | Status | Evidence |
|---|---|---|
| A1 Universal shell, route `/simulations/:slug/play` | MISSING | No such route. Legacy players: `SimulationPlayer.tsx` (220 lines), `DynamicSimulationPlayer.tsx` (515 lines). Legacy components in `components/simulation/` (`DashboardInterface`, `NarrativeInterface`, `WorkspaceInterface`, `HUD` and others) are tied to legacy shapes. Not read in depth. |
| A1 Stage 1 Briefing, seed shown | MISSING | Seed exists only on the T5 branch (`SimulationSession.seed`). No briefing data. |
| A1 Stage 2 Planning, rubric-graded plan | MISSING | No rubric engine (P04 T6 not built). |
| A1 Stage 3 KPI dashboard (Recharts) | PARTIAL | Recharts installed. State and per-tick snapshots exist on the branch; no endpoint returns a KPI series, only the current `state`. |
| A1 Stage 3 Inbox | PARTIAL | `events` list is returned by the T5 state endpoint. No NPC messages, no read state. |
| A1 Stage 3 Action panel: levers | PARTIAL | `ActionView` accepts `{action_id, action, value}` with bounds, idempotent by `action_id`. Scenario has one lever (`set_spend`). No decision cards, no free-text. |
| A1 Stage 3 Advisors | MISSING | No advisor model or endpoint. P04 T6 AI skin not built. |
| A1 Stage 3 Workspace tab | MISSING | Legacy `WorkspaceInterface.tsx` exists; v2 has no `workspace` kind. |
| A1 Stage 3 Time control | PARTIAL | `AdvanceView` takes `ticks` 1 to `MAX_TICKS`. No pause concept, no timer. |
| A1 Stage 4 What-if lab | MISSING | No forecast endpoint. Engine is deterministic from seed, so a rollout from a snapshot is possible. |
| A1 Stage 5 Rewind and branch | MISSING | Snapshots exist; no rewind endpoint, no `parent_session`. |
| A1 Stage 6 Debrief | PARTIAL (legacy only) | Legacy `generate_debrief` and `generate_comprehensive_debrief` are LLM-written text saved in `SimulationResult` (`views.py` line 624, `views_dynamic.py` line 801). Not evidence-based. No v2 debrief. |
| A1 Debrief chat grounded on the session log | MISSING | Not found. |
| A1 Accessibility, RTL, mobile tabs | MISSING for v2 | No v2 UI exists. |
| A2 Pack 1 Marketing (3 scenarios) | PARTIAL | One reference scenario `marketing_budget_v2` on the T5 branch (30 ticks, 1 lever, 3 events). Legacy marketing templates exist (`seed_marketing_*` commands). Not a pack: no EN/AR definitions, no rubric, no expert policy, no balancing report. |
| A2 Packs 2 to 9 | MISSING | Legacy seeds exist for other domains (business strategy, freelancing, data analysis, cybersecurity and more) but as v1 templates. |
| A2b Access and limits | MISSING | See fact 10. |
| A3 Sim gamification (15 items) | MISSING | See section 3 item 5. Only generic challenges, streaks and badges exist. |
| A4 Studio list, editor, linter, AI generation, playtest, versioning, analytics | MISSING | Only the legacy generator page. `SimulationVersion` on main is a content update log, not a definition version (P04 plan). |
| A5 Simulation-verified certificate layout | MISSING | See fact 8. |
| Gate | Not met | Needs P04 slices 1 and 2, P13B, P03. |

## 3. Pack versus code conflicts and the rule taken

1. **Where the definition comes from.** The pack and decision S3 say definitions live in the database with a version. The T5 branch reads a fixture by allow-list and creates a hidden `SimulationTemplate` (`slug='v2-...'`, `is_active=False`). Rule taken: P05 does not build the definition store. P04 owns the engine; the Studio (later slice) writes definitions through a P04 service. In slice 1, P05 reads scenarios through one function `list_v2_scenarios()` that today returns the fixture ids, so the UI does not hard-code names (T1).
2. **Presentation data.** Briefing text, advisor profiles, difficulty labels, tutorial flag and expert notes are not engine concerns. Rule taken: a separate `ScenarioPresentation` record (EN/AR) keyed by scenario id, additive, so the engine schema stays P04's (ADR-P05-001).
3. **No second state source.** The UI must never compute KPI values. All numbers come from the T5 state or a new read endpoint built on snapshots. Rule 4 of global rules: AI does not change state.
4. **Advisors are AI skin, not engine.** They read state and the log and return advice. They cannot call lever endpoints. Consulting cost is charged by a deterministic rule (time or budget lever in the definition), not by the AI (ADR-P05-002).
5. **Gamification is on top of P03, not beside it.** P03 is not on main. Rule taken: P05 writes one event shape `sim.run.completed` through an adapter. Until P03 lands, the adapter writes nothing and logs. XP rule D7: XP from decision quality evidence, never for clicking. No XP in slice 1 (ADR-P05-005).
6. **Leaderboard.** Decision D11: compare only same scenario seed, same difficulty, same definition version. New model `SimulationRunRank` with those three as a unique group key. The rank value is the Performance Profile composite, not a raw KPI.
7. **Certificates.** P04 owns issuance (`SimulationCertificate`, at least 3 distinct scenarios). P05 only renders it (ADR-P05-006). Practice never awards a simulation certificate (07 addendum).
8. **Practice and simulations stay apart.** P14 reads competency gaps and never writes simulation state (07 addendum). The debrief "recommended cards and lessons" reads P14 and P02 data only through read-only calls, and shows nothing if they are absent.
9. **Legacy routes.** `/simulations`, `/simulations/history`, `/simulations/result/:sessionId`, `/simulations/:slug`, `/simulations/play/:slug`, `/simulations/dynamic/:sessionId`, `/admin/simulations/generate` stay as they are. The simulation list page links to the v2 route only for templates with `engine_version=2`, only when the flag is on.
10. **Flag.** `SIM_ENGINE_V2_ENABLED` (from P04) gates the API. P05 adds `SIM_EXPERIENCE_V2_ENABLED` for the frontend routes, default off, read through the P06 feature flag service when it is present (P06 `feature-flags` merged as PR 100). It is a Django setting from env until wired.
11. **Ownership (07).** P05 owns simulation UX, packs, studio and simulation gamification. P05 does not own the engine, competency rules or certificate rules (P04), limits (P13B), XP rules (P03), the admin shell (P06). New P05 admin pages are routes in the P06 shell, not a new framework.

## 4. Ordered small tasks (all additive, behind flags)

Each task is one branch and one PR, at most 1 day. "Dep" names what must be on main first. "Migration: yes (number from the Lead)" means a new add-only migration whose number the Lead assigns. Layers: M = model and migration, A = API, F = frontend, D = admin, T = tests and content.

| # | Layer | Task | Files | Migration | Tests | Dep |
|---|---|---|---|---|---|---|
| T1 | A | Scenario list seam: `list_v2_scenarios()` returns id, title, ticks from the allow-list; `GET sim/v2/scenarios/` behind the P04 flag. Presentation falls back to the definition title. | new `backend/api/simulations/experience/scenarios.py`; edit `views_v2.py`, `urls_v2.py` | no | flag off 404; auth; list equals allow-list; no path from request | PR 156 |
| T2 | M | `ScenarioPresentation` (scenario id, locale, briefing JSON: role, context, objectives, constraints, success criteria, tools; `is_tutorial`; `difficulty_labels`; `status` draft/published) and `AdvisorProfile` (scenario id, key, name EN/AR, viewpoint, limits, `consult_cost` JSON). Admin read-only registration. | `models.py` (or new `models_experience.py` imported by `models.py`), `admin.py` | yes (number from the Lead) | migration up/down on a copy; unique (scenario, locale); draft never served to learners | T1 |
| T3 | A | Briefing read API: `GET sim/v2/scenarios/<id>/briefing/` returns published presentation in the request language, with the seed preview rule (seed shown only for a started session). | `experience/briefing.py`, `views_v2.py`, `urls_v2.py` | no | draft hidden; EN/AR fallback; unknown scenario 404 | T2 |
| T4 | F | Shell route `/simulations/:slug/play` (lazy `SimulationPlayV2.tsx`), stage state machine in XState (briefing, planning, operate, debrief), full-screen rule, redirect to detail if flag off. Briefing screen only. `en.json` and `ar.json`. | new `frontend/src/pages/SimulationPlayV2.tsx`, `frontend/src/features/simplay/machine.ts`, `BriefingStage.tsx`; edit `App.tsx` (route and `FULL_SCREEN_ROUTES`), i18n files | no | vitest: machine transitions, no illegal jump to debrief; RTL render; legacy routes still resolve | T3 |
| T5 | A | Series read endpoint: `GET sim/v2/sessions/<id>/series/` returns per-tick values for chosen vars from `SimulationTickSnapshot` (paginated, capped at `MAX_TICKS`, owner only). | `experience/series.py`, `views_v2.py`, `urls_v2.py` | no | owner-only; other user 404; N+1 count; values equal replay | PR 156 |
| T6 | F | Operate stage: KPI charts (Recharts, numbers LTR), lever panel (sliders with bounds from the definition), advance 1 / 7 ticks, events as inbox list. Keyboard navigable, reduced motion, mobile tabs. | `OperateStage.tsx`, `KpiChart.tsx`, `LeverPanel.tsx`, `EventInbox.tsx`; i18n | no | vitest: idempotent action id on retry, slider bounds, chart renders with data, RTL snapshot, axe check on the stage | T4, T5 |
| T7 | A | Advisor consult API: `POST sim/v2/sessions/<id>/consult/` {advisor}. Deterministic cost charged through a lever or time tick from the profile; AI text is optional skin with template fallback; limits through `sim_access.consume()` seam. Advice is stored in the session log (no state change from AI). | `experience/advisors.py`, `experience/sim_access.py`, `views_v2.py`, `urls_v2.py` | no | AI mocked to fail returns template advice; cost charged once per consult id; consult never changes lever values; limit seam denies by default | T2, T5, ADR-P05-002 |
| T8 | F+D | Advisors panel and a read-only advisor list in the admin page. Learner sees viewpoint and limits; consult shows cost first. | `AdvisorsPanel.tsx`; admin: `AdminSimulationPresentation.tsx` (list only) | no | vitest: cost shown before confirm; disabled when limit denies; admin list renders | T7 |
| T9 | A+M | What-if forecast: `POST sim/v2/sessions/<id>/forecast/` runs up to 3 plans as seeded rollouts from the current snapshot, N runs each (cap), returns median and band per var. Computed in the request for small N; rq job later. Credits counted per session. | `experience/forecast.py`; `ForecastUse` model (session, count) | yes (number from the Lead) | same input gives same output; cap on plans and N; does not write the decision log; state unchanged after forecast | PR 156, T5 |
| T10 | A+M | Rewind and branch: `POST sim/v2/sessions/<id>/rewind/` {tick} creates a new session with `parent_session` and `branch_point_tick`, decision log cut at the tick, same seed. Old session stays readable. Attempts list endpoint. | `experience/rewind.py`; add nullable `parent_session`, `branch_point_tick` on `SimulationSession` | yes (number from the Lead) | state at the branch equals the old state at that tick; old session not changed; max branches per session; other user 404 | PR 156, ADR-P05-002 |
| T11 | A | Debrief v1 read API: `GET sim/v2/sessions/<id>/debrief/` (finished sessions only): decision timeline, events with ticks, KPI start/end, evidence list from the T7 rules with tick numbers, competency means. No LLM text. Missing parts are returned as `available: false`, not invented. | `experience/debrief.py`, `views_v2.py`, `urls_v2.py` | no | not finished gives 409; every evidence row has a tick; no expert block when no expert policy; owner only | PR 158, PR 170, ADR-P05-003 |
| T12 | F | Debrief stage: decision timeline, evidence list, competency bars (radar after 4 or more competencies with evidence), attempt comparison chart, reflection box (saved text, not graded yet). | `DebriefStage.tsx`, `DecisionTimeline.tsx`, `ProfileChart.tsx`; i18n | no | vitest: renders unavailable blocks with a plain message; RTL; no reward shown before debrief opened | T11, T6 |
| T13 | A+M | Debrief chat, grounded: `POST sim/v2/sessions/<id>/debrief/chat/`. Context is the decision log, events and evidence only. Answers must cite ticks; reply without a cited tick is dropped and a template is returned. Rate limited, stored in `DebriefMessage`. | `experience/debrief_chat.py`; `DebriefMessage` model | yes (number from the Lead) | no cited tick falls back; prompt-injection text in the learner input is passed as data; rate limit; owner only; AI failure gives template | T11, ADR-P05-003 |
| T14 | M+A | Run ranking and Daily Challenge: `SimulationRunRank` (user, scenario, seed, difficulty, definition_version, composite, run) unique per (user, scenario, seed, difficulty, version); `DailyChallenge` (date, scenario, seed, difficulty) picked by a management command from the tutorial/short pool. `GET sim/v2/daily/`, `GET sim/v2/leaderboard/?scenario&seed&difficulty` shows ±5 neighbours and opt-out. | `experience/ranking.py`, `experience/daily.py`, management command `pick_daily_challenge` | yes (number from the Lead) | different seed never in same board; opt-out hidden; two runs same day keep the best; same seed for everyone | PR 158, T11, D11 |
| T15 | F+D | Daily Challenge card on the simulations list and a leaderboard view in the play shell; admin page to see and override the pick (audit row on override). | `DailyChallengeCard.tsx`, `SimLeaderboard.tsx`; admin: `AdminSimulationDaily.tsx` | no | vitest; override writes an audit row (API test) | T14 |
| T16 | T | Marketing pack content part 1: presentation (EN/AR), advisors, tutorial flag for `marketing_budget_v2`, loaded by a management command from JSON, draft until reviewed. Content stays draft; owner approval needed to publish. | `experience/content/marketing_budget_v2.json`, command `load_sim_presentation` | no | command idempotent; EN/AR keys equal; validator rejects missing locale | T2 |
| T17 | T | Certificate view for simulation-verified: public verify page reads `SimulationCertificate` (privacy-safe: no email, no raw log), and a layout choice by a new template field. | edit `CertificateVerify.tsx` or new `SimCertificateVerify.tsx`; add nullable `layout_kind` on `CertificateTemplate` | yes (number from the Lead) | verify page shows no PII; unknown code 404; course certificates unchanged | P04 T8 (`SimulationCertificate`), ADR-P05-006 |

Order: T1, T2, T3, T4 first (one path from list to briefing). T5, T6 give a playable operate stage. T7, T8 and T9, T10 are parallel pairs for two helpers. T11, T12 (debrief) next. T13 to T15 after. T16 can run beside T4. T17 waits for P04 T8.

Slice 2 and later (named, not planned in detail): Packs 1 (scenarios 2 and 3), 2 to 6 (stocks/flows plus `population`, `stakeholders`, `queue_ops` kinds, need P04 slice 2), Pack 7 and 8 (need `investigation` and `workspace` kinds and the Sandpack and Pyodide dependency ADR), weekly challenge and tournaments, skill trees and career paths (need P01 and P13B data), team missions (ADR-P05-008), Studio editor, linter, playtest, diff view, analytics, AI generation (ADR-P05-007), expert-policy comparison in the debrief (needs P04 T9), indirect effects (needs `attribution.py`).

ADRs (same folder): ADR-P05-001 presentation data and scenario source, 002 advisors, what-if and rewind, 003 debrief and debrief chat, 004 packs and balancing, 005 gamification, daily challenge and fair ranking, 006 simulation certificate layout and verification, 007 Studio and AI generation, 008 PART B items.

## 5. What will not change

- Legacy simulations: tables, URLs, pages and components stay. `engine_version` defaults to 1 and every old row is v1. No legacy player is edited except `App.tsx` (new route and the full-screen list).
- `SimulationSession.current_score` keeps its meaning for v1. v2 does not write it.
- P04 engine code, schema and competency rules are not edited by P05 tasks. If a task needs a change there, it goes to a P04 PR.
- `courses.Certificate`, `CertificateService` and existing certificates: not edited. Only a nullable `layout_kind` is added to the template (T17).
- Existing gamification models, XP rows, badges, `Challenge` and `GlobalChallenge` are not changed. No XP or badge is written in slice 1.
- No deletion of models, fields, routes or seed commands.
- AI content stays draft. AI never changes state, score, money or permissions. No AI output is published without a human.
- No deploy, no flag turned on, no payment change. No secret values in any file.

## 6. Owner inputs

| # | Input | Status |
|---|---|---|
| 1 | Marketing pack: scenarios 2 and 3 and their learning goals | Open. Default taken: three scenarios that stress budget split, pricing, and a competitor shock; owner may change. |
| 2 | Names, roles and wording of the advisors (EN/AR) and the scenario briefing text | Open. Drafts are written as drafts and stay unpublished until the owner approves. |
| 3 | Difficulty levels: names and what each changes (noise, shock timing, budget) | Open. Default taken: easy, standard, hard, expert as in the pack; engine support is P04. |
| 4 | Forecast and consult limits per plan (`sim.forecast`, `sim.consult`, rewinds, debrief chat) | Open, belongs to P13B/P13A. Not invented here. The seam denies by default except tutorials and the daily challenge. |
| 5 | Leaderboard privacy: default opt-in or opt-out, display name rule | Open. Default taken: hidden until the learner opts in (safer for minors and learners). Owner may change. |
| 6 | Daily Challenge hour and time zone (UTC or Africa/Cairo) | Open. Default taken: Africa/Cairo day boundary. Owner may change. |
| 7 | Certificate wording, fee and validity for the simulation-verified certificate | Open. Legal text is a hard stop for the agent; not written here. Price is P13A/B. |
| 8 | New dependencies for packs 7 and 8 (Sandpack, Pyodide, Excalidraw) and `inkjs` | Open. Needs the `DEPENDENCIES.md` record and a licence check; not added here. |
| 9 | Confirm the mapping of PRs 156, 158, 170 | Needed from the Lead (see top). |

## 7. Not checked

Tests, migrations, Postgres, browser, the root URL mount for the simulations app (so the full API path is unknown), `views_admin.py`, `views_risk_mitigation.py`, legacy components in `frontend/src/components/simulation/` (read by name only), `AdminSimulationGenerator.tsx` internals, `SimulationPlayer.tsx` and `DynamicSimulationPlayer.tsx` internals, `services/simulation_ai_service.py`, the whole `engine/` code (read by grep and the files named above), `rules.py` bodies, gamification views and leaderboard code, `CertificateTemplate` after line 1235, PRs 156, 158 and 170 on GitHub (no network), P03, P13B, P01 code (not on main). Sandpack, Pyodide and Excalidraw were searched in `frontend/package.json` only, not in lock files.

Risks:
- T9, T10, T13, T14, T17 add migrations; each needs an up/down/up check on Postgres and a backup before deploy.
- The branches 156/158/170 may change the API shape before merge; T1, T5, T7, T9, T10, T11 must be re-read against main after they land.
- Forecast and rewind cost CPU: both need caps (plans, runs, branches) and a rate limit. Rollout speed is not measured.
- Debrief chat is an LLM surface: it must be limited to logged facts and cited ticks.
