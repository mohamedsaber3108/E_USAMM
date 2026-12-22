# KIRO WORK ORDER — E-USAM (edu.usamif.com)

Owner order, 2026-12-22. Keep a copy at `docs/ops/KIRO_WORK_ORDER.md` in your first PR.
**Re-read this file at the start of every cycle and after every context reset.** Then read
`docs/ops/KIRO_STATE.md` (you keep it, see section 2) to know where you stopped.

Repo: `mohamedsaber3108/E_USAMM` only. Ignore E-Career.

---

## 0. Where things stand (verified on GitHub by Claude, 2026-12-22)

- Live on production: `main` at `6b467f5` (RG4: inbox C3/C5/C6/C8, sponsor proposals B8a,
  Strategy Studio, people import template). Deployed by the owner 2026-12-22 12:02 UTC.
- Merged to main after that: #544 (people import file upload fix).
- Claude's integration PR **#545 (RG5)** carries: #522, #523, #524, #526, #528, #536 (with #525),
  #530, #531, #532, #533–#535, #537–#543, #544. Do not touch these branches any more.
  They will be closed as included when #545 merges.
- **Held, NOT merged — you must redo them:**
  - **#527 copilot execute tools.** The executor is a stub (`_execute_stub`), nothing runs,
    and the confirmation token comes from the caller, so it proves nothing.
  - **#529 Arabic admin.** The new `AdminDashboard.tsx` / `AdminUserList.tsx` are not imported
    anywhere (dead code), and it edits `en.json` / `ar.json` directly. That is not AR10+.
- From your own trace (#532) and flag audit (#533–#542): about 20 flags do nothing.

## 1. Rules (breaking any = stop and report it)

1. Every task: `git fetch origin` → branch from latest `origin/main` → one PR. No PR = not done.
2. Never merge to main. Claude integrates; the owner deploys. Never run commands on production.
   The agents host `ip-172-31-43-214` is not production.
3. Never touch branches in an open Claude PR. Claude owns `backend/api/strategy_studio/`,
   and new P28 apps (`case_method`, `debrief`). You own `backend/api/simulations/`.
4. Migrations additive only. New flags default OFF via `practice_v2_flag(...)`.
   No force push, no direct push to main, no secrets anywhere.
5. Frontend: translations only in `frontend/src/i18n/modules/<id>.en.json` / `.ar.json`.
   Semantic colours only (WT-07 guard). New route prefixes go in `OTHER_TIERS` in
   `backend/api/core/tests_route_permissions.py`. Register features in `api/core/feature_registry.py`.
6. A feature is done only when **all** are true: real code path (no stub), reachable page or
   endpoint, wired into navigation or a caller, gated by its flag, tests for the behaviour
   (not only config), en + ar text, CI green on GitHub. Tests-only or docs-only is NOT done.
7. Before each PR run: `manage.py check`, `makemigrations --check`, backend tests of touched apps,
   `npx tsc --noEmit`, vitest of touched files. If GitHub CI is red, fix it before the next item.
   Known flaky tests (H5P upload 409, DeckJoin "Share a thought", PackTests too_large): rerun once,
   then fix the test if it fails again.

## 2. How not to forget or stop

- Keep `docs/ops/KIRO_STATE.md` in its own branch `eusam/kiro-state`, one PR kept open, updated
  after every item: `item | branch | PR URL | CI | next step`. Push after each update.
- After you open a PR, start the next item at once. Do not wait for review or for the owner.
- Never end a cycle with "waiting for Claude" or "waiting for the owner" while any item in
  section 3 is open. Asking Claude to merge is done by listing PR URLs in your report, then
  continuing.
- Only these are owner-only: SES/AWS console, secrets, money, server commands. Everything else:
  you decide and do.
- If blocked: write the exact error, file, what you tried, next attempt into KIRO_STATE.md,
  then move to the next item.

## 3. Work queue (in this order, no pauses)

| # | Item | What "done" means |
|---|---|---|
| 1 | **Copilot execute tools (P26), redo #527** | Real executors for the allow-list (publish/unpublish course, send notification, add course to bundle). Confirmation issued and checked by the server, reusing `admin_ai/agent_approval.py` (one-time, expires, bound to user + tool + args hash). Audit record per run. Permission checks. Hard deny secrets, deletions, refunds, roles (test each). Flag `ADMIN_COPILOT_WRITE_ENABLED` OFF. Close #527 as replaced. |
| 2 | **Arabic admin AR10+, redo #529** | Translate and RTL-fix the **existing** admin pages (`frontend/src/pages/Admin*.tsx`) that still have English hard-coded strings. List the pages in the PR. Side i18n files only. One PR per ~8 pages. Delete the dead components from #529 by closing it. |
| 3 | **Partner Rewards learner flow** (models are in #545) | API: list rewards, claim on milestone, show code; uniqueness, expiry, per-user limit, throttle, audit; learner page; admin list of claims; en/ar; tests. Flag `PARTNER_REWARDS_ENABLED` OFF. |
| 4 | **Dead flags (~20 from your audit)** | For each: wire it to the feature it names, or open one PR that removes it with a test proving no code reads it. List each flag and your choice in the PR. Start with `ADMIN_LANGUAGE_ENABLED` (it is ON in production and does nothing: wire it). |
| 5 | **Mailbox pools** (#532 says no model) | Model, admin, link to inbox fetch, tests, flag OFF. |
| 6 | **P25 sims: playable** (#528 adds 3 engine kinds) | Learner can start each new kind from the simulation page; spec examples; publish gate passes; tests. |
| 7 | **C6 fix1 inbox review** (you started it) | From latest main. Block edit after approve, no writes on GET, paging + filters, mask email. Tests. |
| 8 | **REQUIREMENTS_TRACE.md** | Update after each merge; every row must point at a file and a test. |

## 4. Deploy sheet (you must write it for every batch)

After Claude merges a batch, open a PR updating `docs/ops/DEPLOY_PLAYBOOK.md` "Live history" plus
a section `## Next deploy` with, filled in for the new main SHA:

1. Backup: `sudo mkdir -p /var/backups/eusam && F=/var/backups/eusam/eusam_db_$(date -u +%Y%m%dT%H%MZ)_pre-<release>.dump && sudo -u postgres pg_dump -Fc eusam_db | sudo tee "$F" >/dev/null && ls -lh "$F" && sudo pg_restore -l "$F" | head -3`
2. Record it at `/admin/backup` (Backup, Worked, date empty).
3. `sudo cp -a /var/www/eusam /var/backups/eusam/www-eusam-<current short SHA>`
4. Dry run: `DEPLOY_EXPECTED_HOST=ip-172-31-34-239 HEALTH_URL=https://edu.usamif.com/api/v1/health/ FRONTEND_PUBLISH_DIR=/var/www/eusam bash deploy/deploy.sh <full SHA>`
5. Apply: same line + `--apply`. No `| tail`, no Ctrl+C.
6. Rollback: `DEPLOY_EXPECTED_HOST=ip-172-31-34-239 HEALTH_URL=https://edu.usamif.com/api/v1/health/ bash deploy/rollback.sh <previous full SHA> --apply` then `sudo rsync -a /var/backups/eusam/www-eusam-<short>/ /var/www/eusam/`
7. Flags, one per run: `sudo HEALTH_URL=https://edu.usamif.com/api/v1/health/ bash deploy/flag_enable_progressive.sh <FLAG>` — only flags whose feature is live, with the page to check from SMOKE_TESTS.md.
8. List the new migrations of the batch.

## 5. Report format (Arabic, every 3 items, then keep working)

`البند | رابط الـ PR | الـ CI | الاختبارات | الفلاج | الحالة الافتراضية | الخطوة الجاية`

No PR URL = not done. Never write "done" for a stub, a tests-only change or dead code.
