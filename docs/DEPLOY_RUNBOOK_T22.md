# Deploy runbook, T-22 slice 1

Scripts: `deploy/deploy.sh`, `deploy/rollback.sh`. Model: systemd + gunicorn (`eusam-backend.service`, port 8002).
Docker Compose is NOT covered. Which model is live is still unconfirmed (see `docs/USAM_PRODUCTION_DEPLOY_RUNBOOK.md`, section 0).
Both scripts do nothing unless `--apply` is given. Without it they only print the steps.

## Inputs
- Arg 1: the full 40-character SHA of `origin/main` to deploy.
- Flag: `--apply` (real run). `--dry-run` always wins over `--apply`.

## Env names (names only, no values)
| Name | Needed | Meaning |
|---|---|---|
| `DEPLOY_EXPECTED_HOST` | yes | Must equal `hostname` |
| `BACKUP_MAX_AGE_DAYS` | no, default 2 | Newest ok backup record must be younger |
| `DEPLOY_REPO_DIR` | no | Repo path. Default: parent of `deploy/` |
| `DEPLOY_VENV_DIR` | no | Default `backend/.venv` |
| `DEPLOY_ENV_FILE` | no | File with production env, read in apply mode |
| `DEPLOY_BACKEND_UNIT` | no, default `eusam-backend` | The only unit restarted |
| `DEPLOY_LOG` | no, default `$HOME/eusam-deploy.log` | Deploy log (UTC time per line) |
| `HEALTH_URL` | no | Default `http://127.0.0.1:8002/api/v1/health/` |
| `SMOKE_URL` | no | Arabic page URL. Empty means the smoke check is skipped |
| `FRONTEND_PUBLISH_DIR` | no | If set, `frontend/dist` is copied there |
| `DJANGO_SETTINGS_MODULE` | no | Default `config.settings.production` |

## Order
1. Dry-run first. Read every line.
2. a. host name check
3. b. backup check (newest ok `BackupRecord` of kind backup)
4. c. record the current SHA (rollback target)
5. d. fetch, then fast-forward only to the exact SHA
6. e. `pip install -r requirements.txt`, `migrate --noinput`, `collectstatic --noinput`
7. f. `npm ci`, `npm run build`, optional copy to `FRONTEND_PUBLISH_DIR`
8. g. restart the backend unit only
9. h. health check (10 tries, 3 s apart), then the Arabic smoke check if `SMOKE_URL` is set

Command shape:

    DEPLOY_EXPECTED_HOST=<name> deploy/deploy.sh <sha>            # dry-run
    DEPLOY_EXPECTED_HOST=<name> deploy/deploy.sh <sha> --apply    # real

## What each refusal means
| Message | Meaning | Do |
|---|---|---|
| arg 1 must be the full 40-character SHA | Short or missing SHA | Pass the full SHA |
| DEPLOY_EXPECTED_HOST is not set | No host guard | Set it |
| host is X, expected Y | Wrong server | Stop. Check the server first |
| backup record missing or older than N days | No fresh ok `BackupRecord` | Take a backup, record it at `/api/v1/admin/backup-status/` (superuser), retry |
| origin/main is X, not the requested SHA | Main moved or wrong SHA | Re-read main, pass the right SHA |
| server checkout has local changes | Tracked files edited on the server | Stop. Look. Never reset |
| HEAD is not an ancestor | Not a fast-forward | Stop. Report to the Lead |
| health check failed / smoke check failed | Failed after the code changed | The script prints the rollback command. Run it only if you decide to |

Nothing changes before step (d). A failure in (d1) or before leaves the code as it was.

## Rollback
- Failure after the code changed: the script prints the exact command. It never rolls back by itself.

      DEPLOY_EXPECTED_HOST=<name> deploy/rollback.sh <previous-sha> --apply

- Rollback is code only: it checks out the old SHA detached, reinstalls, rebuilds, restarts, checks health, and runs `showmigrations`.
- Migrations are NOT reversed. Read the `showmigrations` output. The batch notes in `.usam-ops/plan/DEPLOY_BATCH.md` list the reverse command for each migration. Run one only by hand, with a fresh database dump.
- Last resort: restore the pre-deploy snapshot (data written after it is lost).

## Known limits in this slice
- Health check does not prove the running SHA. `/api/v1/health/` returns only status, database and cache. TODO: add a SHA to that response and compare it in `check_health`.
- The backup check reads hand-typed `BackupRecord` rows. It does not prove a backup file exists.
- The smoke check reads the HTML sent by the server. The SPA `index.html` starts as `lang="en"` and the language switch runs in the browser. A plain curl may fail even when the site is fine. Point `SMOKE_URL` at a URL that returns Arabic HTML, or add a browser check later.
- Backend and frontend are changed in one run. The old frontend copy is not saved by the script. Use `FRONTEND_PUBLISH_DIR` only after a copy of the old folder exists.
- The scripts were never run. Run `bash -n` and shellcheck first, then a dry-run on the server.

## NOT covered yet (follow-ups)
1. Staging copy (D14: no docker, no second host named).
2. Snapshot-restore proof on staging.
3. Rollback tested once on staging.
4. Arabic smoke check in a real browser (after the language switch).
5. CI deploy job and a least-privilege deploy key for one host.
6. Alerts to the Ops chat: uptime, error rate, disk, failed jobs.
7. Docker Compose path.
8. nginx config change and reload when `deploy/nginx-eusam.conf` changes.
9. Reading the deployed SHA from the API.
