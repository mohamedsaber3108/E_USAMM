# P11 — UX, Design System, Accessibility, RTL (continuous; apply in every phase, final pass here)

Send with `01_GLOBAL_RULES.md`.

## PART A — EXECUTE
1. **Design tokens doc** `frontend/src/design/TOKENS.md` extracted from current CSS variables/Tailwind config: colors (light/dark), gradients, typography scale (Arabic + Latin fonts), spacing, radii, shadows, motion durations/easings. All new learner and admin components use tokens only.
2. **Landing page** (from earlier UX review), implemented through the CMS sections of P07: larger hero headline with gradient emphasis, bigger floating hero card visual, stats strip with count-up on scroll and consistent background transition from the dark hero, unified category card styles, stronger hover states on card types, visible footer logo, fixed raw i18n keys. No layout shift; LCP < 2.5s on 4G.
3. **Learner surfaces**: new Player, Review, Simulation command center, Debrief, Skill Tree, Career ladder — consistent card system, motion that explains state changes (not decorative), reduced-motion fallback.
4. **Accessibility**: WCAG 2.2 AA — contrast, focus rings, keyboard paths for all card variants and simulation controls, ARIA live for feedback, form labels, skip link; axe-core checks in Playwright.
5. **RTL**: logical CSS properties (`ms-/me-`, `start/end`), mirrored icons where directional, numbers/code/charts LTR inside RTL; screenshot tests EN/AR for key pages.
6. **Performance**: lazy-load Monaco/Sandpack/Pyodide/Excalidraw/React Flow/Recharts per route; code splitting; image optimization; bundle budget in CI.
7. **Empty/error states** with helpful next actions everywhere; no "coming soon" text in public UI.

## PART B — THINK & EXTEND
1. Propose a small motion language (3–4 patterns) tied to learning events (correct answer, mastery, level up, simulation shock).
2. Propose an onboarding tour (driver.js installed) for the new Player and the simulation command center.
3. Audit all pages for consistency and list the top 15 fixes by impact/effort.
