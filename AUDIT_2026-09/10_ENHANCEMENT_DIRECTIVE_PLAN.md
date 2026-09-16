# 10 — Platform-Wide Enhancement Directive: Audit & Decision Plan

**Method:** Per the directive's Rule #1 (THINK FIRST) and #26 (decision gate), this is a
code-verified audit with a KEEP / IMPROVE / EXTEND / INTEGRATE / REFACTOR / REPLACE / ADD
classification for every area, plus reasoning. Nothing here is guessed — every claim is
traced to real files. Rule #2 (absolute preservation) governs everything: **no working
feature is removed.**

**Baseline state (verified):** `main` @ `d6cdd8b` (pushed). Frontend builds clean, backend
`check` clean, no migration drift, 118 service tests pass. Stack: Vite+React+TS, shadcn/ui
(Radix — all suggested Radix primitives already installed incl. `navigation-menu`,
`hover-card`), framer-motion, XState, TanStack Query, i18next, Monaco, recharts.

---

## The most important finding

**Much of what the directive asks to "build" already exists at a high standard.** The
directive explicitly warns against rebuilding/replacing working systems (Rules #1, #2, #27).
Verified-already-built:

- **Auth** (Login/Register/Forgot/Reset/MFA/VerifyEmail) — complete, animated, social login, i18n. → **KEEP**
- **Simulations engine** — mature multi-stage engine: Template→Phase→Session→World→Task models, guided + dynamic (AI-generated) modes, 8 experience types, 6 interfaces, a real **XState** client machine, and a ~1740-line `SimulationAIService` (world/task/event/difficulty/debrief generation). → **KEEP/EXTEND**, not rebuild.
- **Content quality / knowledge / sources** — GRADE-style `source_authority_service` + CEBMa evidence weighting + RDFLib `concept_graph_service` + `quality_assurance_service` + `KnowledgeSource`/`ContentCitation`/`QualityStandard`/`Concept` models with full bibliographic metadata + authority tiers. → **KEEP**, minor EXTEND.
- **Arabic engine** — built this project (unified `ArabicEngine`, dialect policy, quality gate, parity checker, `_ar` fields platform-wide, localized serializers). → **KEEP**; the real gap is **content population**, not architecture.
- **Design system** — shadcn/Radix + strong Tailwind token system, RTL-ready. → **KEEP**.
- **Masar character** — rich SVG system (12–14 expressions, 10 poses), global companion. → **KEEP/EXTEND**.

**So the directive's real, genuinely-missing/weak items are a much shorter list** (below).

---

## Decision table (every directive area)

| # | Area | Current state (verified) | Decision | Reasoning |
|---|------|--------------------------|----------|-----------|
| 4–5 | Arabic first-class + no bad MT | Engine built; **content 0% populated** | **EXTEND (run) + IMPROVE** | Architecture is right. Real work = run `arabic_engine backfill --all` w/ Bedrock creds + human review. No rebuild. |
| 6 | Content quality & knowledge engine | GRADE/CEBMa/RDFLib pipeline built | **KEEP + small EXTEND** | Add missing `license` field on `KnowledgeSource` (directive §6 lists it). Otherwise done. |
| 7 | Richer Course Cards | Typed `details` JSON, code sandbox, AI tutor per card; **no diagrams/tables/visualElements** | **EXTEND** | Add optional `visualElements` (chart/table/diagram/timeline) to the card `details` schema + a renderer. Additive, opt-in per card (directive: "engine decides", don't force). |
| 8,10 | Practice as a feature | **Does not exist**; closest = AIWorkspace + CodeSandbox + `/workspace` API + Simulations | **RESEARCH → ADD (justified)** | Distinct from Simulations (skill-drill vs realistic scenario). Reuse Sandbox/AI-eval infra; do NOT duplicate business logic. See "Practice decision" below. |
| 9 | Simulations realism | Mature engine, already multi-stage + dynamic | **KEEP/EXTEND** | Don't cosmetically redesign. Possible EXTEND: split `SimulationAIService` responsibilities into named sub-services (scenario/state/interaction/evaluation/feedback) behind the SAME engine — refactor for clarity, zero behavior change. |
| 11–13 | Landing audience segmentation (Individuals/Business/Gov) | **None** — single-audience | **ADD (needs your confirmation)** | This is a product/GTM decision. The platform has no business/gov backend features today, so segmentation would initially be marketing-only pages. Recommend confirming scope before building. |
| 12 | Premium nav hover/mega-menu | Flat nav; `navigation-menu`+`hover-card` primitives already installed but unused | **EXTEND** | Low-risk: wire the existing Radix primitives into Navbar for audience/solutions dropdowns. Keyboard/touch/a11y come free with Radix. |
| 14 | Sign-In redesign | Already modern/animated/complete | **IMPROVE (light)** | It's already good (contradicts "must be redesigned substantially"). Optional: split-panel branded layout + on-page language toggle. Low priority — auth is not weak. |
| 15–16 | Masar educational identity + chat background | Rich SVG char exists but **the mascot is NOT used in the actual chat** (AICoach uses a glyph) | **INTEGRATE + IMPROVE** | Highest-value Masar work: bring `MasarCharacterFull` into the AICoach chat as an ambient, non-intrusive presence with thinking/speaking/guiding states. Also: nudge copy is hardcoded US-salary/LinkedIn marketing — should be de-hardcoded/toned to "educational guide". |
| 17–18 | Evaluate provided UI repos/libraries | shadcn/Radix already the kit; framer-motion/recharts/Monaco/xyflow present | **KEEP + selective** | Radix/Ark/Park/Ariakit: **already on Radix** — no migration needed. Don't add MUI/Fluent/Carbon/Polaris/Base Web (would fracture the design system — directive §18 "avoid dependency bloat"). Borrow *patterns* (Stripe/Polaris/HIG) not code. |
| 19–20 | Global UI/UX + design-system consistency | Regime-B pages already migrated this project; tokens strong | **KEEP + spot IMPROVE** | Main inconsistency already fixed. Sweep remaining pages opportunistically. |
| 21–22 | Performance + responsive + a11y + RTL | Lazy routes, code-split, RTL central, prefers-reduced-motion | **KEEP + verify** | Verify bundle budgets after any additions; keep RTL logical props. |
| 23 | Future-proof architecture | Engine registry, event bus, localized serializers | **KEEP** | New features must register as engines / reuse serializers. |
| 24 | Admin control for new features | Admin AI + per-app admin endpoints exist | **EXTEND per feature** | Any new feature (Practice, card visualElements, sources) must ship real admin controls. |

---

## Practice — the one genuinely-new feature (research conclusion)

**Verdict: ADD, justified — but as a thin feature reusing existing infra, not a new silo.**

- It is distinct from Simulations (directive §10): Practice = repeatable skill drills; Simulation = one realistic scenario with consequences.
- It is distinct from Course action-cards (those are tied to a course's linear flow).
- Value-add: a standalone `/practice` hub of exercises (coding, case analysis, marketing/UX problems) with retry-to-mastery, filtered by skill/difficulty — a study surface that doesn't exist today.
- **Reuse (no duplication):** the existing `/workspace/*` AI-evaluation endpoints, `CodeSandbox`, `AIWorkspace`, gamification XP, and the localized-serializer + engine patterns. A `PracticeProblem` model + a thin viewset + a page — most logic already exists.
- **Preservation:** adds only; touches nothing existing.

---

## Recommended execution order (additive, zero-regression)

**Phase A — high value, low risk, no decision needed (I can do now):**
1. Masar INTEGRATE: put `MasarCharacterFull` into the AICoach chat as ambient presence with thinking/speaking states (non-intrusive, a11y-safe). De-hardcode the US-centric nudge copy → educational-guide tone, bilingual.
2. Navbar EXTEND: wire the already-installed Radix `navigation-menu`/`hover-card` into a premium "Solutions" dropdown shell (keyboard/touch/a11y built-in).
3. Card EXTEND: add optional `visualElements` (chart/table/diagram) to the `details` schema + a renderer (recharts already present); opt-in per card.
4. Knowledge EXTEND: add `license` field to `KnowledgeSource` (+ migration + admin).

**Phase B — needs your confirmation (product decisions):**
5. Audience segmentation (Individuals/Business/Gov) — confirm scope: marketing pages only, or backend features too?
6. Practice feature — confirm you want the standalone `/practice` hub (I'll build it reusing workspace/sandbox).
7. Sign-In split-panel redesign — confirm (current one is already solid; low priority).

**Phase C — operational (needs live creds/infra, not code):**
8. Run `arabic_engine backfill --all` + human-review flagged jobs.
9. Run `validate_models` against the live Bedrock account.
10. Confirm RQ worker + scheduler running in prod.

**Simulations §9:** KEEP as-is functionally; optional internal refactor of `SimulationAIService` into named sub-services only if we touch it — deferred (it works; refactoring a 1740-line working engine for aesthetics violates zero-regression priorities unless there's a concrete need).

---

## What I will NOT do (per Rules #2, #27)
- Not rebuild auth, simulations, the knowledge/QA pipeline, the Arabic engine, or the design system — all verified strong.
- Not add MUI/Fluent/Carbon/Polaris/Base Web — would fracture the shadcn/Radix system.
- Not delete any Masar component, Sandbox, Card type, Bundle, Simulation, or AI capability.
- Not cosmetically churn working pages.

---

## Immediate next step
I will proceed with **Phase A** (items 1–4) now — they are additive, reversible, need no product decision, and deliver the highest UX value (Masar-in-chat, premium nav, richer cards, source licensing). For **Phase B**, tell me: (a) Practice hub yes/no, (b) audience-segmentation scope, (c) whether the sign-in redesign is wanted. Phase C is yours (creds/infra).
