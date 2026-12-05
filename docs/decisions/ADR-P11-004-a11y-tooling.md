# ADR-P11-004: Accessibility tooling

Status: proposed (default taken, owner may change). Date: 2026-12-05.

## Context
P11 A4 asks for WCAG 2.2 AA checks with axe-core in Playwright. There is no axe package, no Playwright (ADR-P09-004) and no `eslint-plugin-jsx-a11y` in `frontend/package.json`. Skip link, route focus and reduced motion are already built and tested.

## Options
1. Playwright plus `@axe-core/playwright`. Not possible in slice 1.
2. `axe-core` run inside vitest and jsdom on rendered pages. Catches missing labels, roles, names, duplicate ids. Cannot judge colour contrast or layout.
3. Only `eslint-plugin-jsx-a11y`. Static, cheap, noisy on a 161-error ESLint baseline.

## Decision
Options 2 and 3 together. `axe-core` (MPL-2.0) as a dev dependency, recorded in `docs/decisions/DEPENDENCIES.md` with version, licence, reason and alternatives; chat-3 reads the lock diff. `jsx-a11y` rules start as warnings so the ESLint baseline does not grow errors. Contrast is checked by hand with the token pairs listed in TOKENS.md until a browser runner exists.

## Consequences
- A real but partial gate. The test file says what it cannot see.
- Move to option 1 when ADR-P09-004 conditions are met; keep the vitest checks as the fast layer.
