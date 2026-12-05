# P02 — Interactive Cards, Assessment & Mastery

Send with `01_GLOBAL_RULES.md`. Decisions: D4, D6. Requires P01.

## Goal
Raise each lesson from mostly passive reading to ≥50% constructive/interactive activity, with assessments tied to objectives and explanatory feedback.

## PART A — EXECUTE

### A1. Card variants (family stays the same; `variant` selects renderer + validator)
Implement a registry `frontend/src/components/cards/registry.ts` and backend `services/card_variants.py` (JSON-schema per variant for `details`, validation on save and on AI generation).

| Family | Variants to implement now | Renderer / lib |
|---|---|---|
| knowledge | `concept` (default), `visual_explainer` (step-reveal diagram), `worked_example` (steps + "why this step?" prompts), `case_study`, `concept_map` | React Flow (installed), react-markdown |
| quiz | `mcq` (default, now SHOWS `wrongAnswerExplanations` per option), `predict` (ungraded), `order_steps`, `match`, `categorize`, `fill_blank`, `short_answer` (AI rubric grading), `spot_the_error` | dnd-kit (installed) |
| action | `code_challenge` (tests run in browser), `scenario` (mini branching, XState), `build_artifact` (rubric), `sketch` | Sandpack (JS/React/HTML), Pyodide in Web Worker (Python), Monaco (installed), Excalidraw (lazy) |
| discussion | `reflection` (saved text), `debate`, `peer_review`, `ai_socratic` | existing AIWorkspace |
| power | `boss_challenge`, `flashcard_deck`, `skip_if_known` (requires pre-check) | ts-fsrs preview |

- Fix the reported bug: the "Build an Interactive Todo List" card shows `# Write your code here` with a Python comment under a JAVASCRIPT label and has no runnable preview. `code_challenge` must take `language`, `starter_files`, `tests` (hidden + visible), `solution` (server-only), and run tests client-side; server re-validates by storing the test result hash + submitted code for audit (do not trust client-only for certificate-relevant scoring: for those, run tests server-side in a sandboxed rq job using a restricted runner, or mark score as "practice only").
- Every variant: EN/AR rendering, RTL-safe (code areas stay LTR), keyboard operable, screen-reader labels.

### A2. Feedback contract (all graded variants)
Response of `POST …/attempt`:
`{ correct, score, per_option_feedback[], misconception_id?, review_card_id?, next_step: {type: "retry"|"similar_question"|"ask_ai"|"continue", target_id} , mastery_delta }`.
UI shows: correct/incorrect → why (misconception) → link back to the card that taught it → next step.

### A3. Assessment levels
- Knowledge Check (in-lesson, formative, not gating).
- **Exit Ticket** per lesson (3–5 items + confidence 1–4) → updates concept mastery.
- **Module Mastery Check** (8–12 items, interleaved, ≥1 scenario item) → gate at threshold (course/module setting). Failure → **remediation path** generated from the weakest concept: alternative explanation card + worked example + 3 new variants; retry uses different items.
- Final assessment: extend existing `CourseAssessment` to draw items by objective coverage (blueprint: every course objective ≥2 items) and support interleaving.
- Question bank: `QuestionItem` model (or reuse Card with `is_bank_item`) with objective, concept, bloom, difficulty, discrimination stats (updated nightly from attempts). Reuse `generate_quiz_variants` in `ai_service.py` to keep ≥3 variants per objective.

### A4. Concept mastery
- `learning.ConceptMastery(user, concept, p_mastery, attempts, last_seen, updated_at)` updated by rule: exponentially-weighted accuracy of last 8 attempts, confidence-adjusted (high confidence + wrong = misconception flag).
- Skip-if-known: diagnostic pre-check at course start; concepts with p ≥ 0.85 mark worked examples as optional.

### A5. Content Design System enforcement
- `QualityStandard` (knowledge app) gets machine rules: ≤120 words on card face; each Knowledge card followed within 2 cards by a constructive card; each graded item has objective + concept + bloom + per-option feedback; ≥50% of cards per lesson at ICAP constructive+.
- `quality_assurance_service` runs these rules on save/publish and on AI-generated courses; publishing is blocked on errors (warnings allowed).

### A6. Generation update
- Update course generation (`ai_service.generate_course_with_schema`, `course_generator`, `enhanced_course_generator`) to output the journey schema (modules → lessons → phased cards with variants, objectives, concepts) following the domain `lesson_recipe` (see P10 §B / P07). Keep the Arabic formatting rules already in the prompt. Validate with the variant JSON-schemas; reject and retry once on schema failure; record in `GenerationAudit`.

### Gate
Pilot courses rebuilt with variants; mastery gate + remediation works; JS code challenge runs and grades; quality rules block a deliberately bad lesson.

## PART B — THINK & EXTEND
1. Server-side code grading: compare (a) rq job + restricted Python sandbox, (b) Judge0-style isolated runner, (c) client-only practice scoring. Recommend per risk level (practice vs certificate).
2. Propose item-analysis dashboard (p-value, discrimination, distractor efficiency) for content managers and how to auto-flag bad questions.
3. Propose confidence-based marking UX that does not slow learners.
4. Identify which existing seed courses would break under the new quality rules; produce a remediation list instead of mass-regenerating.
