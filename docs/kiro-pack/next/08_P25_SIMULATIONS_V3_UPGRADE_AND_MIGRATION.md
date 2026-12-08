# P25 — Simulations v3: upgrade EVERY existing simulation to a professional, research-based style (models, charts, rounds, stakeholders, debrief) — migrate, do not delete

Send with `01`, `07`, `09`, P04/P05 (simulation engine v2), P23 (card patterns), P21 (live) and P19 (cohorts). **Extend the v2 engine. Keep v1 runnable until each template's v3 version is published.**

## 0. Verified starting point (main)
- **v1:**
  - `SimulationTemplate` + `SimulationPhase` + `SimulationSession`, AI narrative, `SimulationAIConfig`, `DomainSpecialization`, `ProfessionProfile`, career journeys;
  - about 50 seed commands across: AI/ML, business strategy, cybersecurity, data analysis, design/UI-UX, entrepreneurship, freelancing, marketing, product management, soft skills, "diverse types".
- **v2** (flag `SIM_ENGINE_V2_ENABLED` ON):
  - `engine/` (core, events, actions, assessment, analysis, schema, snapshots, adapters including a **legacy adapter**);
  - **only one world-model kind implemented: `stocks_flows`**;
  - presentation/briefing, advisors, debrief chat, daily challenge, run ranks, forecast, series, rewind, levers;
  - one published v2 scenario (`marketing-budget-v2`).
- **Gap:** most simulations are still v1 (AI-narrated phases). The v2 engine has a single model type. There is no multiplayer/rounds mode, no discrete-event or agent-based models, no stakeholder agents with memory, no automated playtesting, and no instructor run mode.

## 1. Research basis (design rules derived from it)
- **Effect and scaffolding.** A meta-analysis of 145 studies (Chernikova et al., 2020) found a large positive effect of simulation-based learning on complex skills (g = 0.85), with scaffolding and technology adding to it.
  → v3 must ship scaffolds per phase of skill development: worked example run → guided run → independent run.
- **Personalization.** A follow-up meta-analysis on 217 studies examines adaptivity and adaptability.
  → v3 has adaptive difficulty *and* learner-chosen options.
- **Debrief is central.** Feedback and debriefing are reported as the most important components of simulation education (Fanning & Gaba). One BMJ study found no link between debrief *quality* and learning, so we measure outcomes instead of assuming.
  → every run ends in a structured debrief with evidence. Debrief analytics are tracked.
- **Implicit scaffolding (PhET, University of Colorado).** PhET guides learners through affordances, constraints, cueing and feedback rather than explicit instructions, e.g. by limiting the controls.
  → v3 unlocks levers progressively and shows cause→effect visually.
- **How the leaders run simulations:**
  - Harvard Business Publishing / Forio: three phases (introduction and preparation, gameplay, debrief), a summary dashboard that orients learners, and educator-only Teaching Notes with objectives, facilitation and debrief questions.
  - Capsim: rounds, each representing one year, with practice rounds before competition rounds, and cross-functional decisions landing on one balance sheet.
  - MIT's Beer Game: a supply-chain role game that exposes the bullwhip effect, built from Forrester's system dynamics work and still used live and online with instructor materials.
- **Believable stakeholders.** Stanford's generative agents (Park et al., 2023) show that LLM agents with memory, reflection and planning can produce believable human behaviour.
  → used for stakeholder/role-play characters, but always bounded by deterministic state (relationship and trust meters) so scoring stays fair.

## 2. PART A — EXECUTE

### A1. World-model archetypes (new engine `kinds`, all deterministic with a seeded RNG; the LLM writes narrative and dialogue only, never the numbers)
| Kind | Model | Library (verify licence) | Domains / examples |
|---|---|---|---|
| `stocks_flows` (exists) | system dynamics | in-house; optional **PySD** (MIT) to import Vensim/XMILE models | marketing budget, unit economics, habits, cash flow |
| `queue_ops` | discrete-event | **SimPy** (MIT) | customer support, call centre, DevOps incidents, clinic/branch operations, kitchen |
| `agent_market` | agent-based | **Mesa** (Apache-2.0) | market adoption, pricing wars, word-of-mouth, team dynamics |
| `supply_chain` | multi-echelon stock-management (Beer-Game style, original design) | in-house on `stocks_flows` | operations, e-commerce inventory, coordination |
| `competitive_rounds` | firms × segments × rounds with a shared market model (Capsim-style mechanics, original model) | in-house | strategy, finance, product, marketing mix |
| `stakeholder_roleplay` | relationship/trust/power meters + LLM characters with memory | in-house + `ai_service` | negotiation, sales, leadership, HR, customer success, consulting |
| `investigation` | evidence graph, hypotheses, clues, cost of tests | in-house | cybersecurity incidents, data anomalies, UX research, troubleshooting |
| `crisis_timeline` | event-driven branching under time pressure; narrative scripted in **Ink** (MIT, inkjs runtime) | inkjs | PR crisis, incident response, expedition-style team decisions |
| `portfolio_project` | resource allocation over time, risk events, Monte Carlo | in-house (numpy) | project management, product roadmap, investing basics |
| `workspace` | learner produces an artefact (ad, SQL, dashboard, email, design) graded by P14/P20 rubrics | P14 graders | data, marketing, writing, design |

Every kind ships with:
- a JSON schema;
- validators;
- a balance-test harness;
- a reference expert policy;
- tests.

The registry lives in `engine/kinds/`.

### A2. The v3 experience layer (common to all kinds; reuse v2 components where they exist)
1. **Briefing** (exists): role, goal, constraints, success metrics, 60-second "how to play".
2. **Command dashboard**: KPIs with targets, a trend sparkline per KPI, alerts.
3. **Charts and reports**:
   - P&L / funnel / queue / risk charts (Recharts);
   - forecast bands;
   - "what changed and why" attribution (exists: engine attribution).
4. **Decisions**: levers unlocked progressively (implicit scaffolding); trade-off hints; a budget/time bar.
5. **Inbox / news feed** (exists): events, stakeholder messages, market news.
6. **Stakeholders panel**: characters with mood/trust meters; chat with bounded LLM dialogue.
7. **Advisors** (exists; default 3 consults).
8. **What-if sandbox + rewind/branch** (exists).
9. **Rounds**: practice round(s) → scored rounds; end-of-round report card.
10. **Debrief** (exists, upgraded):
    - "what happened → why → what experts do → what you'll do next time";
    - an evidence timeline (decisions linked to outcomes);
    - expert-path comparison;
    - competency evidence (P04);
    - personalized practice recommendations (P14);
    - an optional second run to apply the learning.
11. **Visual style**: P23 Element Kit (metric_panel, scale_stepper, failure_injector, flow tokens, network_graph, map_layer) and the diagram style system.
12. EN/AR, RTL, mobile-first, reduced motion, low bandwidth.

### A3. Modes
- **Solo** (self-paced).
- **Instructor-led cohort** (P19/P21):
  - the instructor configures the scenario and parameters;
  - opens and closes rounds;
  - monitors teams live;
  - can inject events;
  - runs the debrief from a class dashboard (distribution of strategies and outcomes);
  - an educator-only **Teaching Note** (objectives, timing, debrief questions, common strategies) is generated per scenario.
- **Teams / multiplayer**: competitive rounds (same market) or cooperative roles (supply chain). Uses the P21 real-time layer. Leaderboards via the existing ranks, with privacy rules.
- **Daily challenge** (exists).

### A4. Migration of ALL existing simulations (no deletion; history preserved)
1. **Inventory job**: list every v1 template with domain, phases, KPIs, usage, ratings and certificates linked. Output `docs/decisions/SIM-V3-MIGRATION-INVENTORY.md`.
2. **Classify** each template into an archetype (A1) by an AI classifier plus human confirmation. Several v1 templates may merge into one richer v3 scenario with difficulty levels.
3. **Convert** with the AI studio pipeline:
   - keep the narrative, roles and objectives;
   - phases become stages and rounds;
   - KPIs become a model with calibrated parameters;
   - add events, stakeholders, rubrics, competency evidence rules and a debrief plan;
   - EN/AR.
4. **Calibrate and playtest automatically** (A5). A human reviewer approves.
5. **Publish v3** as a new `SimulationVersion`:
   - the v1 version stays runnable for in-progress sessions;
   - new sessions use v3;
   - learners' past results and certificates stay valid and visible;
   - the catalogue shows "upgraded".
6. **Order**: highest-usage and paid-path simulations first, then by domain (marketing → business strategy → data → cybersecurity → product → entrepreneurship → freelancing → design/UX → soft skills → AI/ML → diverse).
7. **Tracking**: PROGRESS.md shows migrated / total per domain.

### A5. Automated playtesting and quality gates (blocking publish)
- **Bot players**: random, greedy, cautious, and the expert reference policy. Run 1,000 seeded runs per scenario.
- **Checks**:
  - no dominant trivial strategy (greedy must not beat the expert path);
  - the expert path scores in the top band;
  - random play scores low;
  - outcomes vary meaningfully with decisions;
  - no impossible states;
  - the score distribution is not degenerate;
  - each round takes 5–15 minutes of reading/decision time;
  - every KPI movement is explainable by attribution.
- **Content checks**: P16 Quality Bar (grounding for domain facts), P23 richness for briefing and debrief cards, EN/AR parity.
- **Learning checks after launch**: pre/post micro-assessment, debrief completion, second-run improvement, drop-off per round, ratings. Low-performing scenarios go to the repair queue.

### A6. Simulation Studio (admin) upgrades
- Scenario editor per kind: parameters, events, levers, unlock rules, stakeholders and their personas/limits, rubrics, competency mapping, teaching note.
- Live preview.
- **Playtest report** (A5) with charts.
- Version diff, publish, rollback.
- Migration queue view.
- The P26 copilot can create, migrate and revise drafts through these same services.

### A7. Exemplar portfolio (build first; used as few-shot and QA benchmarks)
Build **22 flagship v3 scenarios**, two per domain, with original names and content:
- Marketing: budget allocation across channels with diminishing returns (`stocks_flows`); launch campaign under competitor response (`competitive_rounds`).
- Business strategy: 4-round market game (`competitive_rounds`); pricing war (`agent_market`).
- Operations / e-commerce: Ramadan peak inventory chain (`supply_chain`); support desk under a viral complaint (`queue_ops`).
- Data analysis: anomaly investigation in sales data (`investigation`); dashboard build for a CEO (`workspace`).
- Cybersecurity: phishing-to-ransomware incident (`crisis_timeline` + `investigation`); SOC queue triage (`queue_ops`).
- Product management: roadmap under uncertainty (`portfolio_project`); stakeholder alignment for a feature cut (`stakeholder_roleplay`).
- Entrepreneurship: runway and fundraising (`stocks_flows`); investor pitch negotiation (`stakeholder_roleplay`).
- Freelancing: client scope-creep negotiation (`stakeholder_roleplay`); pipeline and cash planning (`stocks_flows`).
- UX / design: usability research investigation (`investigation`); design critique with stakeholders (`stakeholder_roleplay`).
- Soft skills / leadership: team crisis expedition-style decisions (`crisis_timeline`); difficult feedback conversation (`stakeholder_roleplay`).
- AI / ML: model deployment incident and monitoring (`investigation`); data-labelling operation scale-up (`queue_ops`).

### A8. Tests and gates
- Engine kinds unit tests.
- Determinism (same seed, same outcome).
- The LLM cannot change numbers (schema-validated outputs only).
- Playtest harness in CI for every published scenario.
- Migration keeps old sessions and certificates intact.
- Multiplayer sync (P21).
- Teaching note generation.
- EN/AR snapshots.

**Gate:**
1. All 10 kinds implemented.
2. 22 exemplars published and passing playtests.
3. The **first 30% of existing simulations migrated** in usage order, with the rest scheduled in PROGRESS.
4. One instructor-led cohort run with rounds and a class debrief.
5. Measured pre/post gains reported in the admin.

## 3. PART B
1. Import of existing Vensim/Stella models from partners (PySD).
2. Voice role-play for stakeholder scenarios (speech in/out, EN/AR).
3. Cross-simulation career journey: a series of linked scenarios with persistent company state.
4. Research partnership to publish USAM learning-gain results.
