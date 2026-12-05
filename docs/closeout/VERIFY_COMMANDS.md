# eusam verify commands, 2026-12-05

Main `fec3b887f2923c98a0488f9852e140b167c4c1d1`. Live (reported) `e63d9e45b860bb560930541445ddd883f361f63c`. No secret values below: env var names only.

## 1. Laptop: what is on GitHub

```
git fetch --all --prune
git rev-parse origin/main
git branch -r --no-merged origin/main
git rev-list --count e63d9e4..origin/main
```
You should see:
- `fec3b887f2923c98a0488f9852e140b167c4c1d1`
- 20 branches listed (10 `eusam/...` work branches, `eusam/test-practice-legal-coach`, `feat/masar-no-auto-enrol`, and 8 old, local or archive branches).
- `5` for the last command.

## 2. Server: what is deployed

The server is agent-ai. The repo path from the sheets is `/home/ubuntu/.openclaw/workspace-architect/E-USAM`. Check it on the server first.

```
hostname
git -C /home/ubuntu/.openclaw/workspace-architect/E-USAM rev-parse HEAD
git -C /home/ubuntu/.openclaw/workspace-architect/E-USAM status --short
sudo docker ps --format '{{.Names}}  {{.Status}}'
```
You should see:
- `agent-ai`
- Today: `e63d9e45b860bb560930541445ddd883f361f63c`. After the follow-up deploy: `fec3b887f2923c98a0488f9852e140b167c4c1d1`.
- Empty status (clean).
- `eusam-backend` healthy and `eusam-worker` Up.

Compare with main:
```
git -C /home/ubuntu/.openclaw/workspace-architect/E-USAM fetch origin
git -C /home/ubuntu/.openclaw/workspace-architect/E-USAM rev-list --count HEAD..origin/main
```
You should see `5` today, `0` after the follow-up deploy.

The frontend files are not tied to a sha. The sheets do not write a REVISION file. A way to check: the newest build time.
```
ls -ld --time-style=long-iso /var/www/eusam/index.html
```
You should see a time after the last deploy step.

## 3. Public checks

```
curl -s https://edu.usamif.com/api/v1/health/
curl -s -o /dev/null -w '%{http_code}\n' https://edu.usamif.com/
curl -s -o /dev/null -w '%{http_code}\n' https://edu.usamif.com/sitemap.xml
curl -s -o /dev/null -w '%{http_code}\n' https://edu.usamif.com/api/v1/courses/
curl -s -o /dev/null -w '%{http_code}\n' https://edu.usamif.com/api/v1/admin/health/
```
You should see:
- `{"status":"healthy","database":"connected","cache":"connected"}` (chat-3 saw this on 2026-12-05 14:06 UTC; it has no sha).
- `200` for the home page.
- `200` for the sitemap (seen 2026-11-27).
- `200` for the course list. Expected from DEPLOY_NOW-3 step 12; not seen by chat-3.
- `401` for the admin health route when signed out. Expected from DEPLOY_NOW-3 step 12; not seen by chat-3.

By hand, after the follow-up deploy (private window, English and Arabic): Tab once shows "Skip to main content"; /admin/courses shows "Archived" on an archived course. The home page sends no CSP header (parked).

## 4. Build and test

Frontend (`frontend/package.json`):
```
npm --prefix frontend ci
npm --prefix frontend test
npm --prefix frontend run build
npx --prefix frontend tsc --noEmit
```
You should see: tests pass (197 on main per PRS.md for #83), build ok. `tsc` shows 72 old errors and ESLint 161 old errors: these are the recorded baseline, not new.

Backend (`.github/workflows/ci.yml` runs these in `backend`; the server image needs `uv run`):
```
uv run python manage.py migrate --run-syncdb
uv run python manage.py test
uv run python manage.py makemigrations --check
```
You should see: tests pass except 1 old error (`test_simulation_api`) and 2 `monthly_report` tests that fail in the last 2 hours of a month. `makemigrations --check` reports no changes. GitHub Actions had jobs ending with 0 steps on the owner account, so the gate has been a local run.

## 5. Redeploy live (e63d9e4) to main (fec3b88)

Sheet: `outputs/eusam/DEPLOY_NOW-FOLLOWUP-1.md`, `-2.md`, `-3.md` in usam-ops-status. It covers live to main, frontend only: no migration, env, package, nginx or compose change. It does not cover the 10 open branches. Do not add #73 (migration practice 0003) to it.

Commands, in order (from the sheets):

Step 1 and 2, host and read-only checks:
```
REPO=/home/ubuntu/.openclaw/workspace-architect/E-USAM
hostname
df -h /
git -C $REPO rev-parse HEAD
git -C $REPO status --short
sudo docker ps --format '{{.Names}}  {{.Status}}'
node -v
```
You should see `agent-ai`, 2 GB or more free, `e63d9e4…`, clean, backend healthy, worker Up, Node 18 or newer.

Step 3, backup first:
```
sudo cp -a /var/www/eusam /var/www/eusam.rollback-2026-12-02b
ls -d /var/www/eusam.rollback-2026-12-02b
```
You should see the folder name. No database dump is needed.

Step 4, code (fast-forward only):
```
git -C $REPO fetch origin
git -C $REPO checkout main
git -C $REPO merge --ff-only origin/main
git -C $REPO rev-parse HEAD
```
You should see `fec3b887f2923c98a0488f9852e140b167c4c1d1`.

Step 5, nothing but the frontend changed:
```
git -C $REPO diff --name-only e63d9e45b860bb560930541445ddd883f361f63c HEAD
```
You should see only `frontend/...` files and `backend/api/courses/tests_learning_mode_admin.py`. Stop if you see anything else.

Step 6, build (runtime-bump check: `package.json`, `package-lock.json`, `pyproject.toml`, `uv.lock` are unchanged, so no node, next or other bump):
```
npm --prefix $REPO/frontend ci --legacy-peer-deps=false
npm --prefix $REPO/frontend run build
```
You should see a finished build. If it fails, stop: the old files stay live.

Step 7, publish:
```
sudo rsync -a --delete $REPO/frontend/dist/ /var/www/eusam/
```
You should see no error. No restart and no migration.

Step 8, checks: the three commands in the sheet (home 200, health healthy, `docker ps`), then the by-hand checks in section 3.

Undo (step 9):
```
sudo rsync -a --delete /var/www/eusam.rollback-2026-12-02b/ /var/www/eusam/
```
You should see the e63d9e4 frontend again. The backend, worker and database are untouched.

After: record `fec3b88`, the time and the results. Remove the rollback folder only after a day, with the owner's OK.

If main moves again (new merges), this sheet no longer covers main. Write a new sheet. The full first sheets are `DEPLOY_NOW-1.md`, `-2.md`, `-3.md` (9b627b1 to e63d9e4, with migrations, DB dump and image rollback tags); they are already applied.
