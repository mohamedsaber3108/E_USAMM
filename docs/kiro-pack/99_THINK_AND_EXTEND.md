# 99 — THINK & EXTEND (run after P05; then every quarter)

This is not a checklist to copy. It is a method. Kiro must analyze the real platform and propose additions that materially improve learning, reliability, security or revenue — and must justify each with evidence (code, data, research). Output: `docs/decisions/EXTENSIONS_PROPOSAL.md` ranked by impact × effort, then ADRs for the accepted ones.

## 1. Method for generalizing simulations to EVERY course domain
For each `Domain` / course category on the platform:
1. List the 5–8 professional decisions a real practitioner makes weekly (interview-style: "what would a junior/senior do on Monday?").
2. Identify the system: which stocks, flows, queues, populations, stakeholders, hidden causes, artifacts exist.
3. Choose the kinds composition (P04 S2) and write the causal loop diagram first (React Flow).
4. Define the competency subset + domain skills (from `knowledge.Concept`) and the evidence rules that observe them.
5. Script 2–3 anchor events that guarantee each competency is exercised; add state-triggered stochastic events.
6. Define advisors with viewpoints and blind spots.
7. Define the expert policy and the failure modes (what a typical novice does wrong).
8. Balance (P04 A7), playtest with 5 learners, iterate.
9. Map to a career-track level and to lessons (pre-sim and post-debrief remediation).

## 2. Questions Kiro must answer with proposals
- What existing features overlap (Masar, career paths, roadmaps, practice problems, AI workspace, challenges) and how do we unify them without breaking users?
- Where is the platform still passive? Measure ICAP mix per course and propose fixes.
- What data do we collect that we don't use for learning decisions? What do we need that we don't collect?
- Which flows lose users (analytics) and why (session replays not allowed; use events)?
- What would make a company or university trust a "Simulation Verified" certificate? (validity study plan: correlate competency estimates with external tasks/assessor ratings on a sample.)
- What is the cost per learner per month of AI (generation, companion, NPCs, grading)? Propose caching, smaller models, template narration to cap cost.
- What breaks if Bedrock is down? Ensure every learner flow degrades gracefully (template narrative, rule grading, queued rubric grading).
- Accessibility for low-bandwidth/mobile learners in Egypt: offline review (PWA cache for review queue), light mode for sims.
- Arabic content quality: extend `arabic_quality_gate` to simulations, NPC dialogues and certificates.
- Ethical/safety: no manipulative streak pressure, no dark patterns, fair leaderboards, data minimization.

## 3. Ideas to evaluate (not mandatory)
- Peer review marketplace inside cohorts with calibrated peer grading.
- "Explain it back" voice mode (speech-to-text) for reflection cards.
- Learner-authored scenarios (advanced track) reviewed by AI + staff.
- Employer challenges: companies publish a seeded scenario as a hiring challenge (B2B revenue) — only with privacy-safe sharing of Performance Profiles by learner consent.
- Simulation replays shareable as a portfolio piece.
- Adaptive "next best activity" recommender combining mastery, FSRS due items and career goals.
- Knowledge graph explorer for learners (concept map of everything they've mastered).

## 4. Rules for proposals
- Must fit Django + React/Vite stack and existing models; no second backend.
- Must state data/API contract, permissions, tests, rollback.
- Must cite evidence (research in `04_RESEARCH_BASIS.md`, platform data, or a small experiment plan with A/B and holdout).
- Must not weaken: deterministic simulation numbers, server-side permissions, payment integrity, bilingual parity.

## Creative ideas — Practice & Knowledge
- "Mistake Replay": every wrong answer and weak simulation decision becomes a personal practice queue.
- "Same seed challenge": daily challenge with identical parameters for all learners → fair leaderboard, explain-your-solution gallery.
- "Readiness radar": per certification blueprint domain (practice + simulation evidence) with honest pass-likelihood band.
- "Living courses": when a source (e.g. a cloud service doc) changes, affected cards show "updated" badges after admin approval.
- Trust badge on course pages: "Grounded in N authoritative sources, reviewed <date>".
