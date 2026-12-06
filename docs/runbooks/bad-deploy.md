# Runbook: bad deploy

## 0. Take a backup first

Before you roll back or fix forward, take a fresh database dump and write down its path and size ([BACKUP_RESTORE_DRILL](../ops/BACKUP_RESTORE_DRILL.md)). Also keep a dated copy of the published frontend folder. `deploy/rollback.sh` rebuilds the frontend and `rsync` without delete, so the old copy is your only exact frontend undo (`docs/DEPLOY_RUNBOOK_T22.md`).

Rollback for this runbook: that is the rollback. Steps 3 and 4 are the two paths. Read step 2 first.

## 1. Confirm it is the deploy

1. Run `scripts/verify_production.sh`. It checks the home page, `/api/v1/health/` (status, `commit`, `migrations_pending`), the course and category APIs, the login route, the Arabic page, the admin route and one built asset.
2. Compare the `commit` it prints with the SHA you deployed.
3. Read the deploy log (`DEPLOY_LOG`, default `$HOME/eusam-deploy.log`). `deploy/deploy.sh` logs the previous SHA at step c ("rollback SHA"). If the deploy failed after the code changed, it prints the exact rollback command. It never rolls back by itself.

## 2. Decide: code only, or code and database

- Did the deploy apply new migrations? Check `showmigrations` (run as `uv run --no-sync python manage.py showmigrations` in `backend`).
- No new migrations: a code rollback is safe. Go to step 3.
- New migrations applied: old code may fail on the new columns or tables. `deploy/rollback.sh` does not reverse migrations. Ask the owner. A database restore is the last resort and needs the owner's typed confirmation (see [database-issue.md](database-issue.md), section 5).

## 3. Roll back the code (systemd model)

Use the script. It is a dry run unless you add `--apply`. Run the dry run first and read every line.

1. Dry run: `deploy/rollback.sh <previous 40-character SHA>` with `DEPLOY_EXPECTED_HOST` set to the server's host name.
2. Apply the same command with `--apply`. It checks the host name, takes a lock, checks out the old SHA as a detached HEAD, reinstalls, collects static files, rebuilds the frontend, restarts only `eusam-backend`, polls the health URL up to 10 times, and prints `showmigrations`.
3. Read the `showmigrations` output.
4. Run `scripts/verify_production.sh`.
5. Before the next deploy, put the checkout back on `main` (`git -C <repo> checkout main`). `deploy/deploy.sh` refuses on a detached HEAD. Read the section "Back to main after a rollback" in `docs/DEPLOY_RUNBOOK_T22.md` first.

Env names the scripts read: `DEPLOY_EXPECTED_HOST` (required), `DEPLOY_REPO_DIR`, `DEPLOY_BACKEND_UNIT`, `DEPLOY_LOG`, `HEALTH_URL`, `FRONTEND_PUBLISH_DIR`.

## 4. Roll back the frontend only

When only `frontend/` changed, copy the dated frontend backup back into the published folder. The folder path is `FRONTEND_PUBLISH_DIR`. Example from the last live deploy: a dated copy next to the web root (`docs/closeout/VERIFY_COMMANDS.md`, section 5). Owner to fill: the live path and the copy command the owner approves. No backend restart is needed.

## 5. Compose model

The live model is systemd (`eusam-backend.service`, sections 3 and 4 above). The Docker Compose stack is idle and serves no traffic, so a bad deploy on the live site is never fixed with Compose. Do not start the compose stack to "roll back" (`docs/USAM_PRODUCTION_DEPLOY_RUNBOOK.md`, section 0; `docs/decisions/ADR-P12-001-docker-cutover.md`, Context).

Facts for the live host that matter here: the database is `eusam_db`, the web root is `/var/www/eusam`, and no rq worker unit is installed yet (one is proposed in PR 205), so there is no worker to restart after a rollback.

Only if the owner has approved a cutover to Compose (not done): `docs/DEPLOY_RUNBOOK_T22.md` says Compose is not covered by the scripts. The image tags kept for rollback are named like `eusam-backend:rollback-<date>`. Disk cleanup must never remove them (dangling images only). The cutover steps and undo are in [compose-cutover.md](compose-cutover.md). Owner to fill, for that case only: the exact retag and restart steps.

## 6. Do not

- Never reset the server checkout by force or discard local changes. If the tree is not clean, stop and look. `deploy/deploy.sh` and `deploy/rollback.sh` refuse in that case.
- Never use a fake migration.
- Never edit files on the server by hand. Fix it in a PR.
- Never remove the rollback image or folder until the owner agrees (at least one day after a good deploy).

## 7. Close

Write down: bad SHA, good SHA, time, symptom, log lines, dump path. Open a fix PR. Deploy it with a new dry run.
