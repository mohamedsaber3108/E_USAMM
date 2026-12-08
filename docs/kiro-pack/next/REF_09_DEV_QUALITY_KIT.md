# 09 — Engineering Quality Kit for Kiro (how to build, test and review every phase)

Owner-supplied references, adapted (all MIT; verify at adoption). These govern *how* Kiro works, not product features.

## 1. Workflow discipline (inspired by obra/superpowers)
Adopt as Kiro steering rules (`.kiro/steering/workflow.md`):
1. Brainstorm/clarify → short design note before code (ADR for Part B items).
2. Isolated branch per phase task; confirm green test baseline first.
3. Written plan: small tasks with file paths and verification steps.
4. Test-driven: failing test → code → refactor.
5. Self-review against the plan, issues by severity; then human review.
6. Verification before completion: run tests, migrations check, lint, typecheck; never claim done without evidence.
7. Systematic debugging: reproduce → isolate → hypothesis → fix → regression test.

## 2. E2E & visual tests (inspired by currents-dev/playwright-best-practices-skill)
- Add Playwright (TypeScript) under `frontend/e2e/`: critical flows (signup, checkout sandbox, guided path, card beats, practice submit, simulation run, admin pricing edit).
- Visual regression for every card block in EN + AR (RTL), light/dark, reduced motion; accessibility scans (axe); i18n checks (no missing keys).
- Stable selectors (`data-testid`), no fixed sleeps, network mocking for AI calls, run in CI with sharding; flaky-test quarantine policy.

## 3. Security review on PRs (anthropics/claude-code-security-review)
- Optional GitHub Action that reviews changed files for injection, authz, data exposure, crypto, XSS. Its README warns it is not hardened against prompt injection → run only on trusted PRs (require approval for external contributors).
- Needs an Anthropic API key in GitHub secrets; if the owner prefers Bedrock only, use the `/security-review` command pattern locally in Kiro instead. Complements (never replaces) P09 checks: bandit, pip-audit, npm audit, secret scanning, OWASP ASVS checklist.

## 4. Design rules file
- Maintain `DESIGN.md` (tokens, typography EN/AR, spacing, motion rules, component do/don't) and `docs/content/CARD_GRAMMAR.md` (P17 A3). Every AI generator and Kiro task reads them before producing UI or content.
