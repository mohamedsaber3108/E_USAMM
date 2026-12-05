# P12 — Release, Deployment & Production Verification (run at the end of EVERY phase that ships)

Send with `01_GLOBAL_RULES.md`. A phase is NOT done until this file's gate passes on production.

## PART A — EXECUTE
1. **Separate "built" from "deployed".** Phase report states: merged to `main` (commit), deployed to staging (date), deployed to production (commit on host), verified (date, by whom).
2. **Staging first**: deploy branch to staging, run migrations, run full Playwright suite (P09) + manual checklist below in EN/AR, desktop + mobile.
3. **Production deploy** strictly via `docs/USAM_PRODUCTION_DEPLOY_RUNBOOK.md`: confirm correct host (`the production host` / `edu.usamif.com` — re-verify DNS), fresh DB backup (hard gate), migration plan review (`showmigrations`, `sqlmigrate` for new ones), `git merge --ff-only origin/main`, `uv sync --frozen`, `manage.py check --deploy`, `migrate`, `npm ci && npm run build`, publish `dist/`, restart `eusam-backend` only, rq workers restart, crontab check.
4. **Feature flags**: new features go live disabled; enable progressively (staff → 10% → 100%) with monitoring between steps.
5. **Production smoke** (synthetic account): landing, catalog, course detail, new player lesson, review queue, simulation v2 run to debrief, checkout with manual provider up to pending, promo validation, certificate verify page, admin login with MFA, admin key pages, no raw i18n keys, no console errors, no 4xx/5xx on known routes.
6. **Rollback plan** per release: previous commit hash, DB restore command, flag kill switches; rehearse once on staging.
7. **Post-release watch**: 24h monitoring of errors, 5xx, rq failures, payment events, AI cost; incident if thresholds breached.
8. **Final report**: `docs/releases/RELEASE_<date>.md` — what shipped, verification evidence (screenshots/test run IDs), known issues, owner decisions pending.

## Gate
AUDIT.md Release-gate profile passed (P00), production smoke green, monitoring clean for 24h, release report written. Only then mark the phase DONE.
