# P12 Slice 1 Plan: Release, Deployment and Production Verification

Base: main 6ac52b4. Branch: eusam/docs-p12-plan. Docs only: no code, tests, scripts or migrations were changed.

Method: read `docs/kiro-pack/P12_RELEASE_AND_PRODUCTION_VERIFICATION.md`, `00_EXECUTE_NOW_PROMPT.md` (section 5, section 6) and `07_CONSISTENCY_AND_OWNERSHIP.md`. Then read the real files: `scripts/verify_production.sh`, `deploy/deploy.sh`, `deploy/rollback.sh`, `eusam-backend.service`, `docker-compose.yml`, `docs/USAM_PRODUCTION_DEPLOY_RUNBOOK.md` (sections 0 to K by grep and the first 150 lines), `docs/runbooks/bad-deploy.md`, `backend/api/core/views.py` (health), `backend/api/admin_ai/views_ops.py` (rq check), `backend/config/settings/base.py` (RQ_QUEUES), `.github/workflows/ci.yml` (step names), `docs/decisions/ADR-P09-004`. Also read `/home/ec2-user/projects/usam-ops-status/outputs/eusam/DEPLOY_RELEASE_1_v5.md` (the first 525 lines, to the end of the block). Status docs were not trusted. Nothing was run: no tests, no server access, no network, no browser.

Verified production fact given by the Lead (2026-12-06, not re-checked by this task, no server access): traffic is served by the systemd unit `eusam-backend.service` (gunicorn on 127.0.0.1:8002, code in `/home/ubuntu/.openclaw/workspace-architect/E-USAM/backend`, `.venv`, host Postgres DB `eusam_db`). The docker compose stack in that folder serves no traffic and its DB is a test DB. There is no live rq worker unit. nginx serves `/var/www/eusam`.

## 1. Facts that change the plan (code against pack)

| # | Pack says | Code says | Effect |
|---|---|---|---|
| 1 | Deploy "strictly via runbook": restart `eusam-backend` only, rq workers restart, `uv sync --frozen`, `git merge --ff-only` | `deploy/deploy.sh` does the ff-only merge, `npm ci`, build, `uv sync --no-dev` (not `--frozen`), migrate, collectstatic, restart of ONE unit (`DEPLOY_BACKEND_UNIT`), health poll. It has no worker step. The runbook section K says "if a worker unit exists". | A worker unit is MISSING in the repo and on the host. ADR-P12-002. |
| 2 | Pack names the host `the production host` | `deploy.sh` needs `DEPLOY_EXPECTED_HOST` and refuses on a mismatch. The runbook says host and DB name "REQUIRES PRODUCTION SERVER INSPECTION". | Host check exists. The pack value is not verified by this task. |
| 3 | Two deploy models | Runbook section 0 says two models exist and the live one is unknown. The Lead verified: systemd is live, compose is idle. | Close the question in ADR-P12-001 (docs). Compose cutover is a separate ADR with a gate. |
| 4 | Health shows the deployed commit | `health_check` reads env `GIT_SHA`, else the file `backend/.git_sha`, else "unknown". The Dockerfile sets `GIT_SHA` from a build arg. `deploy.sh` and the systemd unit set neither. `deploy.sh` has a TODO that says health does not show the SHA. | On the live (systemd) model the health commit is probably "unknown". Not seen on the server. Fix in task T1. |
| 5 | Health shows pending migrations | Real: `migrations_pending` is a boolean, cached 60 s. `verify_production.sh` checks it. | REAL. |
| 6 | `verify_production.sh` is the smoke | It runs 10 checks: home, health (status, commit shown, migrations), courses, categories, login POST (not 5xx), Arabic home (200 only), admin route, one asset, SSL, DEBUG off. It reads `commit` but does not compare it to an expected SHA. The Arabic check only looks at the status code, so a raw i18n key is not caught. | PARTIAL. Extend in T3. |
| 7 | Smoke covers catalog, course detail, player, simulation v2, checkout, promo, certificate, admin with MFA | None of these are in the script. `ADR-P09-004` says no Playwright exists and the browser part waits. | MISSING. Slice 1 adds HTTP checks only (ADR-P12-003). Browser journeys stay with P09. |
| 8 | Rollback plan per release, rehearsed on staging | `deploy/rollback.sh` is code only. It does not reverse migrations. `deploy/backup_restore_drill.sh` and `docs/ops/BACKUP_RESTORE_DRILL.md` exist. A staging host is not seen in the repo. | PARTIAL. Staging is an owner input. |
| 9 | Backup is a hard gate | `deploy.sh` checks the newest ok `admin_ai.BackupRecord` (max age 2 days). It does not prove a file exists (its own comment says so). DEPLOY_RELEASE_1_v5 takes its own `pg_dump` and checks it with `pg_restore -l`. | Two different gates. ADR-P12-005 takes the v5 dump check as the rule and keeps the record as a second check. |
| 10 | Compose DB | `docker-compose.yml` has Postgres 15 `eusam_production`, redis, backend, `worker` (`manage.py rqworker default`, in the uv venv), frontend on port 3000. `eusam-backend.service` is Gunicorn on 8002. Redis in the compose stack is a different Redis from the host one. | Cutover needs a data move. ADR-P12-001. |
| 11 | rq workers | `django_rq` is in settings (`RQ_QUEUES.default`, URL from `REDIS_URL`, default `redis://127.0.0.1:6379/0`). Jobs exist in `core/tasks.py`, `translation/engine.py`, `courses/signals.py`, `tasks/course_generation_tasks.py`, `tasks/notification_tasks.py`. The admin health view reports queue depth, failed jobs and worker count. | Jobs are queued with nobody to run them on the live host. The health view should show `workers: 0`. Not seen on the server. |
| 12 | Release report `docs/releases/RELEASE_<date>.md` | Folder `docs/releases` does not exist. No CHANGELOG file at depth 3. Release notes today are hand-written in the deploy sheets under `usam-ops-status/outputs`. | MISSING. ADR-P12-004. |
| 13 | CI runs full tests | `ci.yml` has backend steps (migrate, tests, drift check) and frontend steps (install, test, `tsc --noEmit`). ADR-P09-004 says the jobs end with 0 steps and a workflow change cannot be uploaded. | Do not plan any workflow edit. |
| 14 | Post-release 24 h watch | No script or job. `docs/runbooks/` has outage runbooks. The admin system health page (`AdminSystemHealth.tsx`) and API `/admin/health/` exist. | PARTIAL. ADR-P12-003 adds recorded synthetic runs. |

## 2. PART A classification

| Pack item | Status | Evidence |
|---|---|---|
| A1 Built vs deployed report fields | MISSING | No release record or template. `docs/releases` absent. |
| A2 Staging deploy and full Playwright | MISSING | No staging config, no Playwright (ADR-P09-004). |
| A3 Runbook with host check | PARTIAL | `docs/USAM_PRODUCTION_DEPLOY_RUNBOOK.md` and `deploy.sh` host check. Runbook says `uv sync --frozen`; script runs `uv sync --no-dev`. |
| A3 Fresh DB backup gate | PARTIAL | See fact 9. |
| A3 Fast-forward only, clean tree, ancestor check | REAL | `deploy.sh` step d. |
| A3 `check --deploy` | MISSING | Not in `deploy.sh`. Not in the v5 block. |
| A3 Frontend publish | REAL | `deploy.sh` step f, `FRONTEND_PUBLISH_DIR`, no delete. v5 uses `rsync --delete` on `/var/www/eusam`. The two differ. |
| A3 Restart backend only | REAL | `deploy.sh` step g. |
| A3 rq worker restart | MISSING | No unit, no step. |
| A3 Crontab check | MISSING | No script step. |
| A4 Flags off first | PARTIAL | v5 checks 13 flags before and after. The check is inside a paste block, not a repo script. |
| A5 Production smoke (10 checks) | PARTIAL | `scripts/verify_production.sh`. |
| A5 Smoke with a synthetic account | MISSING | No script logs in. |
| A5 No raw i18n keys, no console errors | MISSING | Not in script. Console errors need a browser. |
| A6 Rollback, previous hash, flags | PARTIAL | `rollback.sh` is real (detached checkout, no reset). It does not reverse migrations. Rehearsal on staging: MISSING. |
| A7 24 h watch | MISSING | Nothing records errors, 5xx, rq failures or AI cost over time. |
| A8 Final report | MISSING | No template, no generator. |
| Gate: AUDIT release profile | OUT OF SCOPE | P00 owns it. Not read. |

## 3. Conflicts and the rule taken

1. **Compose or systemd?** Systemd is live (Lead fact). Rule: every deploy tool targets systemd. Compose is never started on the live host before ADR-P12-001 is accepted.
2. **Pack says `uv sync --frozen`, script says `uv sync --no-dev`.** Rule: keep the script behaviour (it matches the Dockerfile and the v5 rollback uses `--frozen` at the old sha). Edit the runbook text to say what the script does. Do not change the script flag in slice 1.
3. **Frontend publish: no delete (`deploy.sh`) vs `rsync --delete` (v5).** Rule: keep both as they are. The v5 sheet is the owner's one-time paste block; `deploy.sh` is the repo tool. Do not change either. ADR-P12-005 says which is the long-term form.
4. **Backup proof: record vs real dump.** Rule: the dump with `pg_restore -l` wins. The record check stays as a second line.
5. **Health commit "unknown" on systemd.** Rule: write `backend/.git_sha` in `deploy.sh` after the ff-merge. The health code already reads it. No code change in `core/views.py`.
6. **Pack lists the browser smoke; no browser exists.** Rule: HTTP checks now (ADR-P12-003). Browser steps stay as a manual checklist in the release report until P09 slice 2.
7. **Pack: "rq workers restart"; no unit.** Rule: add a unit file and make `deploy.sh` restart it only when it is installed (ADR-P12-002). Installing the unit on the host is an owner action.
8. **Pack: staging first.** No staging host is in the repo. Rule: do not invent one. Release 1 already deployed without it (v5). The release report records "staging: none" until the owner names a host. Owner input O1.
9. **Release doc folder.** Pack says `docs/releases/RELEASE_<date>.md`. v5 deploy sheets live outside the repo. Rule: the generated report goes in the repo; the paste block stays outside.

## 4. Ordered small additive tasks

Each task is one branch, one PR, at most one day. "Dep" names what must be on main first. No task edits `.github/workflows/*`. No task deletes a file. No task touches `docker-compose.yml` except T12 (docs only there). Migration numbers come from the Lead.

### Layer: deploy scripts and docs (no model)

| # | Task | Files | Migration | Tests | Dep |
|---|---|---|---|---|---|
| T1 | `deploy.sh` writes `backend/.git_sha` with the 40-char target after the ff-merge, and compares the health `commit` (first 7) with the target in `check_health` (the existing TODO). Dry-run prints both steps. Add `.git_sha` to `.gitignore` (a grep of `.gitignore` and `backend/.gitignore` found no entry). | edit `deploy/deploy.sh`, `.gitignore`; new `deploy/tests/test_deploy_sha.sh` | no | shell test with a fake `curl` and a temp git repo: match passes, mismatch exits 1, dry-run prints the step | none |
| T2 | Runbook alignment: set the real model (systemd live, compose idle), change `uv sync --frozen` text to match the script, add the v5 facts (db name `eusam_db`, web root `/var/www/eusam`, no worker unit yet), add `check --deploy` as a step. | edit `docs/USAM_PRODUCTION_DEPLOY_RUNBOOK.md`, `docs/runbooks/bad-deploy.md` (section 5) | no | doc review only | none |
| T3 | Extend `verify_production.sh`: optional second arg `EXPECTED_SHA` (compare with health `commit`, FAIL on mismatch); health `cache` and `database` fields shown, `database` not connected is FAIL, `cache` degraded is WARN; a list of known public routes must not return 5xx (courses detail first item, featured, bundles, legal pages); the HTML of `/` and `/?lang=ar` must not contain a raw i18n key pattern (letters, dots, camelCase, no spaces, inside a visible text node is not checkable without a browser, so check the built JS bundle name list and the API `/courses/` titles instead, see ADR-P12-003); exit code unchanged (1 on FAIL, 0 else; WARN does not fail). | edit `scripts/verify_production.sh`; new `deploy/tests/test_verify_production.sh` | no | shell test with a fake `curl` and `jq` on PATH: all-green, sha mismatch, 5xx on a route, db error, cache degraded gives WARN | T1 |
| T4 | Release-notes tool: `scripts/release_notes.sh <from-sha> <to-sha>` writes `docs/releases/RELEASE_<date>.md` from `git log --first-parent` (PR number and title), lists new migration files under `backend/api/*/migrations` between the two shas, lists changed `.env.example` names (names only), and prints blank sections for staging, production sha, verified by, known issues and owner decisions. Never prints a value. | new `scripts/release_notes.sh`, `docs/releases/README.md`, `docs/releases/TEMPLATE.md`; new `deploy/tests/test_release_notes.sh` | no | shell test on a temp git repo with two merge commits and one migration file | none |

### Layer: model and migration

| # | Task | Files | Migration | Tests | Dep |
|---|---|---|---|---|---|
| T5 | `SyntheticCheckRun` model in `core` (check name, ok, http status, duration ms, short detail text, release sha, created). Append only. No user data, no URL with a query string, detail capped at 200 characters. | edit `backend/api/core/models.py` (or new `synthetic.py` imported there); new migration | yes (new table; number from the Lead) | model test, cap on detail, ordering | none |

### Layer: API and jobs

| # | Task | Files | Migration | Tests | Dep |
|---|---|---|---|---|---|
| T6 | Synthetic runner service `core/synthetic.py`: a fixed list of HTTP checks against `SYNTHETIC_BASE_URL` (env name, default the site URL from settings, never a secret): health (status, database, `migrations_pending` false), courses list, one course detail, categories, bundles, legal page, login POST answers (not 5xx), admin route answers 401/403/200 as SPA. Each result is one `SyntheticCheckRun` row. No login with a real account in slice 1. Management command `run_synthetic_checks` (exit 1 on any FAIL). | new `core/synthetic.py`, `core/management/commands/run_synthetic_checks.py`, `core/tests_synthetic.py` | no | `requests`-level mock: pass, 5xx, timeout, redirect loop cap, detail truncated, no query string stored | T5 |
| T7 | rq job `core/tasks.run_synthetic_job` that calls the service, and a read endpoint `GET /api/v1/admin/synthetic/` (last 50 runs, last result per check). Permission: the same class `AdminSystemHealthView` uses. Add a `synthetic` block to the existing admin health JSON (`views_ops.py`) with `last_run_at`, `failing` list. Old keys are untouched. | edit `admin_ai/views_ops.py`, `admin_ai/urls.py`, `core/tasks.py`; new `admin_ai/tests_synthetic_view.py` | no | non-staff gets 403, shape test, old health shape test still passes (`tests_health_shape.py`) | T6 |
| T8 | Post-release watch summary: management command `release_watch` prints counts for the last N hours: failed rq jobs, `SyntheticCheckRun` failures, 5xx are not stored in the DB so they are read from the gunicorn journal by the shell wrapper `scripts/release_watch.sh` (journalctl line count only, no content). Output feeds the release report. | new `core/management/commands/release_watch.py`, `scripts/release_watch.sh`, tests | no | command test with seeded failures; wrapper shell test with a fake `journalctl` | T5, T6 |

### Layer: ops units (files only, installing them is an owner action)

| # | Task | Files | Migration | Tests | Dep |
|---|---|---|---|---|---|
| T9 | `deploy/systemd/eusam-rq-worker.service`: same user, folder, venv and `DJANGO_SETTINGS_MODULE` as `eusam-backend.service`, command `manage.py rqworker default` via the venv python, `Restart=always`, `After` and `Wants` redis. Add `deploy/systemd/README.md` with the install steps in words (copy, daemon-reload, enable, start) for the owner. | new `deploy/systemd/eusam-rq-worker.service`, `deploy/systemd/README.md`; new `backend/api/core/tests_ops_units.py` | no | python test reads the file: venv path, `rqworker default`, same working dir as the backend unit, `Restart=always`, no secret text | none |
| T10 | `deploy.sh` and `rollback.sh` restart `DEPLOY_WORKER_UNIT` (default `eusam-rq-worker`) after the backend, but only when `systemctl list-unit-files` shows it. Absent unit prints "worker unit not installed, skipped". The worker count is not read here, because the admin health route needs a login. | edit `deploy/deploy.sh`, `deploy/rollback.sh`; tests live in `deploy/tests/test_deploy_sha.sh` (no separate file) | no | shell test with a fake `systemctl`: installed unit restarted, absent unit skipped, dry-run prints both. Done in PR 206 (the PR that owns both scripts, with T1). | T9 |
| T11 | Synthetic timer: `deploy/systemd/eusam-synthetic.service` (oneshot, runs `manage.py run_synthetic_checks`) and `eusam-synthetic.timer` (every 5 minutes). Docs say how to install. | new files under `deploy/systemd/`; extend `tests_ops_units.py` | no | python test reads both files: oneshot, timer interval, same venv | T6, T9 |

### Layer: docs and decisions

| # | Task | Files | Migration | Tests | Dep |
|---|---|---|---|---|---|
| T12 | Compose cutover runbook draft (no run): `docs/runbooks/compose-cutover.md` from ADR-P12-001, with gates and an undo block. `docker-compose.yml` is not edited. The runbook says the file is idle and names the data move. | new doc | no | doc review | ADR-P12-001 accepted |
| T13 | Admin read-only block in `AdminSystemHealth.tsx`: show the synthetic block (last run, failing checks), EN and AR strings, a "worker count 0" warning text. | edit `frontend/src/pages/AdminSystemHealth.tsx`, `AdminSystemHealth.test.tsx`, `en.json`, `ar.json` (paths of the i18n files not checked) | no | vitest render: failing check shown, empty state, AR strings exist | T7 |

Order: T1, T2, T9 in parallel, then T3, T4, T10, then T5, T6, T7, T11, T8, T13, then T12.
Total: 13 tasks. Migrations: 1 (T5).

## 5. What will not change

- `docker-compose.yml` and the compose stack. It stays idle. Nothing starts it.
- `eusam-backend.service` on the host. New units are new files; installing them is the owner's step.
- The live database `eusam_db`. No task migrates data. T5 adds one table and is additive.
- `.github/workflows/*`. Not edited (the key has no workflow permission).
- `deploy/deploy.sh` keeps: host check, lock, backup record check, ff-only, one-unit restart, no auto rollback. `rollback.sh` stays code only.
- Feature flags stay off. `PAYMENTS_ENABLED` stays off. No payment or provider call from any check.
- No secret value in any file. The synthetic runner has no login in slice 1.
- v5 deploy sheet is not edited here.

## 6. Owner inputs

| # | Input | Status |
|---|---|---|
| O1 | A staging host (name, how to deploy) or a written yes to "no staging, production with flags off" | Open. Pack A2 needs it. Default taken, owner may change: record "staging: none" in each report. |
| O2 | Install the worker unit on the host (needs sudo on `ubuntu`) | Open. After T9 merges. |
| O3 | Install the synthetic timer | Open. After T11. |
| O4 | Compose cutover: yes or no, and a date window | Open. ADR-P12-001 default: do not cut over now. |
| O5 | Is `backend/.git_sha` allowed on the host (written by `deploy.sh`)? | Default yes. |
| O6 | Alert channel for a failing synthetic check (email address or none) | Open. Default: show in the admin health page only. |
| O7 | Rotation of the credentials named leaked in earlier work | Out of P12; named so it is not lost. |

## 7. Not checked

No server access: the live unit file, nginx file, Redis, worker count and `.git_sha` on the host were not read. Tests, shell scripts, and CI were not run. `docs/DEPLOY_RUNBOOK_T22.md` and `docs/closeout/VERIFY_COMMANDS.md` were not read. Runbook sections after K were read only by grep. The i18n file paths, `core/models.py` layout, `.gitignore` entry for `.git_sha`, and the permission class on `AdminSystemHealthView` were not read. P00 release profile and P09 slice 2 were not read. The `GIT_SHA` build arg in compose was read only in the Dockerfile. Risk: T10 edits the deploy script that runs on production; ship it with a dry-run on the host before `--apply`.
