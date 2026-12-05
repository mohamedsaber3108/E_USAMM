# P10 — Diplomas & Training Programs + Domain Lesson Recipes

Send with `01_GLOBAL_RULES.md`. Decision D13. Requires P02.

## PART A — EXECUTE

### A1. Program model
`programs.Program(kind diploma|training, title/_ar, description/_ar, outcomes (objectives), level, duration, price via existing pricing, status, certificate_template, completion_rules JSON)`; `ProgramItem(program, item_type course|simulation|session|assignment|capstone, ref id, order, required, unlock_rule)`; `ProgramEnrollment` + progress materialization. Bundles remain the commercial wrapper (a bundle may point to a program).

### A2. Diploma (self-paced path of courses, 4C/ID)
- Courses act as "task classes" of increasing complexity; each course ends with a whole-task capstone (often a simulation scenario).
- Final diploma capstone: cross-domain simulation or real project with rubric; diploma certificate requires all required items + capstone + ≥1 simulation-verified competency set.

### A3. Training Program (instructor-led, offline or live)
- Sessions: date/time/location or link, instructor, pre-work (lessons/cards), in-session materials, post-session practice + spaced review items auto-created, attendance (manual/QR), assignments graded by instructor with rubric (AI pre-grade suggestion optional), discussions per session.
- Instructor role (permission-scoped) with a lightweight instructor view: roster, attendance, grading queue, cohort analytics.
- Completion requirements configurable: attendance %, assignments passed, final assessment.

### A4. Domain lesson recipes
`Domain.lesson_recipe` JSON used by generation, Content Studio defaults and quality checks:
- Programming: predict output → worked example with execution trace → code_challenge with tests → spot_the_error.
- Business/Management: decision dilemma → framework + case_study → scenario → build_artifact (rubric).
- Engineering/Science: predict system behavior → visual_explainer + equation + worked example → simulation (stocks_flows/queue) → mixed problems.
- Marketing/Design: compare two examples → principle + real examples → build_artifact (campaign/persona) + sketch → simulation pack.
- Languages/Soft skills: dialogue situation → models + common mistakes → ai_socratic role-play → flashcard_deck.
Kiro must map every existing `Domain` to a recipe (propose new recipes where none fit) and record in ADR.

### Gate
One diploma (3 courses + capstone simulation) and one training program (3 sessions) run end-to-end with certificates; recipes applied in generation and Studio defaults.

## PART B — THINK & EXTEND
1. Live session integration options (Google Meet/Zoom links only vs embedded) — no heavy video infra now.
2. Cohort features (cohort leaderboard, team missions from P05) for training programs.
3. How university/company partners could co-brand a diploma certificate.
