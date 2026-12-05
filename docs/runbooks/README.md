# Incident runbooks

Production is the only stage. There is no staging copy. Every runbook starts with "take a backup first" and names its rollback step.

Facts here come from files in this repo. Where the repo does not say, the text says `owner to fill`. Nothing here holds a secret value or a host name from an env file. Destructive steps are described in words, and a person runs them by hand.

## Index

| Runbook | Use when |
|---|---|
| [payment-outage.md](payment-outage.md) | Checkout or the payment webhook fails, or a provider is down |
| [database-issue.md](database-issue.md) | The health endpoint shows the database down, or data looks wrong |
| [ai-provider-outage.md](ai-provider-outage.md) | AI calls fail, the model list is wrong, or the daily cap is hit |
| [bad-deploy.md](bad-deploy.md) | A deploy went out and the site is broken |
| [credential-leak.md](credential-leak.md) | A key, password or secret was exposed |
| [origin-check-enforce.md](origin-check-enforce.md) | Switching `ORIGIN_CHECK_MODE` from `log` to `enforce`, or back |

## Shared facts

| Item | Value | Source |
|---|---|---|
| Compose services | `eusam-backend`, `eusam-worker`, `eusam-db`, `eusam-redis` (also `eusam-frontend`) | `docker-compose.yml` |
| Env file (compose) | `.env.production` in the repo root | `docker-compose.yml` |
| Backend health | `/api/v1/health/` returns `status`, `database`, `cache` (and `commit`, `migrations_pending` as read by the verify script) | `scripts/verify_production.sh`, `docs/closeout/VERIFY_COMMANDS.md` |
| Staff health | `/api/v1/admin/health/` (db, cache, queue, AI probe) | `backend/api/admin_ai/urls.py` |
| Backup records | `/api/v1/admin/backup-status/` (typed by a superuser) | `backend/api/admin_ai/urls.py` |
| Verify script | `scripts/verify_production.sh` | repo |
| Deploy and rollback | `deploy/deploy.sh`, `deploy/rollback.sh` (systemd model, unit `eusam-backend`) | `docs/DEPLOY_RUNBOOK_T22.md` |
| Older deploy runbook | `docs/USAM_PRODUCTION_DEPLOY_RUNBOOK.md` | repo |
| Backup and restore drill | [docs/ops/BACKUP_RESTORE_DRILL.md](../ops/BACKUP_RESTORE_DRILL.md) (added by another PR) | other PR |

## Rules for every runbook

1. Take a backup first. A database dump and a copy of the published frontend folder. Write down where they are.
2. A database restore needs the owner to type a confirmation in the chat. No helper restores a database alone.
3. Never reset a branch by force on the server. Never reverse a migration without a fresh dump.
4. Never print or paste secret values. Use env variable names only.
5. After any fix, run `scripts/verify_production.sh` and read every line.

## Open questions for the owner

- Which deploy model is live: systemd (`deploy/deploy.sh`) or Docker Compose? `docs/DEPLOY_RUNBOOK_T22.md` says this is unconfirmed, and `docs/closeout/VERIFY_COMMANDS.md` shows `docker ps` with the compose names. Owner to fill.
- Who is on call and how they are reached. Owner to fill.
