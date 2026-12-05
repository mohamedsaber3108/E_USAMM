# Runbook: database issue

## 0. Take a backup first

Before any change, take a fresh database dump and write down its path and size. If the database will not answer, copy the newest existing dump and check its size and date. How to take, check and restore a dump: [BACKUP_RESTORE_DRILL](../ops/BACKUP_RESTORE_DRILL.md) (added by another PR) and section F of `docs/USAM_PRODUCTION_DEPLOY_RUNBOOK.md`.

Rollback for this runbook: every step below is read-only or a service restart. A restart is undone by starting the service again. A restore is the last step and has its own gate (step 5).

## 1. Check the symptoms

1. Open `/api/v1/health/`. A healthy answer has `status` `healthy` and `database` `connected` (`docs/closeout/VERIFY_COMMANDS.md`). The deploy scripts match the text `"status":"healthy"` (`deploy/deploy.sh`).
2. Staff view: `/api/v1/admin/health/` shows db, cache and queue (`backend/api/admin_ai/views_ops.py`). Errors are hidden from the client, so read the server logs for the cause.
3. Run `scripts/verify_production.sh`. Read the `migrations_pending` line.

## 2. Database container or service is down

Compose services are `eusam-db` (Postgres 15) and `eusam-redis`. The backend (`eusam-backend`) and worker (`eusam-worker`) start only after `eusam-db` is healthy (`docker-compose.yml`). The database health check uses `pg_isready`.

1. Read the logs of `eusam-db`.
2. Check disk space first. The disk was 95-96% full on 2026-12-05 (`docs/closeout/VERIFY_COMMANDS.md`). A full disk stops Postgres.
3. If the disk is full: free space with the safe steps in `docs/DEPLOY_RUNBOOK_T22.md` ("Disk cleanup"). That means dangling images only. Never prune volumes. The database lives in the volume `postgres_data`, and a volume prune would remove it.
4. Start `eusam-db` again. Then restart `eusam-backend` and `eusam-worker`.
5. Owner to fill: which model is live (Compose or systemd), and the database host and name on the live server. Do not guess them.

## 3. Redis down

The cache and the job queue use `eusam-redis`. If it is down, the health endpoint shows the cache as failed.

- Known gap: the login rate limiter calls the cache with no error handling, so login may return a server error while Redis is down (`docs/decisions/P09-P11-SLICE1-PLAN.md`, finding F-10, read from code and not run).
- Start `eusam-redis` again, then restart `eusam-worker`.

## 4. Bad migration or pending migrations

- `migrations_pending` should be `false` in the health answer.
- Never use a fake migration.
- Migrations are forward only in `deploy/deploy.sh`. `deploy/rollback.sh` moves code only and does not reverse migrations.
- To reverse one migration, read its plan, take a fresh dump, and run the reverse by hand. The batch notes list the reverse step for each migration. Owner to fill: the path of the live batch notes (`DEPLOY_BATCH.md` is not in this repo's tracked files).

## 5. Restore from a dump (owner gate)

A restore replaces current data with older data. Data written after the dump is lost.

1. Stop. Ask the owner in chat.
2. The owner must type a clear confirmation that names the dump file, for example "restore dump <file name>". Without that typed message, do not restore.
3. Take one more dump of the current state, even if it is damaged. Keep it.
4. Stop `eusam-backend` and `eusam-worker`, so nothing writes during the restore.
5. Restore with the steps in the drill document, as the app database user.
6. Start `eusam-db`, `eusam-redis`, `eusam-backend`, `eusam-worker`.
7. Run `scripts/verify_production.sh` and read every line.

## 6. Close

Write down: time, symptom, cause, dump paths, what ran. Record the new backup in `/api/v1/admin/backup-status/` (a superuser types it). `deploy/deploy.sh` refuses when the newest ok record is older than 2 days (`BACKUP_MAX_AGE_DAYS`).
