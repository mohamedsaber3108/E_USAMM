# ADR-P09-004: Playwright and the synthetic runner

Status: proposed (default taken, owner may change). Date: 2026-12-05.

## Context
P09 A1 and A2 and P11 A4/A5 call for Playwright journeys, screenshot tests and a production synthetic runner. Nothing exists: no config, no package. Browser downloads are large, the host disk is 95-96% full, memory is low, and the CI jobs currently end with 0 steps (TST-04). A workflow change cannot be uploaded.

## Options
1. Add Playwright now. Likely to fail on disk and RAM, cannot run in CI.
2. Use vitest with jsdom and axe-core for checks that need no real browser (ADR-P11-004), and defer Playwright.
3. Run Playwright only from a laptop or a separate runner owned by the owner.

## Decision
Option 2 in slice 1. Plan Playwright for slice 2 once: disk is freed, CI runs again (or a local gate is accepted as policy), and a staging host exists. The synthetic runner will be an rq job that uses plain HTTP checks first (status, time, raw i18n key text in the HTML); the browser part comes after.

## Consequences
- No contrast or layout checks in slice 1; jsdom cannot judge them. The tests say so.
- No screenshot tests for RTL yet. The RTL guard (plan T11) covers class names only.
