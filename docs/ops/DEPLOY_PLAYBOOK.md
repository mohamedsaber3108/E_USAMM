# Deploy playbook (production, edu.usamif.com)

Written by Claude from the deploy of 2026-12-19 (r16 flags + main `87766c7`), which worked end to end.
Host `ip-172-31-34-239`, repo `/home/ubuntu/.openclaw/workspace-architect/E-USAM`, web root `/var/www/eusam`.

## Traps found on 2026-12-19/20
1. `http://127.0.0.1:8002/api/v1/health/` answers **301** to https, so the default `HEALTH_URL` of
   `deploy.sh` and `flag_enable_progressive.sh` reads as "not healthy". Always pass
   `HEALTH_URL=https://edu.usamif.com/api/v1/health/`.
2. The backup page (`/admin/backup`) only stores a typed date. It does not prove a file exists.
   Take the real dump first (step 1), then record it. The date field rejects any time in the future (server is UTC).
3. A deploy run by someone else can leave HEAD detached. `deploy.sh` then refuses ("not on branch main").
   Fix: `git checkout -B main <live full SHA>` (changes no file).
4. Never pipe `--apply` into `tail`: it prints nothing until the end, so it looks stuck. An interrupted run
   leaves new code on disk with migrations pending while the old process keeps serving; re-run the same
   `--apply` at once. After such a re-run the log shows `previous=<target>`, so take the real rollback SHA
   from the earlier log line `STEP c: rollback SHA`.
5. Flag runs take about 2 minutes and print nothing while waiting. Don't press Ctrl+C.

## Steps (run in the repo folder)
0. State, read only: `git rev-parse HEAD; git branch --show-current; curl -s https://edu.usamif.com/api/v1/health/`
1. Real backup:
   `sudo mkdir -p /var/backups/eusam && F=/var/backups/eusam/eusam_db_$(date -u +%Y%m%dT%H%MZ)_pre-<release>.dump && sudo -u postgres pg_dump -Fc eusam_db | sudo tee "$F" >/dev/null && ls -lh "$F" && sudo pg_restore -l "$F" | head -3`
2. Record it at https://edu.usamif.com/admin/backup (kind Backup, result Worked, date empty or in the past).
3. Keep the old frontend: `sudo cp -a /var/www/eusam /var/backups/eusam/www-eusam-<current-release>`
4. Branch: `deploy.sh` needs branch `main` checked out. If HEAD is detached on the live commit:
   `git checkout -B main <live full SHA>` (moves the branch, changes no file).
5. Dry run: `DEPLOY_EXPECTED_HOST=ip-172-31-34-239 HEALTH_URL=https://edu.usamif.com/api/v1/health/ FRONTEND_PUBLISH_DIR=/var/www/eusam bash deploy/deploy.sh <origin/main full SHA>`
6. Apply: the same line + `--apply`. Good end: `HEALTH ok ... commit <7> matches the target` and `deploy done ... previous=<old SHA>`.
7. Flags, one per run, never Ctrl+C (about 2 min each):
   `sudo HEALTH_URL=https://edu.usamif.com/api/v1/health/ bash deploy/flag_enable_progressive.sh <FLAG>`
   Turn a flag on only when the feature code it gates is live (a flag defined in settings may have no feature yet).

## Rollback
`DEPLOY_EXPECTED_HOST=ip-172-31-34-239 HEALTH_URL=https://edu.usamif.com/api/v1/health/ bash deploy/rollback.sh <previous full SHA> --apply`
then `sudo rsync -a /var/backups/eusam/www-eusam-<release>/ /var/www/eusam/`. Migrations are not reversed (additive ones are safe for old code).
Restore the dump only for data damage, and only with the owner.

## Live history
| Date (UTC) | Commit | What |
|---|---|---|
| 2026-12-15/18 | `925afb8` | r16 (tag release-20261215-16) |
| 2026-12-19 22:44–23:00 | `925afb8` | flags ON: ADMIN_ACCESS_ENABLED, OPS_AT_RISK_ENABLED, SIM_PUBLISH_GATE_ENABLED, EMAIL_AI_TEMPLATE_DRAFTS_ENABLED |
| 2026-12-19 23:09 | `87766c7` | main: RG1 part 1 (16 PRs) + RG0 (sitemap, dark 404); migrations decks.0005, users.0019 |
| 2026-12-20 00:06 | `e3d306a` | RG1b (deployed from a Kiro session; HEAD left detached) |
| 2026-12-20 22:02 | `e6f8a56` | RG2 + RG3 (~70 PRs); migrations admin_ai 0018/0019, analytics 0006, courses 0130, gamification 0012, knowledge 0015, learning 0003, simulations 0021; rollback target `e3d306a8` |
| 2026-12-20 22:05 | `e6f8a56` | flags ON: ADMIN_LANGUAGE_ENABLED, PARTNER_ATTRIBUTION_ENABLED |
| 2026-12-22 12:02 | `6b467f5` | RG4 (inbox C3/C5a/C5b/C6/C8, B8a, Strategy Studio, people import), deployed by owner |
| 2026-12-23 13:34 | `6ebb6fa0c07b23265bdf8d23c569322752c00527` | RG5 + RG6 (#545, #558), deployed by owner, health OK; migrations courses 0131, notifications 0013, payments 0025 and 0026; rollback target `6b467f5`; backup `eusam_db_20261223T1328Z_pre-rg6.dump` (restore test passed, 10 table counts equal) |
| 2026-12-23 (after 13:34) | `6ebb6fa0` | flag ON: STRATEGY_STUDIO_ENABLED (smoke PASS, reported by the owner; exact time not recorded) |

## Next deploy: rg5
Main `10921233b1c8fd0af01a72cbc982ce798f25f397` (RG5 #545, includes #544). Live now: `6b467f5` (full `6b467f50780515361cd47bfc3200ebea20519f6b`).

1. Backup: `sudo mkdir -p /var/backups/eusam && F=/var/backups/eusam/eusam_db_$(date -u +%Y%m%dT%H%MZ)_pre-rg5.dump && sudo -u postgres pg_dump -Fc eusam_db | sudo tee "$F" >/dev/null && ls -lh "$F" && sudo pg_restore -l "$F" | head -3`
2. Record it at `/admin/backup` (Backup, Worked, date empty).
3. `sudo cp -a /var/www/eusam /var/backups/eusam/www-eusam-6b467f5`
4. Dry run: `DEPLOY_EXPECTED_HOST=ip-172-31-34-239 HEALTH_URL=https://edu.usamif.com/api/v1/health/ FRONTEND_PUBLISH_DIR=/var/www/eusam bash deploy/deploy.sh 10921233b1c8fd0af01a72cbc982ce798f25f397`
5. Apply: `DEPLOY_EXPECTED_HOST=ip-172-31-34-239 HEALTH_URL=https://edu.usamif.com/api/v1/health/ FRONTEND_PUBLISH_DIR=/var/www/eusam bash deploy/deploy.sh 10921233b1c8fd0af01a72cbc982ce798f25f397 --apply` (no `| tail`, no Ctrl+C)
6. Rollback (run only if there is a problem): `DEPLOY_EXPECTED_HOST=ip-172-31-34-239 HEALTH_URL=https://edu.usamif.com/api/v1/health/ bash deploy/rollback.sh 6b467f50780515361cd47bfc3200ebea20519f6b --apply` then `sudo rsync -a /var/backups/eusam/www-eusam-6b467f5/ /var/www/eusam/`
7. Flags: no flag turned on in this release. INK_STORY_ENABLED, PARTNER_REWARDS and SIM_V3_KINDS_ENABLED default OFF and have no READY smoke check in `docs/ops/SMOKE_TESTS.md`.
8. New migrations in `6b467f50..10921233` (`git diff --name-only --diff-filter=A`, paths under `/migrations/`):
   - courses `0131_inkstory` (`backend/api/courses/migrations/0131_inkstory.py`)
   - payments `0025_partner_rewards` (`backend/api/payments/migrations/0025_partner_rewards.py`)

   Total: 2, both additive (3 new tables, 3 indexes).
