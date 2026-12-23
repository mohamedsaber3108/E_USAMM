# E-USAM CLOSE-OUT CHECKLIST (owner order, 2026-12-23)

Goal: prove that **everything the owner ever asked for is built, merged, deployed and switched on**,
before new orders start. Kiro owns this file. Keep it at `docs/ops/CLOSEOUT_CHECKLIST.md`
(PR from latest `origin/main`), update it after every item, and re-read it at the start of every cycle.

## The rule for "done" (all 6, no exceptions)

A row is ✅ only when **every** box is true, each with evidence in the row:

1. **Code**: real code path, no stub (file:line).
2. **Wired**: reachable page or endpoint, linked from the nav or a caller (path).
3. **Tests**: tests for the behaviour, not only config (test name).
4. **Merged**: on `origin/main` (commit SHA).
5. **Live**: deployed (production health `commit` shows a SHA that contains it).
6. **On**: its flag is ON in production and the smoke test from `docs/ops/SMOKE_TESTS.md` passed
   (owner pastes the output; Kiro writes the date).

Anything else is ⏳ with **one exact missing thing** and who must do it (Kiro / Claude / owner).
"Needs verification", "partially", "should work" are not allowed words.

## State on 2026-12-23 (verified by Claude on GitHub)

- `main` = `6ebb6fa` (RG5 #545 + RG6 #558 merged; #546–#557 closed as included). No open PRs.
- Production: **`6ebb6fa` is LIVE** (deployed 2026-12-23 13:34 UTC, health OK, migrations courses 0131, notifications 0013, payments 0025/0026 applied). Rollback target `6b467f5`.
- Open: Claude's #559 (uv.lock was missing imapclient + email-reply-parser; the server's `uv sync` rewrote it and the first deploy try refused). Do not touch it. Until #559 is deployed, every deploy sheet starts with `git checkout -- backend/uv.lock`.
- Every new Python dependency PR must update `backend/uv.lock` (`cd backend && uv lock`) in the same PR.
- `docs/ops/KIRO_WORK_ORDER.md` is on main: its rules still apply; this checklist replaces its work queue.

## Checklist (fill every column; add any request you find that is missing)

| # | Owner request | Owner of the gap | Known gap today |
|---|---|---|---|
| 1 | Users import from Excel / paste, fixed format, "invited" state | owner (SES) | Live; file upload fix (#544) goes live with 6ebb6fa. Owner re-tests upload. Invite emails do not deliver until SES production access (OA-02). |
| 2 | Programs hub (programs, cohorts, sessions, certificates) | Kiro | Prove each page is live and its flag ON. |
| 3 | Learner ops + email: campaigns, inbox fetch/classify/draft/review (C3–C9), mail pause, digest | Kiro + owner | Inbox flags OFF; needs Gmail/IMAP connection + SES. List each flag and its smoke test. |
| 4 | Mailbox pools | Kiro | In #558. Needs admin page check after deploy. |
| 5 | Sponsor proposals (B8a) | Kiro | Live code; flag state unknown. |
| 6 | Cards replace slides (decks, live decks) | Kiro | Prove live + flag. |
| 7 | Free-form prices (P24) | owner | `PricingSettings.enforce_price_points` OFF = free prices. Write exact admin path; owner switches it. |
| 8 | AI Cost Control Center (budgets & usage tabs, caps) | Kiro | Prove both tabs live; caps enforced in `_call_api` (test name). |
| 9 | Partner attribution | — | ON (live). |
| 10 | Partner Rewards (Cilantro voucher) | Kiro | Learner flow in #558. **Missing: staff page to create rewards** (today only Django admin). Build it. |
| 11 | Arabic admin (AR10+) | Kiro | Wave 1 in #558. List every admin page still with English hard-coded text; one PR per wave until 0. |
| 12 | Admin language switch | Kiro | Wired in #558; flag ON in production. After deploy: smoke test (admin in Arabic). |
| 13 | Admin copilot (P26) | Kiro | Execute API in #558. **Missing: admin page** to propose / approve / run. Build it. |
| 14 | Simulations P25 + publish gate + 3 new kinds | Kiro | Playable in #558, flag `SIM_V3_KINDS_ENABLED` OFF. Needs a real-browser play-through (screenshots in PR). |
| 15 | Ink stories | Kiro | Live after RG5 deploy, flag OFF. Smoke test, then owner turns ON. |
| 16 | Strategy Studio (P28-14) | owner | Live. Owner turns on `STRATEGY_STUDIO_ENABLED` after the 6ebb6fa deploy and tries /strategy-studio. |
| 17 | P28 rest: Case Method, Debrief, ECD evidence, Case Writer, Sim Builder | Claude | Not built yet. Claude builds in new apps. |
| 18 | Open-source list (fsrs, h5p, React Flow, xstate, axe-core, inkjs; Mesa, PySD, Excalidraw for P28) | Kiro + Claude | Table: library, licence, where used (file), live yes/no. |
| 19 | Super Admin control plane: roles, access, audit log, feature flags page | Kiro | Prove each page live. |
| 20 | 18+ gate | Kiro | Prove still enforced (test name). |
| 21 | Gamification, leaderboards, leagues, XP rules | Kiro | Prove live + flags. |
| 22 | Backup + restore test | Kiro, then owner | Backups OK (last 12/23). The 12/20 "Restore test" entry at /admin/backup was a mistake: no real restore ran. Kiro writes exact server commands to restore the newest dump into a scratch DB `eusam_restore_test` (never `eusam_db`), compare row counts on 10 key tables, drop it. Owner runs them and records a real Restore test. |
| 23 | `CARD_AI_JUDGE_ENABLED` | owner decision | Kiro writes the 2 options (where the AI judge runs) with cost; owner picks. |
| 24 | Every remaining `*_ENABLED` flag | Kiro | For each READY flag: deploy-sheet command + smoke test, owner turns ON one per run. Target: no READY flag left OFF. |
| 25 | Docs truthful: `LAUNCH_STATE.md`, `REQUIREMENTS_TRACE.md`, `DEPLOY_PLAYBOOK.md` live history | Kiro | Updated after each deploy. |
| 26 | Owner-only items | owner | SES DKIM + production (OA-01/02), rotate leaked secrets (OA-03, OA-33, old GitHub token), disk growth (OA-04, server 92%), test accounts (OA-05), AI budget review (OA-24), server restart window. |

## Deploy facts Kiro must use (never guess)

- Repo on server: `/home/ubuntu/.openclaw/workspace-architect/E-USAM`, host `ip-172-31-34-239`, web root `/var/www/eusam`.
- Deploy: `DEPLOY_EXPECTED_HOST=ip-172-31-34-239 HEALTH_URL=https://edu.usamif.com/api/v1/health/ FRONTEND_PUBLISH_DIR=/var/www/eusam bash deploy/deploy.sh <full SHA> [--apply]`
- Flag: `sudo HEALTH_URL=https://edu.usamif.com/api/v1/health/ bash deploy/flag_enable_progressive.sh <FLAG>` (about 2 minutes, prints nothing while waiting).
- Backup before every deploy, recorded at /admin/backup with the date left empty. Disk is at 93%: say in every deploy sheet how much space the batch needs.
- Release tags are not used. Never write "I'll send the commands once a tag exists": write them for the full SHA.

## How Kiro must work on this

- Work in **the owner's chat**, one item at a time, no sub-chats, no orchestrator mode.
  Show branch, files, test command + result and PR URL for every step.
- Order: 10 → 13 → 11 → 14 → 24 → the rest. Proof rows (2, 5, 6, 8, 19, 20, 21) need no code:
  fill them from the repo and the smoke tests, in one docs PR.
- After every Claude merge, write the **deploy commands in the chat** (backup, record, copy frontend,
  dry run, apply, rollback, then one flag per run with its smoke test). Never "I'll send them later".
- Never stop while a row is ⏳ and the gap is Kiro's. "Waiting for Claude" is not a stop:
  list the PR URLs and take the next row.
- Final message when finished: the full table, every row ✅ or ⏳ with an owner-only gap, and the
  sentence: "No Kiro or Claude work is left on any owner request."
