# ADR-P17-003: Block renderer contract and dependencies

Status: proposed (default taken, owner may change). Date: 2026-12-05.

## Context
The P02 registry (`frontend/src/components/cards/registry.ts`, branch `eusam/feat-p02-card-renderers`) maps `type:variant` to one component with props for one choice and one text box. Beats need a beat index, a completion call and a language toggle. ADR-P11-001 allows no new animation library and wants token durations and reduced-motion forms. ADR-P09-004 defers Playwright. The pack lists libraries that are not installed (rough.js, perfect-freehand, Mafs, shiki, Rive, Lottie).

## Decision
1. Keep the registry. When the public card has `experience`, `getCardRenderer` returns `ExperienceCard`. That component owns the beat state and renders one block per beat. Existing renderers and their props do not change.
2. A block receives `spec`, `beatIndex`, `lang`, `reducedMotion`. It is pure: the same input gives the same output. It never blocks navigation. It is lazy-loaded.
3. Slice 1 uses only installed packages: `framer-motion`, `@xyflow/react`, `recharts`, `lucide-react`, plain SVG. No new dependency.
4. Any later package needs a `DEPENDENCIES.md` entry (name, version, licence, why, alternatives) and an owner yes. GSAP is not used. Remotion and tldraw need a licence check first.
5. Tests are vitest with jsdom. A test file says what it cannot prove: layout, contrast, 60 fps. Playwright snapshots move to slice 2.
6. Size budget of 60 KB gzip per block is a target, checked by hand in slice 1.

## Consequences
- `ExperienceCard` is the only new entry point in `LearnPlayer`.
- The "hand-drawn" look from rough.js is not in slice 1.
- Reduced motion has one shared helper; blocks do not read the media query themselves.
