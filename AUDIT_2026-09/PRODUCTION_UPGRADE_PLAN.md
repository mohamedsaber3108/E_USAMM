# Production Upgrade Plan — eusam-backend (a825b087 → c288df0)

> NOTHING IN THIS PLAN HAS BEEN EXECUTED. It is written for approval. No deploy,
> migrate, restart, or DB write has occurred. Scope: `eusam-backend` + `eusam_db`
> only. Sequence: **INSPECT → BACKUP → VERIFY → MIGRATE → BUILD → RESTART →
> SMOKE TEST → VERIFY.** The DB backup (Phase A) is mandatory and is never
> skipped before migrations.

Target DB: `eusam_db` @ `localhost:5432`, user `eusam_user`.
App dir: `/home/ubuntu/.openclaw/workspace-architect/E-USAM`.
Service: `eusam-backend` (Gunicorn, `127.0.0.1:8002`, `config.settings.production`).

**Precondition (MUST happen before Phase A):** complete the repo-side
`users` migration reconciliation (`MIGRATION_RECONCILIATION_PLAN.md` §3),
commit it, let CI pass, and have `origin/main` contain the reconciled graph.
Deploying `c288df0` unreconciled WILL fail with `InconsistentMigrationHistory`.

---

## PHASE A — Freeze + backup
**Commands**
```bash
TS=$(date -u +%Y%m%d_%H%M%S); OUT=/home/ubuntu/eusam_backups; mkdir -p "$OUT"
git -C /home/ubuntu/.openclaw/workspace-architect/E-USAM rev-parse HEAD > "$OUT/prod_git_sha_$TS.txt"
pg_dump -h localhost -p 5432 -U eusam_user -d eusam_db -F c -f "$OUT/eusam_db_$TS.dump"
ls -la "$OUT/eusam_db_$TS.dump"; pg_restore --list "$OUT/eusam_db_$TS.dump" | head
cp /home/ubuntu/.openclaw/workspace-architect/E-USAM/.env.production "$OUT/.env.production.$TS.bak"
```
**Expected:** dump file non-zero size; `pg_restore --list` prints a TOC; sha file written.
**Stop condition:** dump missing/zero-size or TOC unreadable → STOP, do not proceed.
**Rollback:** n/a (no change yet).

## PHASE B — Reconcile migration graph (verify it's already in the deployed code)
**Commands**
```bash
cd /home/ubuntu/.openclaw/workspace-architect/E-USAM/backend
ls api/users/migrations/0005_userprofile_has_seen_tour.py api/users/migrations/0007_merge_20260819_2339.py
uv run python manage.py showmigrations users 2>&1 | tail -n 15
```
**Expected:** both files present in the (reconciled) checkout; `showmigrations
users` loads with no `InconsistentMigrationHistory`.
**Stop condition:** either file missing, or graph error → STOP; the repo
reconciliation (Reconciliation Plan §3) was not completed. Do not migrate.
**Rollback:** n/a (read-only).

## PHASE C — Prepare target code (checkout, no build yet)
**Commands**
```bash
cd /home/ubuntu/.openclaw/workspace-architect/E-USAM
export GIT_SSH_COMMAND="ssh -i $HOME/.ssh/eusam_deploy_ed25519 -o IdentitiesOnly=yes"
git fetch origin main
git stash push -u -m "preupgrade-$(date -u +%F)" -- backend/uv.lock   # stash only the cosmetic lock drift
git checkout <RECONCILED_TARGET_SHA>    # the commit that includes the users reconciliation
git rev-parse HEAD
git status --porcelain | head
```
**Expected:** HEAD == reconciled target SHA; working tree clean except known
untracked artifacts (`*.backup`, `frontend/0`, etc. — left in place).
**Stop condition:** checkout touches/overwrites any untracked prod-only file it
shouldn't, or leaves conflicts → STOP, restore prior HEAD from `prod_git_sha`.
**Rollback:** `git checkout <prod_git_sha_from_Phase_A>`.
> NOTE: the untracked prod-only `users/0005_...`/`0007_merge` files must be
> represented in the reconciled target commit (Reconciliation Plan). Do not rely
> on the server's untracked copies surviving a checkout.

## PHASE D — Install dependencies (expected no-op)
**Commands**
```bash
cd /home/ubuntu/.openclaw/workspace-architect/E-USAM/backend
uv sync --frozen 2>&1 | tail -n 20
uv run python -c "import django; print(django.get_version())"
```
**Expected:** no new packages (pyproject identical); Django 5.2.x prints.
**Stop condition:** dependency resolution error → STOP; investigate before migrate.
**Rollback:** none needed (no DB/service change yet).

## PHASE E — Migrate safely (THE critical phase)
**Commands**
```bash
cd /home/ubuntu/.openclaw/workspace-architect/E-USAM/backend
uv run python manage.py showmigrations 2>&1 | grep -E '^\s*(users|payments|legal)|\[ \]' | tail -n 60
uv run python manage.py migrate --plan 2>&1 | tail -n 60      # review EXACT ops
# Apply only after reviewing the plan:
uv run python manage.py migrate --noinput 2>&1 | tee /home/ubuntu/eusam_backups/migrate_$(date -u +%Y%m%d_%H%M%S).log
uv run python manage.py showmigrations users payments legal 2>&1 | tail -n 40
```
**Expected:** plan shows ONLY pending `payments 0002–0006`, `legal 0001–0004`,
and (if generated) one trivial `users` state removal. Every line `OK`.
`payments/0003` logs effectively nothing (0 orders).
**Stop condition (CRITICAL):** any `InconsistentMigrationHistory`, any migration
error, or the plan proposes touching unexpected apps → STOP IMMEDIATELY, go to
Phase J rollback (restore the Phase A dump). Do NOT attempt `--fake` fixes live.
**Rollback:** Phase J.

## PHASE F — Build frontend
**Commands**
```bash
cd /home/ubuntu/.openclaw/workspace-architect/E-USAM/frontend
npm ci 2>&1 | tail -n 5
npm run build 2>&1 | tail -n 15        # vite build -> dist/
# Publish to Nginx root (confirm live root first; repo vhost uses /var/www/eusam):
# sudo rsync -a --delete dist/ /var/www/eusam/     # RUN ONLY after confirming root
```
**Expected:** `dist/` built; publish step updates the SPA.
**Stop condition:** build fails (tsc/vite error) → STOP; backend already migrated
but frontend unchanged — site still serves old SPA; decide rollback vs fix-forward.
**Rollback:** restore previous `dist/` (keep the prior build dir).

## PHASE G — Restart ONLY eusam-backend
**Commands**
```bash
sudo systemctl restart eusam-backend
sudo systemctl status eusam-backend --no-pager | head -n 12
# Reload Nginx ONLY if the vhost changed (it did not in this upgrade):
# sudo nginx -t && sudo systemctl reload nginx
```
**Expected:** `active (running)`, 3 workers; listening on `127.0.0.1:8002`.
**Stop condition:** service fails to stay running → Phase J.
**Rollback:** Phase J.
> Do NOT touch `usam.service`, `ecareer`, `flowly`, `teamx`, `shv`, `zahra_erp`,
> or shared Nginx/Postgres/Redis config.

## PHASE H — Smoke tests
**Commands**
```bash
curl -s -o /dev/null -w "health=%{http_code}\n" http://127.0.0.1:8002/api/v1/health/
curl -s -o /dev/null -w "edge=%{http_code}\n"  https://edu.usamif.com/api/v1/health/
curl -s -o /dev/null -w "home=%{http_code}\n"  https://edu.usamif.com/
```
**Expected:** health 200 (local may be 301→https by SSL redirect — follow with
`-L` to confirm 200), edge 200, home 200.
**Stop condition:** health not reachable → Phase J.

## PHASE I — Legal / privacy / payment verification
**Commands**
```bash
curl -s https://edu.usamif.com/api/v1/payments/providers/        # must NOT list bank_of_alexandria; must include manual
curl -s https://edu.usamif.com/api/v1/legal/policies/current/    # only PUBLISHED (expect none → "not published" state; never draft text)
# Unknown provider must be a safe 400 (no 500, no silent manual):
curl -s -o /dev/null -w "unknown_provider=%{http_code}\n" -X POST https://edu.usamif.com/api/v1/payments/checkout/ \
  -H "Content-Type: application/json" -d '{"item_type":"course","item_id":1,"provider":"zzz"}'
```
**Expected:** providers excludes BoA, includes manual; legal returns published-only
(no `[REQUIRES LEGAL REVIEW]` text public); unknown provider → 400 (401/403 if
auth-gated first — acceptable, as long as NOT 500 and NOT a settled order).
**Stop condition:** draft legal text served publicly, or checkout 500/silent
settle → Phase J.

## PHASE J — Rollback
**Trigger:** any Phase E–I stop condition.
**Commands**
```bash
sudo systemctl stop eusam-backend
pg_restore -h localhost -p 5432 -U eusam_user -d eusam_db --clean --if-exists \
  /home/ubuntu/eusam_backups/eusam_db_<TS>.dump
cd /home/ubuntu/.openclaw/workspace-architect/E-USAM && git checkout $(cat /home/ubuntu/eusam_backups/prod_git_sha_<TS>.txt)
# restore previous frontend dist/ if it was replaced
sudo systemctl start eusam-backend
curl -s -o /dev/null -w "health=%{http_code}\n" http://127.0.0.1:8002/api/v1/health/
```
**Expected:** service back on the prior SHA + restored DB; health 200.
**Verify:** re-run Phase H smoke tests.

---

## Final status (read-only audit complete)

- **Verdict: SAFE WITH RECONCILIATION.**
- **Blockers:** 1 — the repo must first absorb prod's `users/0005_userprofile_has_seen_tour`
  + `0007_merge_20260819_2339` (and possibly one trivial state-only removal) so
  deploy doesn't hit `InconsistentMigrationHistory`. Payments/legal are clean.
- **Data risk:** none observed (payments 0 rows; legal absent; backfill no-op).
- **Runtime:** no dependency change; Python 3.12 OK.

Nothing will be executed until you approve. See the chat message for the blockers
summary, verdict, exact backup commands, and the exact first post-backup
write-action.
