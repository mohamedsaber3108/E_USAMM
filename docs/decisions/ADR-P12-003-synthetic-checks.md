# ADR-P12-003: Synthetic production checks, HTTP first

Status: proposed (docs only). Default taken, owner may change.

## Context
The pack (A5, A7) asks for a production smoke with a synthetic account and a 24 hour watch. Today `scripts/verify_production.sh` runs 10 checks by hand. It does not compare the commit with an expected sha, does not check a course detail page, bundles or legal pages, and does not catch a raw i18n key. `ADR-P09-004` says no Playwright exists and the browser part waits for disk, CI and a staging host. It also says the runner will be an rq job with plain HTTP checks first.

## Options
1. Extend the shell script only. Cheap, nothing recorded over time.
2. Add a Python runner that stores each result in a table, run by a systemd timer, shown in the admin health page. Plus the shell script extension.
3. Wait for Playwright.

## Decision
Option 2, in two parts.

Part A, shell (`verify_production.sh`, used at deploy time): add `EXPECTED_SHA`, database and cache fields from health, known routes with no 5xx, and a raw key check. Raw key check without a browser: fetch `/api/v1/courses/` and the Arabic home HTML, and fail if a title or text looks like a translation key (a dotted lowercase path such as `landing.topics.viewAll`). A key shown only after JavaScript runs is not caught. The test says so.

Part B, Python (`core/synthetic.py`, command `run_synthetic_checks`, table `SyntheticCheckRun`): the same route list, run every 5 minutes by a systemd timer (a timer, because the repo has no rq scheduler package; `rq-scheduler` is not added). Each run stores check name, ok, status, duration, a short detail and the release sha. Detail is capped at 200 characters and never holds a query string, a header, a cookie or a body.

Rules:
- Read-only calls. GET, and one POST of an empty body to the login route, which must answer below 500.
- No real account. A login journey with a synthetic user waits for owner input O9 (account creation, MFA handling) and for the browser phase.
- No payment call, no email, no AI call (no cost).
- Base URL from env `SYNTHETIC_BASE_URL`. If it is unset, the command refuses.
- Thresholds: one failed run is shown; three failed runs in a row are shown as "failing". An alert channel waits for O6.
- The runner never restarts or rolls back anything.

## Consequences
A table grows by about 288 rows per check per day; a cleanup of rows older than 30 days is a later task (not in slice 1, flagged). The checks prove public pages and API answers, not that a learner can finish a lesson. The pack's browser steps stay a manual checklist in each release report until P09 slice 2.

## Rollback
Stop and disable the timer. The table stays; no other code reads it except the admin health block.
