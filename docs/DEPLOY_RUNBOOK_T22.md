# Deploy runbook, T-22 slice 1

Scripts: `deploy/deploy.sh`, `deploy/rollback.sh`. Model: systemd + gunicorn (`eusam-backend.service`, port 8002).
Docker Compose is NOT covered. Which model is live is still unconfirmed (see `docs/USAM_PRODUCTION_DEPLOY_RUNBOOK.md`, section 0).
Both scripts do nothing unless `--apply` is given. Without it they only print the steps.
`--help` prints the header comment of the script.

## Inputs
- Arg 1: the full 40-character SHA of `origin/main` to deploy.
- Flag: `--apply` (real run). `--dry-run` always wins over `--apply`.

## Env names (names only, no values)
| Name | Needed | Meaning |
|---|---|---|
| `DEPLOY_EXPECTED_HOST` | yes | Must equal `hostname` |
| `BACKUP_MAX_AGE_DAYS` | no, default 2 | Newest ok backup record must be younger |
| `DEPLOY_REPO_DIR` | no | Repo path. Default: parent of `deploy/` |
| `DEPLOY_BACKEND_UNIT` | no, default `eusam-backend` | The only unit restarted |
| `DEPLOY_LOG` | no, default `$HOME/eusam-deploy.log` | Deploy log (UTC time per line). The lock file is the same path plus `.lock` |
| `HEALTH_URL` | no | Default `http://127.0.0.1:8002/api/v1/health/` |
| `SMOKE_URL` | no | Arabic page URL. Empty means the smoke check is skipped |
| `FRONTEND_PUBLISH_DIR` | no | If set: an absolute path to an existing directory, not `/`. `frontend/dist` is copied there with `rsync -a` and no delete |
| `DJANGO_SETTINGS_MODULE` | no | Default `config.settings.production` |

There is no env file option. The backend reads its own `.env`. The scripts do not load or print any env file.

## Needed for `--apply`
- The checkout is on branch `main` (not a detached HEAD).
- Root, or passwordless sudo for `systemctl restart <unit>` (checked with `sudo -n -l`).
- A writable `DEPLOY_LOG` and lock file. `flock` must be installed.
- Only one `--apply` run at a time. A second run is refused. Deploy and rollback share the lock.

## Order
1. Dry-run first. Read every line.
2. Apply preflight (nothing is changed before it passes): log writable, lock, host name, publish dir, uv on PATH, sudo, branch `main`.
3. a. host name check
4. b. backup check (newest ok `BackupRecord` of kind backup)
5. c. record the current SHA (rollback target)
6. d. fetch, then fast-forward only to the exact SHA
7. e. `uv sync --no-dev`, `uv run --no-sync python manage.py migrate --noinput`, `uv run --no-sync python manage.py collectstatic --noinput`
8. f. `npm ci`, `npm run build`, optional copy to `FRONTEND_PUBLISH_DIR` (no delete)
9. g. restart the backend unit only
10. h. health check (10 tries, 3 s apart), then the Arabic smoke check if `SMOKE_URL` is set

Command shape:

    DEPLOY_EXPECTED_HOST=<name> deploy/deploy.sh <sha>            # dry-run
    DEPLOY_EXPECTED_HOST=<name> deploy/deploy.sh <sha> --apply    # real

## Exit codes
| Code | Meaning |
|---|---|
| 0 | Done (or dry-run finished) |
| 1 | Refused or failed |
| 2 | Bad arguments |
| 3 | Dry-run only: a real run WOULD refuse (for example host mismatch or bad publish dir) |

## What dry-run does NOT check
Dry-run prints the steps. It does not run these checks, so a clean dry-run does not prove they pass:
- backup record age
- `origin/main` equals the SHA (it does not even fetch)
- clean working tree
- fast-forward (ancestor) check
- uv on PATH
- sudo for the restart
- branch is `main`
- log file writable and lock

It does run: SHA format, `DEPLOY_EXPECTED_HOST` vs `hostname`, and the `FRONTEND_PUBLISH_DIR` check.

## What each refusal means
| Message | Meaning | Do |
|---|---|---|
| arg 1 must be the full 40-character SHA | Short or missing SHA | Pass the full SHA |
| DEPLOY_EXPECTED_HOST is not set | No host guard | Set it |
| host is X, expected Y | Wrong server | Stop. Check the server first |
| FRONTEND_PUBLISH_DIR ... | Not absolute, not an existing directory, or `/` | Fix the path |
| log file / lock file is not writable | Cannot write the log | Set `DEPLOY_LOG` to a writable path |
| another deploy or rollback is running | Lock is held | Wait. Do not start a second run |
| passwordless sudo ... not available | The restart would stop at a password prompt | Fix sudoers or run as root |
| the checkout is not on branch main | Detached HEAD, usually after a rollback | `git -C <repo> checkout main`, then retry |
| backup record missing or older than N days | No fresh ok `BackupRecord` | Take a backup, record it at `/api/v1/admin/backup-status/` (superuser), retry |
| origin/main is X, not the requested SHA | Main moved or wrong SHA | Re-read main, pass the right SHA |
| server checkout has local changes | Tracked files edited on the server | Stop. Look. Never reset |
| HEAD is not an ancestor | Not a fast-forward | Stop. Report to the Lead |
| health check failed / smoke check failed | Failed after the code changed | The script prints the rollback command. Run it only if you decide to |

Nothing changes before step (d). A failure in (d1) or before leaves the code as it was.

## Rollback
- Failure after the code changed: the script prints the exact command. It never rolls back by itself. If no rollback SHA was recorded, it says so and points to `git reflog`.

      DEPLOY_EXPECTED_HOST=<name> deploy/rollback.sh <previous-sha> --apply

- Rollback is code only: it checks out the old SHA detached, reinstalls, rebuilds, restarts, checks health, and runs `showmigrations`.
- Migrations are NOT reversed. Read the `showmigrations` output. The batch notes in `.usam-ops/plan/DEPLOY_BATCH.md` list the reverse command for each migration. Run one only by hand, with a fresh database dump.
- Last resort: restore the pre-deploy snapshot (data written after it is lost).

### Back to `main` after a rollback
After a rollback the checkout is a detached HEAD at the old SHA, and the local `main` branch still points at the failed commit. `deploy.sh` refuses on a detached HEAD.
1. Fix the problem in the repo and merge it to `origin/main`.
2. Right before the next deploy, run: `git -C <repo> checkout main`. This puts the failed code back in the working tree until the deploy runs, so do it only when you deploy at once.
3. Run the deploy with the new SHA. `main` is an ancestor of it only if the fix sits on top of the failed commit (for example a revert or a fix commit). If not, the script refuses with "not an ancestor". Stop and report to the Lead.
4. Note: the rollback SHA the next deploy records is then the failed commit, not the old good one. Keep the good SHA from the earlier log line.

## Known limits in this slice
- Health check does not prove the running SHA. `/api/v1/health/` returns only status, database and cache. TODO: add a SHA to that response and compare it in `check_health`. The check matches compact JSON such as `{"status":"healthy",...}` and also JSON with spaces.
- The backup check reads hand-typed `BackupRecord` rows (fields `kind`, `ok`, `happened_at` in `backend/api/admin_ai/models.py`). It does not prove a backup file exists.
- The smoke check reads the HTML sent by the server. The SPA `index.html` starts as `lang="en"` and the language switch runs in the browser. A plain curl may fail even when the site is fine. Point `SMOKE_URL` at a URL that returns Arabic HTML, or add a browser check later.
- Backend and frontend are changed in one run. The old frontend copy is not saved by the script. The copy does not delete anything, so files removed in a new build stay in `FRONTEND_PUBLISH_DIR`. Keep a copy of the old folder before the first run.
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

## Step order note

The frontend is built (f1, f2) before the backend install and migrate (e1-e3), so a frontend build failure stops the run before the database changes. A backup record dated in the future is refused.

## Follow-ups from review 2 (not blocking)

- One shared lock path for deploy and rollback run as different users (for example under the repo `.git` folder).
- Check that uv, npm, the HTTP client and rsync exist before any change.
- Check the publish folder is writable.
- Host check before the log and lock files are created.

## manage.py runs through uv (live deploy 2026-11-27)

In the backend image, plain `python manage.py` fails because the packages live in uv's environment. Every command in these scripts and in this runbook uses `uv run --no-sync python manage.py ...` (for example `uv run --no-sync python manage.py showmigrations`). In Docker, run it inside the backend container. `--no-sync` stops `uv run` from re-syncing the environment (a plain `uv run` would pull dev packages back in); step e1 `uv sync --no-dev` is the only sync.

## Disk cleanup (server disk was 89% used on 2026-11-27)

Safe step, before or after a deploy. Removes only dangling images (untagged layers left by rebuilds):

1. `docker images --filter dangling=true` (read it first).
2. `docker image ls eusam-backend` and check that the tag `eusam-backend:rollback-2026-11-27` is listed. **Stop if it is not listed.** A tagged image is never dangling, so the next step keeps it.
3. `docker image prune -f` (no `-a`, no `--filter until=`). This deletes dangling images only.
4. `df -h /` to see the space freed.

Do not run `docker image prune -a`, `docker system prune` or volume prunes: they can delete the rollback image or the database volume.
