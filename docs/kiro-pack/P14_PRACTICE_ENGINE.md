# P14 — Practice Engine v2: hundreds of generated, auto-graded, adaptive practice items in every domain

Send with `01_GLOBAL_RULES.md` + `07_CONSISTENCY_AND_OWNERSHIP.md`. Requires P02 (variants, mastery), P13B (entitlements). Works side by side with P04/P05 simulations (see §1).

## 0. What exists today (verified in code)
- App `backend/api/practice/`: `PracticeProblem` (title/prompt bilingual, `problem_type` coding|written|conceptual, `difficulty`, `language`, `starter_code`, `expected_output`, `evaluation_guidance`, `solution`, `tags`, links to `Domain`/`Course`/`Card`, `xp_reward`) and `PracticeAttempt` (`submission`, `output`, `score`, `passed`, `feedback`, `evaluation`, `xp_awarded`).
- `views.py`: every submission is scored by the LLM (`ai_service` `_evaluate`), XP = `xp_reward × score/100` via gamification service. For coding problems the **client sends the program output**; there are no tests and no server-side execution.
- Frontend `pages/Practice.tsx` (~350 lines): list + solve UI.
- Problems are hand-authored, one fixed instance each; no parameterization, no difficulty calibration, no adaptive selection, no spaced re-practice, no item analytics.
**Defects to fix:** LLM-only scoring (non-deterministic, gameable), trusting client output, XP proportional to an LLM score, no protection against answer sharing, no scale.

## 1. Positioning (no conflict with simulations)
| | Practice Engine (this file) | Simulation Engine (P04/P05) |
|---|---|---|
| Purpose | **Part-task deliberate practice** of discrete skills: many short reps, instant precise feedback | **Whole-task** complex decisions over time in a dynamic world |
| Unit | Item (1–10 min) generated from a template with parameters | Scenario run (20–90 min) |
| Grading | Deterministic first (tests, numeric tolerance, equivalence), rubric/AI only for open text | Evidence rules + rubrics on decisions |
| Adaptivity | Elo per concept, target success 70–85%, spaced & interleaved | Difficulty profiles, scaffolding fading |
| Shared | `knowledge.Concept`, `ConceptMastery`, `LearningEvent`, competency tags, FSRS, entitlements, XP rules | same |
Links: simulation debrief recommends practice sets for weak competencies/concepts; practice mastery on prerequisite concepts unlocks higher simulation difficulty; workspace tasks inside simulations may reuse practice item templates (same graders). 4C/ID: practice = part-task practice, simulation = whole task.

## 2. PART A — EXECUTE

### A1. Data model (additive; legacy `PracticeProblem` keeps working as a "static template")
- `ItemTemplate`: `code`, `family` (see A2), `title/_ar`, `stem_template/_ar` (Jinja-like with params), `param_schema` (JSON: ranges, choices, constraints, generators), `generator_code` (sandboxed Python with whitelisted libs — `random` seeded, `sympy`, `pandas` small — run server-side only), `answer_spec` (how to grade: tests, numeric tolerance, expression equivalence, regex, SQL result set, JSON schema, rubric id), `hints` (ladder), `worked_solution_template`, `concepts` M2M, `competencies` list, `bloom_level`, `estimated_seconds`, `languages` (for coding), `domain`, `course`/`lesson` optional, `status` draft|review|published|retired, `version`, `source_citations` (P15).
- `ItemInstance`: `template`, `template_version`, `seed`, `params` JSON, `rendered_stem/_ar`, `answer_key` (server-only, encrypted at rest optional), `difficulty_elo` (instance inherits template rating + param adjustments), `created_at`. Instances generated lazily per learner (deterministic by `hash(user, template, attempt_no)`), so two learners rarely see the same numbers → anti-cheating.
- `PracticeSet`: curated or dynamic sets (daily drill, skill sprint, exam prep blueprint, interview prep, boss set) with selection rules.
- `PracticeSession` + `PracticeAttemptV2` (instance, submission, deterministic results JSON, rubric/AI evaluation JSON, score, correct, hints_used, time_spent, confidence, idempotency key). Old `PracticeAttempt` kept; adapter shows history together.
- `LearnerSkillRating(user, concept, elo, attempts, updated_at)` and `ItemStats(template, attempts, p_correct, avg_time, discrimination, hint_rate, last_calibrated)`.

### A2. Item families (implement graders first, then templates)
| Family | Domains | Grading (deterministic first) | Runtime |
|---|---|---|---|
| `code_function` (write a function) | programming | hidden + visible unit tests, property-based tests (Hypothesis for Python / fast-check for JS) | server runner (A4); browser preview via Pyodide/Sandpack |
| `code_debug` (fix the bug) | programming | tests that fail before / pass after; diff size limit | same |
| `code_refactor` | programming | tests + metrics (complexity/length) + rubric | same |
| `code_trace` (predict output) | programming | exact output match | none |
| `sql_query` | data, backend | result-set equality on seeded DB (order-insensitive unless ORDER BY required) | sql.js in browser + server SQLite check |
| `regex` / `data_wrangle` (pandas) | data | expected output frames / matches on hidden datasets | Pyodide + server |
| `numeric_calc` | finance, marketing (ROAS, CAC, LTV), statistics, engineering, accounting | numeric tolerance (abs/rel), units check | server (Python/SymPy) |
| `expression` | math, physics, engineering | symbolic equivalence (SymPy) | server |
| `chart_read` | data literacy, business | generated chart from seeded data; numeric/choice answer | server renders data; Recharts client |
| `mcq_param` / `multi_select` | all | answer key; distractors generated from known misconceptions | none |
| `order_match_categorize` | all | exact/partial credit | dnd-kit |
| `case_micro_decision` | business, management, marketing, HR | choice + justification; choice graded by key, justification by anchored rubric | AI rubric |
| `writing_task` (email, ad copy, memo, prompt) | marketing, communication, AI literacy | rubric (anchored levels) + checklists (length, required elements) | AI rubric + deterministic checks |
| `estimation_fermi` | consulting, product | log-scale tolerance band + reasoning rubric | server + AI rubric |
| `diagnosis_logs` | IT ops, security, support | identify root cause from generated logs/clues (key) | server generator |
| `design_critique` | UX/UI | identify issues in a generated mock (hotspots key) + rubric | client hotspots |
| `flashcard_recall` | all | self-grade + FSRS | P03 |
Every family has: generator contract, grader contract, hint ladder, worked solution, misconception catalogue, bilingual rendering, accessibility.

### A3. Template generation pipeline ("hundreds of items")
1. Admin or AI agent (P08 tool `draft_practice_templates`) proposes templates from course objectives/concepts and the knowledge base (P15, with citations).
2. Validator (rq job): render 50 seeds → for each: reference solution passes all tests; **mutation check** (5–10 mutated wrong solutions must fail ≥1 test — tests are strong enough); no duplicate stems (similarity < threshold); params respect constraints; answer unique; bilingual render ok; reading level and length checks; no copyrighted text copied (overlap check vs sources).
3. Difficulty estimate (initial Elo from features: steps, concepts, bloom) → refined from real attempts nightly (`ItemStats`).
4. Human review queue (content manager) → publish. Target per course: ≥ 10 templates per objective × parameter space ≥ 50 instances each → thousands of distinct items.
5. Retire/repair: auto-flag items with p_correct < 0.15 or > 0.97, negative discrimination, high hint rate, many reports.

### A4. Secure code execution (server-authoritative)
- Browser runs (Pyodide/Sandpack) are for instant feedback only. **Scored** attempts run on the server in an isolated runner service: evaluate self-hosted Judge0 CE or Piston as a separate container (verify license at adoption; never vendor its code), resource limits (CPU, memory, time, no network, read-only FS), rq queue, results stored with hashes.
- Supported first: Python, JavaScript/TypeScript, SQL; then Java, C#, C++ by demand.
- Never return hidden tests or answer keys to the client; return per-test pass/fail with safe messages.

### A5. Adaptive engine
- Elo per concept for learner and item (learner answer = "match" learner vs item; K-factor decays with attempts).
- Selection: choose next item with predicted success 0.70–0.85 (desirable difficulty), interleave 2–3 related concepts, avoid same template within N items, add due FSRS reviews, honor learner's goal (exam prep / interview / course).
- Mastery update feeds `ConceptMastery` (P02) with weight lower than lesson exit tickets; competency evidence (P04) gets "practice" source with low weight.
- Worked → faded → independent progression for low-Elo learners (expertise reversal: skip worked steps for high-Elo).

### A6. Practice modes (UI `/practice` rebuilt; legacy list kept as "Library" tab)
- **Daily Drill** (10 min mixed, streak-eligible), **Skill Sprint** (one concept until mastery), **Course Practice** (from lesson/module, linked in the Player), **Exam Prep** (timed mock from a Certification Blueprint, P15 §A5), **Interview Prep** (coding + case + behavioral rubric), **Fix-the-bug Friday**, **Boss Set** (mixed hard), **Kata Ladder** (ranked levels like belts), **Challenge of the Day** (same seed for everyone → fair leaderboard).
- Item screen: stem, workspace (editor/inputs), run/preview, submit, hint ladder (counts usage), "explain your solution" box (self-explanation, optional rubric), feedback with misconception + link to the teaching card + worked solution after success or after N attempts, "similar item" button, confidence 1–4.
- After solving: solution gallery (others' accepted solutions, anonymized, opt-in) + "compare with expert".
- Analytics for learner: Elo per concept, accuracy, speed, streak, weakest concepts, suggested sprint.

### A7. Gamification & XP (via P03 rules; no parallel system)
XP from: correct on first try × difficulty, improvement streaks, completing sprints/mastery, kata promotions; zero XP for revealed solutions; reduced XP with hints. Achievements: "100 bug fixes", "SQL black belt", "Zero-hint week". Leagues use same rules as P03.

### A8. Admin: Practice Studio (`/admin/practice`)
Template editor (stem with params, live preview across seeds, answer spec, tests editor, hints, worked solution), validator report, bulk generate from objectives (AI), review queue, item analytics (p, discrimination, time, hint rate, reports), retire/repair, sets builder, blueprint mapping, permissions `practice.*` in P06 catalogue.

### A9. Entitlements (P13B features — add to registry)
`practice.items_per_day`, `practice.families` (list), `practice.server_grading`, `practice.exam_prep`, `practice.interview_prep`, `practice.ai_review` (consumes `ai.grading_per_month`), `practice.solution_gallery`. Seed values in P13A §1.1 addendum.

### A10. Tests
Generator determinism (same seed → same instance); grader correctness per family; mutation-check pipeline; runner sandbox escape tests (network, fork bomb, file write, long loops); hidden tests never leak in API; Elo convergence on simulated learners; selection respects 70–85% band; legacy problems still solvable; entitlement limits.

### Gate
≥ 3 families live (code_function Python/JS, numeric_calc, mcq_param) with ≥ 300 validated instances for the pilot courses; server grading authoritative; adaptive daily drill works; studio can generate, validate and publish a template.

## 3. PART B — THINK & EXTEND
1. Runner choice ADR: Judge0 CE vs Piston vs custom Firecracker/gVisor — security, ops cost, languages, license.
2. Plagiarism/similarity detection for code submissions (token-based) for exam-prep mode.
3. Voice mode for language/communication practice (speech-to-text) — cost/privacy.
4. "Practice from mistakes": generate targeted items from a learner's wrong answers and simulation debriefs automatically.
5. Partnerships: employer-sponsored practice sets (B2B) using the same engine.
