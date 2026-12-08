# P17 — Card Experience Engine: every card is a complete, animated, bilingual experience + guided course path

Send with `01_GLOBAL_RULES.md` + `07_CONSISTENCY_AND_OWNERSHIP.md`. Builds ON P01 (player, one card at a time) and P02 (card families/variants registry). It adds a new *inside-the-card* layer; it does not replace families, variants, scoring or mastery.

## 0. Starting point (from code + earlier phases)
- `courses.Card` types: knowledge, quiz, action, discussion, power; content is mostly text blocks shown in a fixed layout (title / body / extra). P02 adds variants (`visual_explainer`, `worked_example`, `concept_map`, `code_challenge`, …) with JSON-schema `details`.
- Installed and reusable: framer-motion (Motion), React Flow (`@xyflow/react`), recharts, dnd-kit, Monaco, XState, i18next (EN/AR, RTL), Radix/shadcn, Tailwind tokens.
- Missing: a way to tell an idea **step by step with motion** (whiteboard-style, elements moving point to point), a shared "card grammar" that AI must follow, guaranteed EN/AR parity, and a guided path with an optional explore mode.

## 1. Learning-science rules the engine enforces (the "why")
Mayer's multimedia principles: coherence (cut extraneous material), signaling (cue the essential organisation), redundancy (avoid narrating the same on-screen text); segmenting (learner-paced steps instead of one continuous animation); spatial & temporal contiguity (labels next to the thing, words in sync with motion); pre-training (key terms before the process); personalization (conversational tone). Plus retrieval practice inside the card, worked→faded examples (P02), and "predict before reveal".
Inspiration for format: step-through animated diagrams like *designed-to-scale* (system design taught as diagrams you step through) — **we copy the method, never its visuals or text.**

## 2. PART A — EXECUTE

### A1. Card = Scene of Beats (new optional layer, backwards compatible)
- New JSON field on Card (or `CardExperience` 1:1 model if preferred): `experience` = `{ version, layout, beats[], assets[], glossary_terms[], a11y }`. Cards without `experience` render exactly as today.
- **Beat** = one learner-paced step: `{ id, block, text: {en, ar}, narration?: {en, ar}, duration_hint, check?, reveal_rule }`. 3–9 beats per card. Navigation: Next / Back / Replay beat / Autoplay (opt-in) / scrubber; keyboard ←/→/Space; progress dots.
- **Block library** (each = React component + JSON-schema + AI-generation template + EN/AR test):
| Block | What it does | Tech (all MIT unless noted) |
|---|---|---|
| `explainer_canvas` | whiteboard scene: shapes, icons, arrows, labels; per beat add/move/highlight/draw elements; tokens travel point→point along paths (requests, money, data, messages) | SVG + Motion (installed) for tweens & path animation; rough.js for hand-drawn look; perfect-freehand for pen strokes; "draw-on" via `pathLength` |
| `step_diagram` | system/process diagram that evolves per beat (add node, split, fail, scale) | React Flow (installed) + Motion |
| `code_walkthrough` | code that morphs between steps with focus lines & annotations | Code Hike (MIT) patterns / Shiki + shiki-magic-move; Monaco for edit |
| `math_plot` | draggable points, sliders, live functions | Mafs (MIT) |
| `data_story` | chart that reveals series/annotations step by step | Recharts (installed) |
| `what_if_slider` | tiny deterministic model (e.g. price ↔ demand, cache hit ↔ latency) learner manipulates | Motion + shared formula engine from P04 |
| `predict_reveal` | learner commits a prediction, then the animation shows the truth | Motion + P02 feedback contract |
| `compare_split` | before/after or A vs B with draggable divider | Motion |
| `timeline` / `process_flow` | ordered events, branches | Motion |
| `hotspot_image` | click regions with explanations (UI critique, anatomy of a page) | SVG overlay |
| `analogy_bridge` | everyday analogy on one side, technical concept on the other, links animate | Motion |
| `character_moment` | short animated USAM mascot/character reaction or mini dialogue (own original character) | Rive runtime (MIT; editor export needs Rive plan) or Lottie (`lottie-react`, MIT) |
| `micro_check` | 1-question retrieval check between beats (ungraded or graded) | P02 quiz variants |
| `sketchnote_summary` | end-of-card visual summary auto-built from the beats | SVG + rough.js |
- **Renderer contract:** blocks receive `beatIndex` and must be pure/deterministic (same spec → same frames), respect `prefers-reduced-motion` (crossfade instead of motion), never block navigation, lazy-load heavy libs, ≤ 60 KB gz per block where possible, 60 fps target on mid-range Android.

### A2. Scene Spec DSL (what AI generates — data, not code)
- AI never writes React/JS for cards. It writes a **validated JSON scene spec**:
  `elements[]` (id, kind: box|circle|icon|text|token|arrow|group|image, position on a 12×8 grid, style token, label {en, ar}) and per beat `ops[]`: `add`, `remove`, `move(to|alongPath)`, `highlight`, `pulse`, `draw`, `label`, `connect`, `camera(zoom|pan)`, `group`, `emitTokens(from,to,count)`.
- Validator: schema, max elements (≤ 24), max ops per beat (≤ 8), every element referenced exists, no overlap of labels (layout check), contrast tokens only, both languages present, text length limits.
- Grid + style tokens come from the design system (P11) → every generated scene looks USAM-made, consistent, and on-brand.
- **Icon set:** an open-source icon library already compatible with the stack (e.g. Lucide, ISC) + USAM custom illustrations; no third-party brand logos.
- Admin **Scene Studio** (`/admin/cards/:id/experience`): beat list, live preview EN|AR side by side, drag elements on the grid, op timeline per beat, "regenerate this beat", "simplify", validator panel. Do not use GSAP in this studio (its no-charge license restricts no-code animation builders — verify before any GSAP use); use Motion.

### A3. Card Grammar (rules file every generator and author follows)
Create `docs/content/CARD_GRAMMAR.md` (human-readable) + `backend/services/card_grammar.py` (machine checks used by `quality_assurance_service` and P16 Quality Bar):
1. One idea per card; title states the idea, not the topic.
2. Open with a hook beat (question, surprising fact, tiny story, or predict prompt).
3. 3–9 beats; ≤ 25 words EN per beat (AR ≤ 30 words); one visual change per beat (segmenting).
4. Key terms pre-trained before the process beat; each term has EN+AR glossary entry.
5. Words sit next to what they describe; narration never reads on-screen text verbatim (redundancy).
6. Every 2–3 beats an active moment: predict, drag, choose, slider, micro-check.
7. At least one concrete example; local (Egyptian/MENA) example when relevant (P16 `local_case`).
8. End with a 1-line takeaway + sketchnote summary + "where you'll use this".
9. Misconception beat when the concept has a known misconception (P16 assets).
10. Accessibility: alt text per element, captions for narration, keyboard path, reduced-motion variant.
11. No decorative animation: every motion must show a change, cause→effect, flow, or comparison.
12. Visual vocabulary consistency per course (same shape = same meaning across cards: e.g. cylinder = database, token colour = request type).
Lesson-level rules: phase mix (P01 phases), alternate representations across consecutive cards, never 3 text-only cards in a row, interleave review cards of earlier concepts.

### A4. Bilingual parity system (EN/AR quality is a hard requirement)
- **Single source of structure:** one scene spec, two text tracks. Arabic is generated *natively* from the same outline and glossary — not by translating finished English sentences — then cross-checked.
- **TermBase** (`knowledge.Term`: en, ar, ar_variants, definition_en/ar, keep_english_in_parentheses bool, domain, notes). Generators must use TermBase terms; new terms go to review. Default style: Modern Standard Arabic, friendly, technical terms followed by the English term in parentheses on first use.
- **Parity checks (automated, blocking at publish):** same number of beats/elements/labels; meaning equivalence via back-translation + LLM judge score ≥ threshold; glossary compliance; length ratio AR/EN within 0.8–1.5; numbers/units/code identical; no untranslated strings; bidi correctness (`<bdi>`/`dir="auto"` for mixed tokens, code & formulas LTR, numerals policy consistent).
- **RTL scene mirroring:** each scene declares `mirror: auto|never`. Flows/timelines mirror in AR (right→left); charts, code, math, maps never mirror; the validator renders both and checks no label collision.
- **Arabic typography tokens:** Arabic-first font pairing, larger line-height for Arabic, no letter-spacing on Arabic, minimum 16px body.
- **Learner controls:** language toggle per card (instant, keeps beat index), "show English term" hover, side-by-side mode for bilingual learners.
- Human review sampling on AR (P16 gate 9) with a dedicated Arabic reviewer role.

### A5. Narration & captions (optional, entitlement-controlled)
- TTS narration per beat in EN and AR from the existing AWS account (e.g. Amazon Polly neural voices — verify Arabic voice availability and pricing at adoption), cached as audio assets; captions always shown; beat timing syncs to narration (temporal contiguity).
- Feature key `cards.narration` (P13B), default on for paid plans; free tier text-only.

### A6. Guided Path + Explore Mode (course navigation)
- **Guided Path (default):** the designed sequence (P01 journey + P02 mastery + P14 practice + interleaved review) shown one card at a time; next card unlocks after the current card's completion rule (view all beats, or pass its micro-check). Soft gate: "Skip" allowed only on `skip_if_known` cards or after a pre-check.
- **Explore Mode:** a map/grid of all cards in the course (modules → lessons → cards, status icons). Learner may open any card. Opening out-of-order marks it "explored", not "completed" for mastery unless its checks are passed.
- **Return to Path:** persistent pill "Back to your path — next: <card>" that resumes the recommended sequence; the engine reorders remaining steps if explored cards were mastered.
- **Path sources:** designer order + adaptive insertions (remediation from P02, spaced review from P03, practice from P14, simulation checkpoints from P05). Admin can set per course: strict / soft / open navigation.
- **Session shape:** "Today's path" (≈15–25 min) bundling the next cards + 1 review + 1 practice; finish screen with sketchnote of what was learned.

### A7. Data & API
- Additive migrations: `Card.experience` JSON (nullable), `CardBeatProgress(user, card, beat_index, completed_at, interactions JSON)`, `knowledge.Term`, `CourseNavigationPolicy(course, mode)`.
- API: `GET /api/v1/courses/<slug>/path/next`, `GET …/path/map`, `POST …/cards/<id>/beats/<i>/complete`. Learning events (P02/P09) per beat interaction → analytics: drop-off beat, replays, time per beat → content repair signals.

### A8. Performance, accessibility, QA
- Lazy-load blocks; preload next card's assets; SVG over canvas by default; low-end mode (static frames with step captions).
- Playwright visual regression per block in EN and AR (LTR/RTL), reduced-motion snapshots, keyboard navigation tests, axe accessibility scans.
- Content analytics: beats with high replay or drop-off → flagged in Scene Studio.

### A9. Entitlements (P13B registry)
`cards.narration`, `cards.explore_mode` (free: guided only + map view of current module; paid: full explore), `cards.bilingual_side_by_side`. Never gate the core learning content of a purchased course.

### Gate
≥ 8 blocks live; 3 pilot lessons rebuilt as beat scenes (one technical: e.g. caching/load balancing; one business: e.g. unit economics with `what_if_slider`; one soft-skill: e.g. negotiation with `character_moment` + `predict_reveal`); parity checks pass in EN/AR; guided path + explore + return-to-path work; Playwright EN/AR snapshots green.

## 3. PART B — THINK & EXTEND
1. Pre-rendered video explainers: Motion Canvas (MIT, TypeScript code-driven animation + editor) for flagship lessons; Remotion requires a company licence for organisations above 3 people — evaluate cost before use.
2. Collaborative whiteboard for instructor-led sessions (P10): Excalidraw (MIT) is preferred; tldraw needs a commercial licence key in production.
3. Learner-made sketchnotes (draw your own summary; AI feedback) as a generative-learning activity.
4. "Explain it back" voice beat: learner explains the diagram, AI checks against the beat spec.
5. Design inspiration library for the design team (owner's list: minimal.gallery, kage.design, appshot.gallery, component.gallery, getdesign.md, styles.refero.design, jiro.build) — references only; produce our own `DESIGN.md` (P11) that AI generators read, in the spirit of getdesign.md.
