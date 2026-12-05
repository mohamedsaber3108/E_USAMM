# P04 — Simulation Engine v2 (Core): Deterministic World + Competency & Performance Engine

Send with `01_GLOBAL_RULES.md` + `02_FINAL_DECISIONS.md` (section 2). Requires P01 (concepts/objectives) only.

## Why this phase exists
Current state (verified in code): `views_dynamic.py` asks the LLM to evaluate a task and returns `kpi_changes` and `stakeholder_reactions` that are added directly to `world.kpi_values`; when the AI fails, a fixed score of 12 and generic text are used. `advance_time` asks the LLM to invent new KPI values. Result: numbers are not caused by decisions, runs are not reproducible, leaderboards are unfair, grading is not explainable. Guided mode is static branching.

Target: **a domain-agnostic, deterministic, seeded simulation engine** whose numbers are computed by rules, with AI used for narrative, NPC voice, free-text classification and rubric grading only. It must serve EVERY course domain (business, marketing, finance, sales, product, project management, operations, HR, data, software, engineering, health administration…), not one marketing case.

## PART A — EXECUTE

### A1. Package layout
`backend/api/simulations/engine/`
```
schema/            # JSON Schema for SimulationDefinition v2 (+ pydantic models)
core/
  state.py         # WorldState: typed variables, snapshot/restore, diff
  clock.py         # tick unit (hour/day/week), calendar
  rng.py           # seeded RNG streams (events, noise, npc) -> reproducible
  expr.py          # SAFE expression evaluator (whitelisted AST: + - * / ** min max clamp if lookup sigmoid log exp; NO eval)
  runner.py        # step(state, actions) -> (state', events, observations)
  bus.py           # shared state bus for composed kinds
kinds/
  stocks_flows.py  # system dynamics: stocks, flows, auxiliaries, delays, saturation, diminishing returns
  queue_ops.py     # discrete-event: arrivals, servers, queues, SLAs, backlog
  population.py    # segments with adoption/churn/word-of-mouth (Bass-like), elasticity
  stakeholders.py  # NPC numeric state: trust, satisfaction, patience, influence; relationships
  investigation.py # hidden root cause, clue graph, test costs, false leads
  workspace.py     # artifact tasks (code/data/design/doc) scored by tests + rubric, feeding state
events/
  engine.py        # triggers: state conditions, probability(state, difficulty), scripted anchors, cooldowns
actions/
  levers.py        # continuous levers (budget split, price, staffing) with bounds and per-tick limits
  decisions.py     # discrete decisions with costs/prereqs/effects; free-text -> classifier -> decision id
assessment/
  competency.py    # competency model (universal + domain skills)
  evidence.py      # observables computed from the event log
  scoring.py       # evidence accumulation -> Performance Profile
  certification.py # simulation-verified rules
ai/
  narrator.py      # narrative text from state diff (never changes state)
  npc.py           # NPC/advisor dialogue with persona, viewpoint, knowledge limits, memory summary
  classifier.py    # free text -> {decision_id, params, confidence}; low confidence -> ask learner to pick
  rubric.py        # anchored rubric grading of explanations/artifacts (levels 0-4 with anchors)
analysis/
  forecast.py      # what-if: clone state, run N seeded rollouts, return median + band
  attribution.py   # effect of each decision on outcome KPIs (counterfactual: rerun without the decision)
  expert.py        # expert/baseline policies to compare against
  balance.py       # Monte-Carlo balancing & validation of a definition (rq job)
adapters/
  legacy_v1.py     # wrap legacy guided/dynamic templates
```

### A2. SimulationDefinition v2 (versioned, stored in DB)
Models: `SimulationDefinition(template FK, version, status draft|review|published|archived, schema_version, definition JSON, checksum, created_by, published_at)`. `SimulationTemplate` gets `engine_version` (1 legacy, 2 new) and `current_definition` FK. Sessions pin `definition_version`.

Definition sections (all bilingual text fields `{en, ar}`):
- `meta`: title, domain(s), roles, career_track_level, difficulty_profiles, estimated_minutes, tick_unit, horizon (e.g. 30 days), language.
- `kinds`: list of world-model kinds used and their configs.
- `variables`: id, kind, unit, initial (fixed or distribution), min/max, visibility (`visible|hidden|discoverable`), display format.
- `equations`: per tick, using `expr` language; delays (`delay1/delay3`), smoothing, lookup tables (piecewise curves for diminishing returns, saturation, fatigue).
- `levers` and `decisions`: ids, bounds, cost (money/time/credits), prerequisites, effect equations, cooldown.
- `events`: id, trigger (condition expr), probability expr (may depend on difficulty & state), scripted_anchor (tick window), effects, information revealed, competencies targeted.
- `npcs`/`advisors`: id, role, persona, viewpoint, bias, knowledge scope (which variables they can see, with noise), cost to consult, numeric state (trust…), dialogue style.
- `information`: dashboards/reports available, their lag and noise (real data is late and noisy), cost to buy research.
- `objectives` & `endings`: success/failure conditions on state; multiple endings.
- `assessment`: competency mapping, evidence rules (see A4), rubric definitions, weights.
- `difficulty_profiles`: easy/standard/hard/expert → noise, event probability, budget, time pressure, advisor reliability, hint availability.

### A3. Runtime API (`/api/v1/sim/v2/…`)
- `POST sessions` {template, difficulty, seed?} → session with seed, initial observation.
- `GET sessions/<id>/state` → only visible/discovered variables, dashboards with lag/noise, inbox (events, messages), available actions, remaining resources.
- `POST sessions/<id>/actions` {lever changes, decisions, free_text?} → validated, cost applied, logged (no time advance).
- `POST sessions/<id>/advance` {ticks=1} → runner step(s); returns diff, triggered events, narrative (async-filled), new observations.
- `POST sessions/<id>/forecast` {proposed actions, ticks} → what-if result (uses forecast credits).
- `POST sessions/<id>/consult` {advisor_id, question} → NPC answer (costs time/budget; answer limited to that advisor's knowledge, possibly biased).
- `POST sessions/<id>/checkpoint` / `POST sessions/<id>/rewind` {checkpoint_id} → new attempt branch (`parent_session`, `branch_point_tick`).
- `POST sessions/<id>/finish` → assessment + debrief job.
- `GET sessions/<id>/debrief` → see P05.
- All mutating calls idempotent (client action id), rate-limited, permission-checked, emitting LearningEvents (`sim_action`, `sim_advance`, `sim_consult`, `sim_forecast`, `sim_rewind`).
- Live state cached in Redis; every tick snapshot persisted (`SimulationTickSnapshot`: session, tick, state JSON compressed, events) for replay and attribution.

### A4. Competency & Performance Engine (Evidence-Centered Design)
**Competency model** (universal, every simulation maps to a subset + domain skills from `knowledge.Concept`):
Knowledge · Decision Quality · Critical Thinking · Problem Solving · Adaptability · Execution · Resource Management · Risk Management · Communication · Learning Agility.

**Evidence rules** (explicit, versioned, computed from the session event log + snapshots; examples to implement as a reusable library):
- `used_data_before_decision`: opened relevant dashboard/report within N ticks before a major decision.
- `strategy_shift_after_shock`: after event E, changed levers related to E within K ticks (and direction was sensible per definition).
- `budget_burn_health`: spend rate vs plan; ran out early / idle cash.
- `early_detection`: ticks between problem onset (hidden variable crossing threshold) and first corrective action.
- `repeated_error`: same harmful decision class repeated after negative feedback.
- `explanation_quality`: rubric level (0–4) of learner's written justification — anchored rubric; LLM grade is one evidence; flagged for human review when confidence low.
- `advisor_use_quality`: consulted relevant advisor, weighed conflicting advice (did not blindly follow a biased one).
- `risk_coverage`: mitigations taken for flagged risks before they materialize.
- `outcome_vs_expert`: final KPI relative to expert policy on same seed and difficulty (normalized).
- `improvement_between_attempts`: Learning Agility across branches/attempts.

**Scoring**: each evidence rule outputs an observable (0–1 or level) with weight per competency; accumulate with a simple Bayesian update (Beta prior per competency) → competency estimate + uncertainty. Output **Performance Profile** (competency, estimate, confidence, evidence list with tick references). Store `SimulationAssessment` and per-competency `CompetencyEvidence` rows. Never a single opaque AI number.

**XP** for simulations = f(decision quality evidence, difficulty), not number of clicks.

### A5. Certification rules (simulation-verified) — issuance additionally requires entitlement `cert.sim_verified` or a paid `cert_fee` order (P13B)
`SimCertificationRule(skill/certificate name, required competencies with min estimate, min distinct scenarios=3, min difficulty, max allowed critical flags, validity period)`. Evaluated after each assessment; on success issues a certificate via existing `Certificate` with `kind=simulation_verified` and metadata: competencies tested, difficulty, scenarios passed, scores, dates, evidence report link, verification code. One easy run never qualifies.

### A6. Safety & AI boundaries
- `classifier.py` maps free text to declared decisions only; if confidence < threshold → UI asks learner to confirm among top-3 options. Unknown/creative actions → mapped to closest declared decision + rubric credit for creativity, never to invented effects.
- NPC prompts include only variables in that NPC's knowledge scope (with noise applied by the engine). Prompt-injection defense: learner text is data.
- Narrative is generated asynchronously after the numeric step; if AI fails, a template narrative from the state diff is used (no fake score).

### A7. Balancing & validation (rq job, required before publish)
`balance.py`: for a definition, run ≥500 seeded rollouts with random, greedy, passive and expert policies; checks: every ending reachable, passive policy does not win, expert policy wins in ≥80% of seeds at standard difficulty, no variable explodes/NaN, each targeted competency has ≥1 evidence opportunity in ≥90% of runs. Results stored on the definition; publish blocked if critical checks fail.

### A8. Legacy compatibility
- `engine_version=1` templates keep current endpoints and players.
- Fix legacy defect without redesign: replace the hard-coded fallback score 12 with "evaluation pending" + retry job; clamp LLM `kpi_changes` to declared bounds and mark them `ai_estimated` in the UI until migrated.
- `adapters/legacy_v1.py` converts guided phases into a v2 narrative layer; run conversion on 3 templates as proof.

### A9. Tests
Unit: expr evaluator (security: rejects attributes/calls not whitelisted), determinism (same seed + same actions → identical states), each kind's equations, event triggers, evidence rules on fixture logs, certification rule. Property tests: no NaN/inf across 1,000 random action sequences. API tests for every endpoint and permission.

### Gate
One reference scenario per kind runs end-to-end via API with deterministic replay, balancing report passes, Performance Profile produced with evidence references, legacy sims unaffected.

## PART B — THINK & EXTEND (ADRs required)
1. Evaluate `PySD` (MIT) for importing Vensim/XMILE models into `stocks_flows` (lets us reuse published system-dynamics models) vs our own evaluator only. Decide import-only vs runtime.
2. Evaluate `SimPy` (MIT) for `queue_ops` vs internal scheduler; benchmark 1,000 ticks.
3. Evaluate `Mesa` (Apache-2.0) for `population` if segments are insufficient (e.g. word-of-mouth networks).
4. Propose the expression-language spec doc for authors (with examples) and an equation linter.
5. Decide snapshot storage strategy (every tick vs every N ticks + replay) by measuring size.
6. Propose an "AI rival" (competitor company) driven by a simple policy, not an LLM, for competitive domains.
7. Propose how competency estimates feed `ConceptMastery` and the Career Track (P03) without double counting.
