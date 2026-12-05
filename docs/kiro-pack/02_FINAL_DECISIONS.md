# 02 — FINAL DECISIONS (closed; implement, do not re-debate)

Each decision lists the reason so Kiro can apply the spirit to cases not listed.

## 1. Learning experience

| # | Decision | Reason |
|---|---|---|
| D1 | Cards get `lesson` FK (nullable), `phase`, `variant`, `objective_ids`, `concept` FK. Course→Module→Lesson→Card becomes the canonical structure. | Lesson/Module tables already exist but are unused; the flip-grid has no learning sequence. |
| D2 | Lesson cycle (fixed order, per Merrill + ICAP + Productive Failure): **Hook → Activate → Explore/Predict → Explain → Worked→Faded Example → Check → Practice/Apply → Reflect → Key Takeaways**. Phases may be skipped by authors, never reordered. | Evidence-based sequence; keeps generation and authoring consistent across domains. |
| D3 | `unlock_policy` per course: default **sequential inside a lesson + mastery gate 80% between modules**. Admin can set `free` or change threshold per course. | Mastery learning effect; still configurable. |
| D4 | Failing a mastery gate opens a **remediation path** (2–3 alternative cards on the weakest concept + new question variants). Never a dead end. | Mastery without frustration. |
| D5 | The existing flip-grid stays as **"Review mode"** after a lesson is completed. | Preserves visual identity and existing users' habits. |
| D6 | The 5 card types remain as families; new `variant` field (≈20 variants, see P02). Old cards = default variant. | Zero breakage of existing content. |
| D7 | XP is never granted for revealing a card. XP comes from mastery, correct retrieval, quality of artifacts, review streaks, simulation decision quality. | Reward learning, not clicking. |
| D8 | Spaced repetition: **FSRS** (`py-fsrs` backend as scheduler of record, `ts-fsrs` only for client preview). Daily Review Queue on Dashboard; streak = review streak. | Best open algorithm, MIT. |
| D9 | Knowledge tracing: rule-based concept mastery now (weighted recent accuracy ≥ 0.8); pyBKT evaluated only after ≥10k attempts exist. | No data yet to fit BKT. |
| D10 | AI Companion = 4 modes (Explain, Hint Ladder, Socratic Coach, Grader). Full solution only after 2 attempts. Context = current card + objective + answer key + learner mastery (RAG on course only). | Harvard PS2 Pal design pattern. |
| D11 | Leaderboard: **relative (±5 neighbours) + weekly leagues + opt-out**; simulation leaderboards only compare **same scenario seed + same difficulty**. No global absolute leaderboard for beginners. | Leaderboards are the most cited negative gamification element. |
| D12 | Pilot courses for the new structure: **JavaScript Essentials** + **one Marketing course** (pairs with the first simulation pack). | One coding + one business domain cover the two content recipes. |
| D13 | Diplomas and Training Programs: one `Program` model with `kind = diploma | training`. Bundles stay the commercial wrapper. | Avoids duplicating Bundle logic. |

## 2. Simulation (complete redesign, backward compatible)

| # | Decision | Reason |
|---|---|---|
| S1 | **Deterministic core, generative skin.** A rule-based World Model computes every number (KPIs, money, time, trust, queues). The LLM only: narrates, voices NPCs/advisors, classifies free-text decisions into predefined decision categories, and grades explanations against an anchored rubric. LLM output never writes state directly. | Fixes current defect (LLM-invented `kpi_changes`, fallback score 12). Makes runs reproducible, fair, gradeable, explainable. |
| S2 | One **domain-agnostic engine** with pluggable **World Model Kinds**: `stocks_flows` (system dynamics), `queue_ops` (discrete-event), `population` (agent segments), `stakeholders` (social/NPC state), `investigation` (hidden root cause + clues), `workspace` (code/data/design artifact checked by tests/rubric). A scenario may **compose several kinds** on a shared state bus (e.g. Marketing + Finance + Sales). | Generalizes to every course domain instead of hard-coding marketing. |
| S3 | Every simulation is a versioned **Simulation Definition (JSON, validated by schema)**: state variables, parameters, equations, levers, events, NPCs, objectives, endings, competency/evidence mappings, difficulty profiles. Stored in DB with version; sessions pin the version. | Authoring, AI generation, admin editing, replay and audit all use the same artifact. |
| S4 | Time is a discrete tick (hour/day/week per scenario). Randomness uses a **seeded RNG** stored on the session → replays and "same seed" fairness. | Reproducibility, fair leaderboards, daily challenges. |
| S5 | Events are **state-triggered + probabilistic + scripted anchors**: timing/probability depend on world state, learner choices and difficulty; a few scripted events guarantee each target competency is exercised. | Matches the "events not in the same order for everyone" requirement without losing assessment coverage. |
| S6 | **Advisors** (Marketing consultant, Financial analyst, Data analyst, Creative director, Customer researcher, …) are NPCs with a declared viewpoint, partial information and known biases; they can be wrong; consulting them costs time/budget. | Decision support without giving answers. |
| S7 | **What-if Laboratory**: forecast a lever change by running the engine forward on a cloned state (with uncertainty band from N seeded runs) before committing; uses limited "forecast credits". | Systems thinking; MIT management flight-simulator tradition. |
| S8 | **Replay & branching**: snapshot state each tick; learner can rewind to a checkpoint and try another strategy (new attempt, scored separately; Learning Agility measured across attempts). | Counterfactual learning. |
| S9 | **Debrief** is mandatory and evidence-based: decision timeline, direct/indirect effects (computed by the engine via attribution), missed opportunities, unmanaged risks, alternative strategies (engine replays expert policy on same seed), competency profile, and a Q&A chat grounded on the session log. | Reflective learning; debrief is where most learning in simulations happens. |
| S10 | **Competency & Performance Engine** using **Evidence-Centered Design**: Competency model (10 universal competencies + domain skills from `knowledge.Concept`) → Evidence rules (observables computed from the event log) → Task model (scenario design). Every rule is explicit, versioned and explainable; LLM rubric scores are one evidence source with anchors, never the sole one. | Valid, explainable, company-credible assessment. |
| S11 | **Simulation-Verified certificates** require consistent performance across **≥3 distinct scenarios/seeds** at ≥ the stated difficulty, each above threshold, plus no critical-failure flags. Certificate includes competencies, difficulty, scenarios passed, score, dates and a verification link to the evidence report. | No mastery certificate from one easy run. |
| S12 | Legacy guided/dynamic sims keep running (`engine_version=1`). New engine = `engine_version=2`. A migration adapter converts guided phases into a v2 `narrative` layer over a minimal world model where possible. | No breakage. |
| S13 | Stack: everything inside Django (`backend/api/simulations/engine/` package) + django-rq for batch runs + Redis for live session state cache + PostgreSQL for definitions/sessions/events. Frontend reuses React Flow (causal maps), Recharts (dashboards), Monaco/Sandpack/Pyodide (workspace), XState (UI state), inkjs optional for authored narrative. | Fits the existing stack. |

## 3. Admin control plane (education-scoped)

| # | Decision | Reason |
|---|---|---|
| A1 | Build on existing React admin pages + Django; no new admin framework. Admin shell gets product-ready structure (workspace = Education) so it can join the ecosystem later. | No rebuild; future-proof. |
| A2 | Permission catalogue (resource × action × scope) with custom roles composed from permissions; enforced server-side via a DRF permission class + decorator. `FinancePermission` gets merged into it. Role templates are editable examples. | Owner wants hundreds of granular permissions. |
| A3 | MFA (TOTP via `django-otp`; passkeys later) mandatory for staff; step-up for sensitive actions; dual approval for: bulk export, role escalation, refunds above threshold, mass publish/delete, pricing changes above threshold, gateway credentials. | Anti-exfiltration requirement. |
| A4 | Hidden admin URL is NOT security. Admin path configurable, but security = auth + MFA + permissions + rate limits + audit. | Correct threat model. |
| A5 | Promotions: new generic `PromoCode` (courses, bundles, programs, plans) + `PromoRedemption`; `BundlePromotion` kept and read through an adapter. | Generalize without breaking bundles. |
| A6 | Payment references: new orders use `E-YYYY-XXXXXXXX` (ULID/base32 body) in `reference`; old references untouched. Separate fields: internal `reference`, `id` (order), `provider_reference` (gateway), `Transaction.id` (payment attempt). | Requested format; history immutable. |
| A7 | Gateway: Bank of Alexandria/Mastercard integration stays blocked until owner supplies official docs/credentials/sandbox (see `BANK_OF_ALEXANDRIA_REQUIRED_INPUTS.md`). Build everything around it (checkout UI, promo, webhooks framework, idempotency, reconciliation UI) against the `manual` + a `sandbox_fake` gateway used ONLY in tests. | No invented endpoints. |
| A8 | Analytics: event table (`LearningEvent`, xAPI-style) + nightly/rq aggregates into read models; dashboards read aggregates, not raw tables. | Fast, no load on transactional paths. |
| A9 | Win-back: rule-based segments first (lapsed buyers, stalled learners, failed renewals), AI drafts message + offer within margin limits, human approves, results tracked. | Owner requirement; safe. |
| A10 | Education AI Agent = existing `admin_ai_service` extended into a **tool registry** (read / draft / reversible write / sensitive write) with plan → preview → approve → execute → verify loop. | Reuse; strong safety. |
| A11 | Testing & monitoring stays self-hosted: Playwright synthetic journeys (rq-scheduled), error capture to own DB (+ optional GlitchTip later), Trivy/Semgrep in CI, security rules on audit/auth logs, notification inbox. | Owner wants private, closed monitoring. |

## 4. Rejected from the external simulation proposal (and why)

| Proposed | Decision | Why |
|---|---|---|
| NestJS backend / separate API gateway | Rejected | Project is Django/DRF; a second backend doubles auth, permissions and deploy. |
| Next.js frontend | Rejected | Frontend is React+Vite; migration gives no learning value. |
| Separate microservices per engine (World, Event, Decision, Replay…) | Rejected as services, **kept as modules** inside one engine package | Same separation of concerns, one deployable. |
| Gymnasium / PettingZoo | Rejected for now | They are RL training interfaces; we are not training RL agents. Re-evaluate only for "AI rival" policies later. |
| OASIS (LLM social simulation) | Rejected | Massive LLM cost per tick, non-deterministic numbers. |
| Mesa | **Deferred** (Phase S-3, `population` kind only, if needed) | Population can first be modeled as segments in stocks/flows. |
| SimPy | **Optional** for `queue_ops`; a small internal event scheduler is enough initially | Avoid dependency until needed. |
| LangGraph | Not required | Existing Bedrock routing + our own tool registry and state machine suffice; evaluate if agent workflows get long-running. |
| Three.js | Rejected for now | 2D dashboards/causal maps carry the learning; 3D adds cost, not evidence. |
| JupyterLite / Pyodide | **Accepted (Pyodide)** in `workspace` kind | Browser-side code/data labs, zero server cost. |
| PostgreSQL / Redis / WebSockets / S3 storage | Accepted (already in stack; WebSockets only if polling proves insufficient) | Fit. |

## 5. Pricing & entitlements

| # | Decision | Reason |
|---|---|---|
| PR1 | Hybrid model: strong Free tier + one-time course purchases (200–500 EGP) + USAM Plus/Pro subscriptions + bundles/diplomas + AI credit packs + simulation-verified certification fee + org seats. | Matches Egyptian market (single-purchase habit + rising subscriptions) and our differentiators (AI, simulations). |
| PR2 | Plus priced below the main Arabic competitor's monthly plan; Pro ≈ same with AI + simulations. Seed prices in P13A, all editable. | Attract with value; premium justified by unique features. |
| PR3 | One in-house entitlement engine (P13B); every gated feature calls it; no direct plan checks anywhere. | Owner control without code changes; no conflicts. |
| PR4 | No external billing platform (Lago/OpenMeter/Kill Bill = references). Money stays integer minor units. | Fit, cost, licensing, avoid duplicate money models. |
| PR5 | AI usage metered with daily allowances + credits; global spend cap + kill switch. | Protect margin. |
| PR6 | Price changes/package versions are scheduled, approved and grandfathered; history immutable. | Trust and auditability. |
| PR7 | Entitlements granted only after verified payment (webhook/retrieve). | Payment integrity. |

## Practice & Knowledge decisions
- PE1. Practice Engine = part-task drills (generated, auto-graded, adaptive); simulation = whole task. No overlap of certificates.
- PE2. Deterministic grading first; AI rubric only for open text. Server-side scoring is authoritative; client output never trusted.
- PE3. Items come from parameterized templates validated by reference solutions + mutation checks; target ≥50 instances per template.
- KB1. Knowledge library is an internal back-office RAG knowledge base; public `/knowledge` behind flag OFF (not deleted).
- KB2. Rights-first: `allowed_use` per source; AWS Training/Skill Builder content not ingested without a written agreement; public docs used for grounding with attribution, original writing only.
- KB3. "Aligned with exam guide" wording until an official vendor partnership; Certification Blueprints track coverage.

- KB4. Every generator retrieves from the Canon and must pass the 10-gate USAM Quality Bar (P16) before publish; unverified licences default to metadata_only.

- CX1. Card = scene of learner-paced beats; AI generates validated JSON scene specs, never component code.
- CX2. Motion (already installed) is the animation engine; GSAP not used in authoring tools; tldraw/Remotion only with paid licences.
- CX3. EN/AR parity is a blocking publish gate (structure, meaning, glossary, bidi, mirroring).
- CX4. Guided Path by default; Explore mode shows all cards; "Return to path" always available; explored ≠ completed.

- GL1. Go-live = everything ON and wired (6 wires per feature); intentional OFF only via `docs/LAUNCH_STATE.md`.
- GL2. AI provider credentials are managed in `/admin/ai-control` (encrypted vault, Super Admin + step-up MFA, audit, hot rotation); IAM role supported; gateway secrets stay in env/secret store.
- GL3. All credentials previously shared in chats/documents are rotated before launch.
