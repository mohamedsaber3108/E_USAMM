# P05 — Simulation Experience, Domain Packs, Gamification & Simulation Studio

Send with `01_GLOBAL_RULES.md`. Requires P04.

## PART A — EXECUTE

### A1. The learner experience (one universal shell, kind-specific panels)
Route `/simulations/:slug/play` for `engine_version=2` (legacy routes untouched). Six stages for every scenario, in any domain:

1. **Briefing** — role, company/context, objectives, constraints (budget, time, team), success criteria, available tools; difficulty choice; seed shown for fairness ("Scenario #A7F3").
2. **Planning** — set initial levers/strategy; write a short plan (rubric-graded: hypothesis, target audience/problem, metrics). What-if Lab available (limited forecast credits).
3. **Operate** (the core loop, tick by tick) — Command-center layout:
   - KPI dashboard (Recharts) with lag/noise as defined; trends, not just current numbers.
   - Inbox: events, emails, Slack-like messages from NPCs, customer reviews, alerts.
   - Action panel: levers (sliders with bounds/costs), decisions (cards with cost/time), free-text action box.
   - Advisors panel: Marketing Consultant, Financial Analyst, Data Analyst, Creative Director, Customer Researcher (per domain) — each with viewpoint and limits; consulting costs time/budget; they may disagree. The learner owns the decision.
   - Workspace tab (when the scenario includes `workspace`): Monaco/Sandpack/Pyodide/Excalidraw/data table.
   - Time control: "Advance 1 day/week", pause; optional timer per difficulty.
4. **What-if Laboratory** — compare up to 3 alternative plans by forecasted median + uncertainty band; learner sees causal explanation (React Flow causal loop diagram highlighting active loops).
5. **Rewind & Branch** — checkpoints every N ticks; rewind creates a new attempt; attempts comparison chart.
6. **Debrief & Performance Assessment** (mandatory before rewards):
   - Decision timeline (what/when), direct and indirect effects (from `attribution.py`), good and bad decisions, missed opportunities, unmanaged risks, available alternatives, comparison vs expert policy on the same seed, competencies mastered vs to develop (Performance Profile radar with evidence links).
   - **Debrief chat** grounded on the session log: "Why did the campaign fail?", "Which decision mattered most?", "What if I had changed the audience from the start?" → answers cite ticks/decisions and may trigger an on-demand counterfactual rollout.
   - Reflection prompt (rubric) → feeds Learning Agility and Communication.
   - Next steps: recommended cards/lessons (concept links), replay suggestion, next career-track scenario.

Accessibility and RTL: dashboards keep numbers LTR; all panels keyboard navigable; reduced-motion; mobile layout = tabbed panels.

### A2. Domain Packs (build in this order; each = 3 scenarios × difficulty profiles + expert policy + rubric + balancing report)
| Pack | Kinds composed | Core dynamics to model (examples) | Competencies emphasized |
|---|---|---|---|
| 1. Marketing Campaign | stocks_flows + population + stakeholders | budget by channel, impressions→CTR→conversion funnel, ad fatigue, diminishing returns, CPC inflation by competition, audience fit, creative quality, reviews/reputation, inventory constraint, partnership offers | Decision Quality, Resource Mgmt, Adaptability, Critical Thinking |
| 2. Startup / Business Ops | stocks_flows + population + stakeholders | cash, burn, runway, hiring delays, pricing elasticity, churn, CAC/LTV, investor trust | Resource Mgmt, Risk Mgmt, Decision Quality |
| 3. Finance & Investment | stocks_flows | portfolio, risk/return, market shocks (seeded), liquidity, fees | Risk Mgmt, Critical Thinking |
| 4. Sales & Negotiation | stakeholders + population | pipeline stages, objections, discount pressure, relationship trust, deal timing | Communication, Adaptability |
| 5. Project Management | stocks_flows + queue_ops | rework cycle, Brooks' law hiring delay, scope creep, quality vs speed, morale | Execution, Risk Mgmt |
| 6. Operations / Customer Support | queue_ops + stakeholders | arrivals, staffing, SLA, backlog, burnout, satisfaction | Resource Mgmt, Problem Solving |
| 7. Software Incident Response | investigation + workspace | hidden root cause, logs/metrics clues, test costs, fix in code (Pyodide/Sandpack), stakeholder comms | Problem Solving, Critical Thinking, Communication |
| 8. Data Analysis Case | investigation + workspace | messy dataset (Pyodide/pandas), misleading correlation trap, stakeholder question, recommendation memo | Critical Thinking, Knowledge |
| 9. Cross-domain: Marketing + Finance + Sales | composition of 1, 2, 4 on shared bus | campaign drives pipeline, finance constrains spend, sales feedback changes messaging | all, especially Adaptability |
| 10+. Remaining course domains | Kiro proposes per domain using `99_THINK_AND_EXTEND.md` method | — | — |

Each pack ships: definitions (EN/AR), expert policy, rubrics with anchors, evidence rule mapping, balancing report, 1 tutorial scenario at easy difficulty, links to course concepts/lessons.

### A2b. Access & limits
All simulation access, difficulty, runs, forecasts, advisor consults, rewinds, debrief chat, tournaments and cross-domain access are P13B features (`sim.*`); enforce via `@requires_feature`/`consume()`. Free tier always has tutorial scenarios + Daily Challenge.

### A3. Simulation gamification
Implement on top of P03 systems (no parallel systems):
1. XP from decision quality evidence × difficulty.
2. Skill Trees connecting simulations to concepts and to each other (prerequisite scenarios).
3. Career Paths: scenarios mapped to career-track levels (e.g. Marketing Assistant → Campaign Specialist → Marketing Manager → Marketing Director); level unlocks need simulation-verified competencies.
4. Achievements = proof of a specific skill (evidence-rule based).
5. Daily Challenge: one seeded short scenario per day, same seed for everyone.
6. Weekly Challenge: harder seeded scenario + leaderboard by seed/difficulty.
7. Random Events: engine events (already in P04), plus rare "black swan" events at hard/expert.
8. Boss Challenges: end-of-track scenarios combining the hardest events.
9. Fair leaderboards: same seed + same difficulty + same definition version; rank by Performance Profile composite, not raw KPI only.
10. Team Missions (Phase S-2): async roles (marketing lead, finance lead, sales lead) on a cross-domain scenario; each role controls its levers; shared outcome + individual evidence.
11. Simulation Tournaments: scheduled seeded events with brackets (admin-configured).
12. Unlockable tools and environments: e.g. A/B testing tool, market research, analytics dashboard unlocked by mastery.
13. Progression based on mastery (difficulty unlocks after evidence, not after time).
14. Replay & Improvement: Learning Agility badge for meaningful improvement on the same seed.
15. Cross-domain challenges: available after two related tracks reach level 2.

### A4. Simulation Studio (admin, `/admin/simulations`)
- List/filter definitions, versions, status, balancing results, completion stats, average competency outcomes.
- Visual editor: variables table, equation editor with linter and live preview chart, levers/decisions/events/NPC forms, causal map view (React Flow), difficulty profiles, rubric editor, evidence mapping.
- "Generate with AI": brief → AI drafts a full definition (schema-validated) → automatic balancing job → report → human review → publish. AI never publishes.
- Playtest mode: run as learner with debug overlay (hidden variables, event probabilities, evidence firing).
- Versioning: publish creates new version; active sessions keep their pinned version; diff view between versions.
- Analytics per scenario: funnel (start → finish), drop-off tick, decision distributions, evidence pass rates, item-like analysis of events (too easy/hard).

### A5. Certificates
Extend `CertificateTemplate` with `kind=simulation_verified` layout showing: skill title (e.g. "Marketing Campaign Management – Simulation Verified"), competencies tested, difficulty, scenarios passed, performance score, dates, verification QR/link to evidence report (privacy-safe public view).

### Gate
Marketing pack (3 scenarios) + Incident Response pack playable end-to-end in EN/AR with debrief, performance profile, daily challenge, fair leaderboard, and a simulation-verified certificate issued only after 3 distinct scenarios; Studio can create, balance, playtest and publish a definition.

## PART B — THINK & EXTEND
1. For each remaining course domain on the platform (list them from `Domain`/`CourseCategory`), propose the kinds composition, 5 core dynamics, target competencies and one hero scenario; rank by learner demand (`analytics`, `CourseRequest`).
2. Evaluate `inkjs` (MIT) for authored narrative branches inside scenarios vs JSON dialogue trees.
3. Propose multiplayer/team synchronization model (turn-based async first) and moderation.
4. Propose how companies/universities could request custom scenarios (B2B) later without changing the engine.
5. Propose difficulty auto-adaptation between attempts (personalized scaffolding fading) using competency estimates.
