# ADR-P11-001: Motion language

Status: proposed (default taken, owner may change). Date: 2026-12-05.

## Context
P11 PART B item 1. Motion tokens already exist: `frontend/src/styles/motion-tokens.css` and `.json`, `frontend/src/lib/motionTokens.ts`, `lib/motion.ts`, `lib/pageTransition.ts`, tests `motionTokens.test.tsx`, `ReducedMotion.test.tsx`. Tailwind exposes `duration-hover/dialog/sidebar` and two easings. `index.css:319` has a reduced-motion rule.

## Decision
Keep those tokens. Name four patterns on top of them and nothing else:
1. Confirm: a short change on the element that was acted on (correct answer, saved).
2. Progress: a number or bar moves to its new value (mastery, XP, level up).
3. Enter and leave: panels, dialogs, page changes (already in `pageTransition`).
4. Alert: one slow, single pulse for a shock or warning (simulation event).

Each pattern has a reduced-motion form that changes state with no movement (colour or text only). New components must use a token, not a literal number.

## Consequences
- No new animation library. `framer-motion` and `react-confetti` stay as installed.
- Looping decorative animation (`float`, `pulse-glow` in `tailwind.config.ts`) is not part of the language and is listed as debt in TOKENS.md (plan T9).
