# USAM Production Deployment Runbook

> **Honesty & scope.** Every concrete fact in this runbook is grounded in files
> that exist in THIS repository (paths cited inline). Anything that can only be
> confirmed by looking at the live server (actual paths in use, which deploy
> model is live, real DB name, secrets backend) is marked
> **`REQUIRES PRODUCTION SERVER INSPECTION`** — do not assume it.
>
> **Mandatory sequence (never reorder, never skip BACKUP):**
> `INSPECT → BACKUP → VERIFY → MIGRATE → BUILD → RESTART → SMOKE TEST → VERIFY`
>
> **Hard rule:** the database backup (section F) is **mandatory before applying
> migrations** (section H), and specifically before legal migration
> `0004_alter_policyversion_status` (`backend/api/legal/migrations/`). Never run
> `migrate` on production without a verified fresh backup first.

Baseline commit this runbook targets: `9a3c14e` on `origin/main`.
Last updated: 2026-09-03.

---

## 0. The live deploy model: systemd (Compose is idle)

The repository contains **two** backend deployment mechanisms. Only one is live.

| Model | Evidence in repo | Backend bind | State |
|-------|------------------|--------------|-------|
| **(1) systemd + Gunicorn + Nginx** | `eusam-backend.service`, `deploy/nginx-eusam.conf` | `127.0.0.1:8002` | **LIVE.** Serves all traffic. |
| **(2) Docker Compose** | `docker-compose.yml`, `backend/Dockerfile` | container port `8000` | **IDLE.** Serves no traffic. Its database is a test database. Do not start it on the live host. |

Verified by the Lead on 2026-12-06 (`docs/decisions/P12-SLICE1-PLAN.md`, intro;
`docs/decisions/ADR-P12-001-docker-cutover.md`, Context). That check is not
repeated by this document: still confirm the unit name and paths in section A
before you change anything. Nginx (`deploy/nginx-eusam.conf`) proxies `/api/` to
`127.0.0.1:8002`, which matches model (1). A move to Compose is a separate,
gated plan: `docs/runbooks/compose-cutover.md`. The commands below are written
for model (1). Where model (2) differs it is called out for reference only.

Facts about the live host (from the P12 plan and ADR-P12-001; not re-read on the
server by this edit):
- Database name: `eusam_db` (host PostgreSQL).
- Web root: `/var/www/eusam`.
- There is **no rq worker unit installed** on the host yet. A unit file is
  proposed in PR 205 (`deploy/systemd/eusam-rq-worker.service`). Until the owner
  installs it, background jobs are queued and nothing runs them.
- The AI vault environment file (path only: `/etc/eusam/ai-vault.env`, as named in
  PR 205) is linked to the backend unit by a systemd drop-in file. Never print
  the contents of that file. OWNER: check the drop-in file name on the host.

Also note a **health-path discrepancy**: the verified health endpoint is
`/api/v1/health/` (`backend/config/urls.py` → `health_check`). The legacy
`scripts/verify_production.sh` calls `/api/health/`, which is **wrong** — use
`/api/v1/health/`.

---

## A. Pre-deployment inspection (INSPECT)  — read-only

Goal: establish ground truth before any change. Nothing here writes anything.

Confirm, on the production host:
- current user, hostname, working directory
- the real application directory (the systemd unit in the repo references
  `/home/ubuntu/.openclaw/workspace-architect/E-USAM/backend` — **verify this is
  the live path**; `REQUIRES PRODUCTION SERVER INSPECTION`)
- the git repository location + current commit + branch
- the active service manager + unit name (repo unit is `eusam-backend`; the file
  `Description=E-USAM Backend (Gunicorn)`) — `REQUIRES PRODUCTION SERVER INSPECTION`
  to confirm the installed unit name
- listening services (expect something on `127.0.0.1:8002` for model 1)
- `DJANGO_SETTINGS_MODULE` in effect (repo unit sets `config.settings.production`)
- database **location/config only** (host/port/name — NOT the password)
- current migration status (`showmigrations`, read-only)

The exact first read-only command block is delivered separately (see section 9
of the task; do NOT improvise destructive inspection).

Facts you can rely on from the repo (verify against the above):
- Settings module in prod: `config.settings.production` (`eusam-backend.service`).
- Prod requires env vars `SECRET_KEY` and `POSTGRES_PASSWORD`, or Django refuses
  to boot (`ImproperlyConfigured`, `config/settings/production.py`).
- Prod DB engine: PostgreSQL; default name `eusam_db`, user `eusam_user`
  (`production.py`). **Compose uses DB name `eusam_production`** (idle test DB).
  The live name is **`eusam_db`** (P12 plan, intro). Confirm it from the running
  service environment before you dump.

---

## B. Required backup (BACKUP) — before ANY change that can mutate state

Two things to back up before touching production:

1. **Code / release pointer**: record the current deployed git SHA so you can
   roll the checkout back (section Q). Capture `git rev-parse HEAD` output.
2. **Database**: a full logical dump (section F). This is the critical one.

Do **not** proceed past this section toward migrations without a verified DB
backup file whose size is non-zero and whose creation you confirmed.

---

## C. Git verification (VERIFY)

On the server, in the app directory:
- Confirm the remote is the expected origin and the branch is `main`.
- Fetch and inspect the target commit **before** checking it out:
  - target commit for this release: `9a3c14e` (verify it exists on origin).
- Confirm the working tree is clean (no local uncommitted production edits). If
  the server has local changes, STOP and investigate — do not blow them away
  blindly (`REQUIRES PRODUCTION SERVER INSPECTION`).
- Only then fast-forward/checkout the target commit.

Do not force-push, reset --hard, or clean -fd on the production checkout.

---

## D. Environment / secrets verification

- **Never print secret values.** Confirm presence/among-keys only.
- Prod secrets are environment-driven (`config/settings/base.py` + `production.py`
  read everything via `os.environ`). Required or Django won't boot:
  `SECRET_KEY`, `POSTGRES_PASSWORD`.
- Payment provider keys are environment-driven and **must come from the secrets
  store**, never from a committed file. The tracked `backend/.env.example` holds
  **key names only** (verified: all credential values blank). Keys:
  `PAYMENTS_DEFAULT_PROVIDER`, `BANK_OF_ALEXANDRIA_MERCHANT_ID`,
  `BANK_OF_ALEXANDRIA_API_KEY`, `BANK_OF_ALEXANDRIA_WEBHOOK_SECRET`,
  `BANK_OF_ALEXANDRIA_BASE_URL` (+ Stripe/Paymob/Fawry).
- **Bank of Alexandria is intentionally disabled** until
  `BANK_OF_ALEXANDRIA_MERCHANT_ID` is set AND the adapter is implemented. It
  remains **BLOCKED BY BANK**. Do not set BoA as `PAYMENTS_DEFAULT_PROVIDER` in
  production yet — `manual` settlement is the safe default.
- Confirm the secrets backend actually in use (AWS Secrets Manager vs env file)
  — `REQUIRES PRODUCTION SERVER INSPECTION`.
- The repo history notes a past AWS-credential leak that was cleaned
  (`DEPLOYMENT_SUMMARY_2026-08-11.md`). Re-verify no real secret sits in any
  tracked file before release (section O security checks).

---

## E. Database identification

- Engine: PostgreSQL (`production.py`).
- Connection comes from env: `POSTGRES_DB` (default `eusam_db`), `POSTGRES_USER`
  (default `eusam_user`), `POSTGRES_HOST` (default `localhost`), `POSTGRES_PORT`
  (default `5432`).
- The live database is `eusam_db` on the host PostgreSQL (P12 plan, intro).
  The defaults differ between `production.py` and `docker-compose.yml`
  (`eusam_production`, idle), so still read it from the service environment.
- Identify the DB from the running service's environment (location/config only,
  not the password) before dumping.

---

## F. Database backup (MANDATORY before MIGRATE)

- Take a full `pg_dump` of the identified database to a timestamped file in a
  safe location with restricted permissions.
- Verify the dump: file exists, non-zero size, and `pg_restore --list` (for
  custom format) or a tail of the SQL completes without truncation.
- Record the backup path and size in the deploy log.
- **Do not continue to section H until this is verified.** This backup is the
  rollback for migration `0004` and all other migrations in this release.

(Exact `pg_dump` invocation depends on the live DB name/host/auth method →
fill in after section E; `REQUIRES PRODUCTION SERVER INSPECTION`.)

---

## G. Migration dry / safety checks (VERIFY)

Run read-only, before applying anything:
- `python manage.py showmigrations` — see what is unapplied. Expect the legal
  app to need `0003_unpublish_seed_drafts` and `0004_alter_policyversion_status`
  if the server predates this work.
- `python manage.py makemigrations --check --dry-run` — must report **no
  changes** (model state matches migrations). CI enforces this
  (`.github/workflows/ci.yml`).
- `python manage.py migrate --plan` — review the exact operations to be applied.
- Confirm the backup (section F) exists.

What migration `0004` does (verified, `backend/api/legal/migrations/0004_alter_policyversion_status.py`):
widens the `PolicyVersion.status` column. It is a schema `AlterField`. Low risk,
but **still backed up first** per the hard rule. `0003` is a data migration that
unpublishes seeded placeholder policy drafts.

---

## H. Migration application (MIGRATE)

Only after F (backup verified) and G (plan reviewed):
- `python manage.py migrate --noinput`
- Watch output; every migration should report `OK`.
- Re-run `showmigrations` to confirm all target migrations are applied.
- If any migration errors: STOP, do not restart services, go to rollback
  (section Q) and restore from the section F backup.

Use the same interpreter the service uses. Repo evidence points to a project
venv (`.venv/bin/python` in `eusam-backend.service`) and `uv` for management
commands (`deploy/seed_all_production.sh` uses `uv run python manage.py`).
Confirm which on the server (`REQUIRES PRODUCTION SERVER INSPECTION`).

---

## I. Backend deployment (BUILD — backend side)

Order of steps (the same order `deploy/deploy.sh` uses for the backend):

1. Install Python deps with `uv sync --no-dev`, run in `backend/`. This is what
   `deploy/deploy.sh` (step e1) and `deploy/rollback.sh` (step 2) run, and what
   `backend/Dockerfile` runs. It is not `uv sync --frozen`. Later `uv run`
   commands use `--no-sync` so they do not pull dev packages back in
   (`docs/DEPLOY_RUNBOOK_T22.md`, line 137).
2. `uv run --no-sync python manage.py check --deploy` — surfaces production
   security warnings (SSL redirect, HSTS, secure cookies). Read every warning.
   Run it with the production settings module (`config.settings.production`).
   `deploy/deploy.sh` does not run this step yet, so run it by hand.
3. `python manage.py collectstatic --noinput` — required: static is served via
   WhiteNoise `CompressedManifestStaticFilesStorage`, `STATIC_ROOT=BASE_DIR/staticfiles`
   (`config/settings/base.py`). Nginx also proxies `/static/` to the app
   (`deploy/nginx-eusam.conf`).

(CI uses `pip install -e ".[dev]"`; that is CI only, not production.)

Model (2) Docker: `docker compose build backend` instead.

---

## J. Frontend deployment (BUILD — frontend side)

- From `frontend/`: `npm ci` then `npm run build` (= `vite build`), output `dist/`
  (verified `frontend/package.json`). Type-check: `npx tsc --noEmit`.
- Publish `dist/` to the Nginx web root. The vhost root and the live web root are
  both `/var/www/eusam` (`deploy/nginx-eusam.conf`; P12 plan, intro).
  `deploy/deploy.sh` publishes to `FRONTEND_PUBLISH_DIR` without deleting old files.
- The SPA fallback (`try_files $uri $uri/ /index.html`) and `sw.js`/`manifest.json`
  no-cache rules are already in the vhost — no change needed unless the vhost was
  edited on the server.

Model (2) Docker: `docker compose build frontend` (serves on container port 80 →
host 3000).

---

## K. Worker / background service handling

- The platform uses `django-rq` + Redis (worker command: `python manage.py
  rqworker default`, verified in `docker-compose.yml`). This drives background
  jobs including auto-translation.
- **No worker unit is installed on the live host yet** (P12 plan, intro). The
  compose `worker` service is idle with the rest of the compose stack. A worker
  unit file is proposed in PR 205; installing it is an owner step.
- Until then, background jobs (e.g. auto-translation) are queued and no process
  runs them. Decide whether that is acceptable for this release.
- Once a worker unit is installed, restart it after the backend so it loads the
  new code.

---

## L. Service restart / reload (RESTART)

Model (1) systemd:
- Reload the backend unit (repo unit name `eusam-backend`; confirm installed
  name) so Gunicorn picks up new code + migrations.
- Reload Nginx only if the vhost changed (`nginx -t` first, then reload — never
  hard-restart if a config test fails).
- Restart the worker unit (section K) only if one is installed. None is today.

Model (2) Docker: `docker compose up -d` (recreates changed services).

Order: backend first (after migrations), then worker, then Nginx reload if
needed.

---

## M. Health checks

- Backend health endpoint (VERIFIED): `GET /api/v1/health/`
  (`backend/config/urls.py`). Expect HTTP 200.
- Through the edge: `https://edu.usamif.com/api/v1/health/`.
- Confirm Gunicorn is listening on `127.0.0.1:8002` (model 1).
- `systemctl status` of the backend (and worker) unit shows active/running.

Do NOT rely on `scripts/verify_production.sh`'s `/api/health/` path — it is the
wrong path; use `/api/v1/health/`.

---

## N. Smoke tests (SMOKE TEST)

General (adapt from `scripts/verify_production.sh`, fixing the health path):
- `https://edu.usamif.com/` returns 200 (SPA loads).
- `GET /api/v1/health/` returns 200.
- Courses API returns data.
- Login endpoint accepts POST (auth URLs use trailing slashes, per
  `DEPLOYMENT_SUMMARY_2026-08-11.md`).
- Static assets load (hashed assets under `/assets/`).
- Valid SSL certificate for `edu.usamif.com`.
- A 404 page is NOT the Django debug page (confirms `DEBUG=False`).

---

## O. Payment / legal / privacy smoke tests

Payments (provider-agnostic; BoA stays disabled):
- `GET /api/v1/payments/providers/` lists usable providers. With BoA unset it
  must **not** include `bank_of_alexandria`; `manual` is always present.
- Checkout with an **unknown explicit provider** returns **HTTP 400** (not 500,
  not a silent manual order) — guaranteed by `UnknownProviderError` handling
  (`backend/api/payments/views.py`, tests in `test_provider_resolution.py`).
- A free course checkout grants entitlement; a `manual` paid checkout creates a
  pending order (admin confirm settles it). Do NOT run a real card charge in
  production as a smoke test.
- Webhook with an unknown provider in the URL returns **404**.

Legal / privacy:
- `GET /api/v1/legal/policies/current/` returns only **published** policies; if
  none are published yet it returns the "not published" state (never the draft
  placeholders). Confirm no `[REQUIRES LEGAL REVIEW]` text is publicly served.
- Cookie banner appears; no analytics tracker fires before analytics consent
  (analytics is off-by-default, `frontend/src/lib/analytics.ts`).
- A logged-in user can see only their own orders / privacy requests (object
  ownership enforced; `test_security_ownership.py`).

---

## P. Rollback criteria (when to roll back)

Roll back immediately if, after deploy:
- `/api/v1/health/` is not 200, or Gunicorn/worker fails to stay running.
- A migration errored mid-apply.
- The SPA fails to load or 500s broadly.
- Payments: checkout 500s, or an order settles through the wrong provider, or
  entitlement is granted without payment.
- Legal: draft/placeholder policy text is served publicly.
- `DEBUG` is accidentally on, or secrets are exposed.

---

## Q. Rollback commands / procedure

Reverse order of deploy; backup from section F is the DB rollback.
1. **Code**: check out the previous known-good SHA (recorded in section B) in the
   app directory; re-run `collectstatic`; re-publish the previous frontend
   `dist/` (keep the prior build artifact).
2. **Database**: if a migration caused the failure, restore the section F dump
   into the identified DB. Django migrations here are not guaranteed reversible
   in prod; **the backup is the authoritative rollback** — do not rely on
   `migrate <app> <prev>` for data migrations like legal `0003`.
3. **Services**: restart backend, worker, reload Nginx.
4. **Verify**: re-run section M + N against the restored release.
5. Record what failed before re-attempting.

Never `reset --hard`/`clean -fd` on a dirty production checkout without first
capturing the local state.

---

## R. Post-deployment verification (VERIFY)

- Sections M + N + O all green.
- `manage.py check --deploy` has no new critical warnings.
- Error logs (console/journald) clean of tracebacks for ~15 min of traffic.
- Background worker draining the queue (no runaway failures).
- Record in the deploy log: deployed SHA, migration list applied, backup path,
  who/when, and smoke-test results.

---

## Status labels (use these exactly; never upgrade without evidence)

- **IMPLEMENTED** — code exists and is wired.
- **SANDBOX VERIFIED** — proven against a provider sandbox.
- **STAGING VERIFIED** — proven on a deployed staging environment.
- **LIVE VERIFIED** — proven by a real production transaction chain.
- **BLOCKED BY BANK** — waiting on Bank of Alexandria docs/credentials.

Current payment status: **IMPLEMENTED** (provider-agnostic core + manual gateway;
no-silent-fallback hardening). Bank of Alexandria: **BLOCKED BY BANK**. Nothing
is SANDBOX/STAGING/LIVE VERIFIED for BoA yet.

---

## Appendix — verified file references

- `eusam-backend.service` — systemd unit (model 1).
- `deploy/nginx-eusam.conf` — Nginx vhost (TLS, SPA, API proxy to :8002).
- `docker-compose.yml` + `backend/Dockerfile` — Docker model (2).
- `.github/workflows/ci.yml` — CI (backend tests, migration drift, frontend).
- `backend/config/settings/production.py` — prod security + DB + throttling.
- `backend/config/settings/base.py` — static (WhiteNoise), media, provider env.
- `backend/config/urls.py` — `/api/v1/health/` endpoint.
- `backend/api/legal/migrations/0004_alter_policyversion_status.py` — migration 0004.
- `scripts/verify_production.sh` — smoke script (NOTE: wrong `/api/health/` path).
- `deploy/seed_all_production.sh` — content seeding (`uv run`, `--dry-run`).
- `frontend/package.json` — `build` = `vite build` → `dist/`.
