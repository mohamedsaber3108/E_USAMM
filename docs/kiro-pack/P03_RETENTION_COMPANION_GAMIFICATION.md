# P03 — Retention (FSRS), AI Companion, Gamification v2, Learning Analytics for learners

Send with `01_GLOBAL_RULES.md`. Decisions: D7–D11. Requires P02.

## PART A — EXECUTE

### A1. Learning events (foundation for everything after)
- `analytics.LearningEvent` (xAPI-style): `id` (uuid), `actor` (user FK), `verb` (attempted, answered, completed, mastered, reviewed, hinted, asked_ai, started_sim, decided, …), `object_type`, `object_id`, `context` JSON (course, lesson, sim session, seed, difficulty), `result` JSON (score, success, duration), `timestamp`. Indexed by (actor, timestamp), (object_type, object_id).
- Emit from: card attempts, lesson/module completion, reviews, AI companion use, simulation actions (P04).
- Never store free text from learners in events; store references.

### A2. FSRS Review system
- `pip install fsrs` (py-fsrs, MIT). Model `learning.ReviewItem(user, source_type card|concept|takeaway|missed_question, source_id, fsrs_state JSON, due_at, last_review_at, lapses, suspended)` + `ReviewLog`.
- Items are created from: lesson Key Takeaways, wrongly answered questions, concepts with low mastery.
- API: `GET /api/v1/review/today` (max N, interleaved across courses), `POST /api/v1/review/<id>/grade` (Again/Hard/Good/Easy + optional answer).
- UI: "Today's Review" on Dashboard (5–10 min), flashcard + retrieval-question modes, completion summary.
- Retention challenge: 30 days after course completion, an optional 10-item retention test; result shown on profile.

### A3. AI Learning Companion (extend existing AIWorkspace) — limits/roles come from P13B features `ai.masar.*`, `ai.grading_per_month`, `ai.model_tier`; call `entitlements.consume()`; never hard-code limits
Masar role mapping (from P13A packages): **Guide** = Explain + navigation/motivation; **Tutor** = Explain + Hint Ladder + Socratic Coach + Grader; **Career Coach** = Tutor + skill-gap & career-track planning. Role availability per user comes from feature `ai.masar.role`.
Modes: **Explain**, **Hint Ladder** (general → specific → worked step; full solution only after 2 failed attempts), **Socratic Coach** (discussion/reflection cards), **Grader** (rubric-based for short answers/artifacts).
- Context builder `services/ai_context.py`: current card, objective, concept, answer key (server-only), learner mastery, last 3 attempts; course-scoped retrieval only.
- Responses ≤120 words by default, learner language, technical terms in English.
- Every call logged (`AIUsageLog` + LearningEvent `asked_ai`), hint usage reduces XP for that item but never blocks progress.
- Use existing Bedrock routing: cheap model for hints/coach; stronger for grading.

### A4. Gamification v2 (re-wire existing models; no deletions)
- XP rules table (`gamification.XPRule`: event verb + conditions → XP), editable in admin. Default: card reveal 0; correct first-attempt retrieval +; lesson mastered +; module mastered ++; review session completed +; simulation XP from decision quality (P05); artifact rubric ≥ level 3 +.
- **Skill Tree**: per domain, nodes = concepts/skills (from `knowledge.Concept` + `ConceptRelationship`), node level from `ConceptMastery` and simulation competencies. Render with React Flow.
- **Career Track ladder** (e.g. Marketing Assistant → Campaign Specialist → Marketing Manager → Marketing Director): reuse `simulations.ProfessionProfile` / `careers` data; a level unlocks when required skills + required simulation-verified competencies are reached. UI like the "Professional Journey" card (level, %, XP, simulations, achievements, ladder with Completed/In progress/Locked).
- Achievements = proof of a specific skill (e.g. "Recovered a failing campaign", "Fixed a bug without hints", "Mastered a module on first attempt", "30-day retention"). Each badge has criteria expressed as evidence rules, not counters only.
- Streak = review streak with 1 "freeze" per week.
- Daily / Weekly challenges reuse `Challenge`/`GlobalChallenge` with new types: daily review, seeded daily simulation (P05), weekly boss challenge.
- Leaderboards: relative (±5) + weekly leagues + opt-out; simulation boards compare same seed+difficulty only.

### A4b. Discussions & collaborative learning
- `discussions.Thread(scope: lesson|module|course|simulation|program_session, prompt_card FK null, objective FK null, type: question|case_discussion|solution_share|debate, title, body, author, status, pinned)` + `Post` (threaded replies, accepted answer, reactions) + `Report` (moderation).
- Discussion cards (P02) create/attach to a thread; the lesson sidebar shows the lesson's thread count.
- Case-based discussions linked to objectives; "share your solution" for action cards (visible after the learner submits their own).
- AI helper in threads: summarize discussion, suggest a deeper question, explain a concept referenced — never posts as a learner; labeled as AI.
- Moderation: report, hide, lock, ban (permission-scoped), profanity/spam filter, rate limits; admin moderation queue (P06 notifications).
- Instructors (P10) can moderate their cohorts' threads.

### A5. Learner analytics page (extend `LearningAnalytics.tsx`)
Skills gained, strengths/weaknesses by concept, time spent, assessment results, retention score, simulation competency radar (after P05). All from aggregates.

### Gate
Review queue works daily for pilot learners; XP no longer awarded for reveals; skill tree and career ladder render from real data; companion hint ladder respects attempt rule.

## PART B — THINK & EXTEND
1. Design notification/reminder strategy (email via Gmail OAuth/SES + in-app) for reviews without spamming; frequency caps.
2. Propose team missions (async, role-based) for cohorts and how to prevent free-riding.
3. Decide whether Masar character becomes the narrator of the journey (motivational copy only, no fake urgency).
4. Propose anti-gaming rules (XP farming, answer sharing, bot behavior).
