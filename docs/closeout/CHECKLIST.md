# eusam closeout checklist (edu.usamif.com)

| Item | Value |
|---|---|
| Date | 2026-12-05 |
| Live frontend | `bcd0f21` (= fec3b88 + docs/closeout). Deployed 2026-12-05 by the owner (see "Update 2026-12-05 eusam live"). |
| Live backend | Unchanged: same code as `e63d9e45b860bb560930541445ddd883f361f63c`. No backend runtime change since e63d9e4 (the diff e63d9e4..bcd0f21 is frontend only, plus one backend test file and docs). |
| Live evidence | Server output from the owner: `git rev-parse` before = e63d9e4, clean tree; fast-forward to bcd0f21; `npm ci` and vite build passed (BUILD-OK, 3469 modules); rsync to `/var/www/eusam`. chat-3 public checks 2026-12-05 14:52 UTC: home 200, `index.html` loads `assets/index-MJsd2U6-.js` and `index-B_18-PzY.css` (the build's files), the JS holds the skip-link code, `/api/v1/health/` healthy, `eusam-backend` healthy, worker, db and redis up and unchanged. |
| Server | Hostname `the production host` (the sheet said "agent-ai": wrong). Repo `/home/ubuntu/.openclaw/workspace-architect/E-USAM`. Disk 95-96% full (2.9G free of 58G): see REMAINING P1. |
| Frontend backup | `/var/www/eusam.rollback-2026-12-02b` (5.2M). |
| Main sha | `bcd0f21` (origin/main, 2026-12-05). Code is the same as `fec3b887f2923c98a0488f9852e140b167c4c1d1` plus docs/closeout. |
| Live to main | Done. `e63d9e4..bcd0f21` = #81, #83 (frontend), 1 backend test file, docs. |
| Course-creation engine | ON HOLD by the owner. |

## How to read the marks

- Built and Merged: ✅ only with a PR number and merge sha in Notes.
- Deployed (pass 2 rule): the live sha `e63d9e4` is recorded, not read from the server. So a merged row that is an ancestor of it is ❓ (should be live, not proven). ✅ stays only for the first row (health 200 seen by chat-3). ❌ stays for #81 and #83 (chat-3: not live). Ancestry was checked with `git merge-base --is-ancestor`: 67e0cd8, 9faa7b0 and 9b627b1 exit 0 against `e63d9e4`. ff2a669 exits 1. All other merges below are on the first-parent line before `e63d9e4`, so they are ancestors too.
- Verified live: ✅ only for a check that chat-3 or the owner ran. Only the health check above was reported. No owner result for the per-feature live checks (DEPLOY_NOW-3 step 12, DEPLOY_BATCH "Live check after deploy") is written in any file I read. Those rows are ❓.
- ★ = requested since 2026-11-27 (order 019 rows, PRs #59 and later).

## Features

| Feature | Requested | Built | Merged to main | Deployed | Verified live | Notes |
|---|---|---|---|---|---|---|
| Site up, API, database, cache, frontend bundle | ✅ | ✅ | ✅ | ✅ | ✅ | Health 200 healthy, 2026-12-05 14:06 and 14:52 UTC (chat-3). Home 200 and live `index.html` loads the new bundle (`index-MJsd2U6-.js`, `index-B_18-PzY.css`) at 14:52. Home page and sitemap 200 were checked 2026-11-27 (episodic record). Health is not a check of any feature below. |
| Old-team base (PRs #1, #2, #4 to #9 old team, dark mode, AI coach, legal pages, neutral UX) | ✅ | ✅ | ✅ | ❓ | ❓ | Merges 224ae3f, 356a721, 3517a89, c388639, f327fa2, fe30345, fb97b14, a147742, 00a45c5, 8a69256. Live 9b627b1 includes them. No owner feature check recorded. |
| Security batch 1: sandbox staff-only #2, bundle enrol needs payment #6, public routes #7, admin permission gaps #8, personal bundle privacy #9, auth rate limits #12, admin escalation #13, bad input 400 #14, webhook signature first #15, Origin check #19, promo redeem #17 | ✅ | ✅ | ✅ | ❓ | ❓ | 88534ed, c991992, e8b8e90, 9e9b1c5, 8475c08, 1f8c74d, 0fafa27, 32fdb0b, a5eec9c, 66d4f4e, 11a3b35. Pre-deploy steps (NUM_PROXIES, X-Real-IP, Redis) are in DEPLOY_BATCH. No result recorded. |
| Masar suggests, never auto-enrols #5 | ✅ | ✅ | ✅ | ❓ | ❓ | d60e3f4. Old PR #1 is superseded (see Branches). |
| Tests and docs: route permission matrix #4, users/auth tests #10, readiness #3, pricing note #37, learning research #45 | ✅ | ✅ | ✅ | ❓ | ❓ | 3de810f, 7881e9e, 31a64f7, 2b2d4a8, 7a7bc88. Tests and docs: nothing to see live. |
| Button asChild crash #16, nav and Back fix #46, flaky rate-limit test #21 | ✅ | ✅ | ✅ | ❓ | ❓ | 8758a7d, b8ddf05, 397d381. #46 live check at 360 px not done before merge, and not recorded after. |
| AI: health probe #18, PII masking #25, daily cost cap #26, server coach history #27, admin AI read-only + kill switch #35, plan previews #50 | ✅ | ✅ | ✅ | ❓ | ❓ | ffead05, bfbdaa0, d24ea8a, d18281f, 7b360a0, a927993. Needs a cron line on the server for #18 (DEPLOY_BATCH). |
| Admin: backup status #29, #30; integrations #31, #32; feature switches #33, #34; race fix #47; monthly report #28 | ✅ | ✅ | ✅ | ❓ | ❓ | 8395682, f025250, 70232e5, 5269a52, 40a6257, 9a1fbe4, c524f3a, 3304bb8. |
| Admin shell, grouped menu, env bar (ADM-01) #44 | ✅ | ✅ | ✅ | ❓ | ❓ | 4247f57. |
| Admin command palette Ctrl+K (ADM-02) #53, #56, #58 | ✅ | ✅ | ✅ | ❓ | ❓ | 5389cbf, c85881e, 0c0181f. |
| Admin audit log viewer (ADM-05) #54 | ✅ | ✅ | ✅ | ❓ | ❓ | 12484bb. Database-level lock and actor email are parked (matrix O19-11c). |
| SEO course pages #24, career course API #23, course cards and sort #48 | ✅ | ✅ | ✅ | ❓ | ❓ | 8f60236, ff0c125, 370d390. |
| Official USAM PNG logo #55 | ✅ | ✅ | ✅ | ❓ | ❓ | 13eeb96. Safari not tested. |
| Self-hosted fonts #49 | ✅ | ✅ | ✅ | ❓ | ❓ | 7471d8f. Needs the by-hand nginx CSP change. No file says the owner did it. |
| Logical CSS for RTL #22, #51; reduced motion #20, #40 | ✅ | ✅ | ✅ | ❓ | ❓ | 9ab845f, 4f828ed, 40c2bac, 6b08070. No RTL screenshots were taken (no browser). |
| ★ Motion tokens and page transitions, part 1 (FE-03) #57 | ✅ | ✅ | ✅ | ❓ | ❓ | 8b567a0. Part 2 is built but not merged (see Branches). |
| ★ Landing 5 s skippable intro (FE-04) #59 | ✅ | ✅ | ✅ | ❓ | ❓ | 0f4daae. LCP not measured. |
| ★ Public write endpoints reviewed, client-IP throttles (SEC-11 part 1) #60 | ✅ | ✅ | ✅ | ❓ | ❓ | 07c5421. By-hand step: gunicorn on 127.0.0.1:8002 only. Not recorded. |
| ★ Silent excepts log at debug (SEC-11 part 3a) #68 | ✅ | ✅ | ✅ | ❓ | ❓ | 8b2a7e8. |
| ★ Staff 12 h sessions, sign out everywhere (SEC-10 part 1, UI) #61, #64 | ✅ | ✅ | ✅ | ❓ | ❓ | d895661, 17b7987. Staff must sign in again once. Migration users 0009. |
| ★ Token refresh reads refresh cookie (SEC-10 follow-up) #63 | ✅ | ✅ | ✅ | ❓ | ❓ | b64cc87. |
| ★ Admin AI tool arguments checked, CSRF on chat (SEC-15 part 1) #66 | ✅ | ✅ | ✅ | ❓ | ❓ | ae35808. |
| ★ Guided mode per course, cards open in order (O19-3.2b) #62; staff switch learning mode #78 | ✅ | ✅ | ✅ | ❓ | ❓ | 2e1ad9b, 9991b51. Migration courses 0111. |
| ★ Continue where you stopped card (FE-23 part 1) #65 | ✅ | ✅ | ✅ | ❓ | ❓ | 9faa7b0. Part 2 (notes, bookmarks, favourites) not built. |
| ★ Admin user timeline, notes, time-limited grants (ADM-22 part 1, API) #72 | ✅ | ✅ | ✅ | ❓ | ❓ | 67e0cd8. Migration admin_ai 0005. Admin page is part 2, not merged. |
| ★ Worker under uv run, health check not throttled #75; deploy scripts uv run #52 | ✅ | ✅ | ✅ | ❓ | ❓ | a706571, 8bea040. |
| ★ /admin/courses lists drafts, Publish works, learning-mode select #79 | ✅ | ✅ | ✅ | ❓ | ❓ | e63d9e4 (the live sha). |
| ★ Archived badge on /admin/courses #81 | ✅ | ✅ | ✅ ff2a669 | ✅ | ❓ | Deployed 2026-12-05 in bcd0f21 (frontend rsync). The badge is not seen yet: owner browser check, DEPLOY_NOW-FOLLOWUP-3 step 8. |
| ★ Focus moves to main after page change, skip link AR/EN (FE-03 part 3) #83 | ✅ | ✅ | ✅ fec3b88 | ✅ | ❓ | Deployed 2026-12-05 in bcd0f21. chat-3 saw the skip-link code in the live JS only. The skip link on screen and the focus move are owner browser checks, FOLLOWUP-3 step 8. |
| ★ SEC-11 part 2, probe of every route #67 | ✅ | ✅ | ❌ | ❌ | ❌ | Branch `eusam/fix-sec11-part2`, review round 4 per PRS.md. |
| ★ Admin health view fixed error text #69 | ✅ | ✅ | ❌ | ❌ | ❌ | Branch `eusam/fix-health-errors`. Reviewer APPROVE, judges-ready. |
| ★ Refresh token works once, one refresh at a time #82 | ✅ | ✅ | ❌ | ❌ | ❌ | Branch `eusam/fix-refresh-blacklist`. PR number is from the commit subject. |
| ★ Admin users page part 2 (#76) and #74 lows | ✅ | ✅ | ❌ | ❌ | ❌ | Branches `eusam/feat-admin-users-part2`, `eusam/fix-admin-users-lows`. |
| ★ Player notice when learning mode changes #80 | ✅ | ✅ | ❌ | ❌ | ❌ | Branch `eusam/feat-mode-change-notice`. |
| ★ Motion tokens part 2 (dialog, sheet, button) | ✅ | ✅ | ❌ | ❌ | ❌ | Branch `eusam/feat-motion-part2`. PR number #70 or #71: not matched in any file. |
| ★ Practice standard part 1 #73 and learner practice panel #77 | ✅ | ✅ | ❌ | ❌ | ❌ | Branches `eusam/feat-practice-standard`, `eusam/feat-practice-standard-page`. #73 carries migration practice 0003. |
| ★ Refund ledger failure logs at error (#68 lows) | ✅ | ✅ | ❌ | ❌ | ❌ | Branch `eusam/fix-sec11-lows`. No PR number found. PRS.md says "building". |
| Deploy and rollback scripts #36 (never run in full) | ✅ | ✅ | ✅ | ❓ | ❓ | 9b627b1. T-22 stays open (staging, restore proof, CI job, alerts). |
| Admin RBAC roles, permission registry, step-up guard (ADM-03, ADM-04, O19-11b) | ✅ | ❌ | ❌ | ❌ | ❌ | Queued in PRS.md. Not built. |
| Admin KPI dashboards, event catalog, inbox, settings, CMS (ADM-10, 18, 21, 28, 29, 31) | ✅ | ❌ | ❌ | ❌ | ❌ | Queued. Not built. |
| Courses: versions, instructor module, XP rules, certificates, scheduled AI reports (ADM-15 to 17, 19, 20) | ✅ | ❌ | ❌ | ❌ | ❌ | Queued. Not built. |
| Admin AI agent platform and cost board (ADM-13, ADM-14) | ✅ | ❌ | ❌ | ❌ | ❌ | Queued. Base is #35 and #26. |
| Organisations (B2B), instructor role, program types (O19-3.1a, 3.1b, 3.3) | ✅ | ❌ | ❌ | ❌ | ❌ | Queued with a default taken (owner may change). |
| Practice in every domain, activity types, move Practice into Education (FEAT-01, O19-4b, 4c) | ✅ | ❌ | ❌ | ❌ | ❌ | Queued. Part 1 of the standard is the unmerged #73. |
| Masar modes, Socratic guard, path engineer, retention, mastery (AI-08 to 17) | ✅ | ❌ | ❌ | ❌ | ❌ | Queued. Not built. |
| Frontend: state animations, brand tokens, empty states, onboarding tour, footer, catalogue filters (FE-05, 06, 10, 16, 18, 21) | ✅ | ❌ | ❌ | ❌ | ❌ | Queued. Not built. |
| Simulations: move into Practice hub, engine rebuild, V3 (FE-09, O19-3.5, FEAT-03) | ✅ | ❌ | ❌ | ❌ | ❌ | Queued. Not built. |
| Testing: CI green gate, axe, Playwright, route smoke, AI eval, recovery, RTL QA (TST-04 to 08, 10, 14 to 19) | ✅ | ❌ | ❌ | ❌ | ❌ | Queued. CI had been paused; a local CI gate is used. |
| Mastercard payments (FEAT-20, SEC-17, SEC-18, TST-09) | ✅ | ❌ | ❌ | ❌ | ❌ | Blocked by the owner (provider, PAYMENTS_ENABLED). Stays off. |
| Diploma and course creation engine (O19-3.1c) | ✅ | ❌ | ❌ | ❌ | ❌ | ON HOLD by the owner until product specs. |
| Full Arabic pass, USAM logo on every page, Practice move (order 017) | ✅ | ❓ | ❓ | ❓ | ❓ | Logo #55 and RTL CSS are merged. A full Arabic audit is not recorded as done. Practice move is queued. |

## Branches

Remote branches not merged into origin/main (`git branch -r --no-merged origin/main`, 20 branches). Last commit is `sha, date, subject`.

| Branch | Last commit | PR | State |
|---|---|---|---|
| `eusam/fix-sec11-part2` | 2ccc97b, 2026-11-30, test(security): probe sets the career key, no throttle stand-ins (SEC-11 part 2, review r3) | #67 | Unfinished: in review, round 4 per PRS.md. |
| `eusam/fix-health-errors` | fc9c484, 2026-11-30, admin health view returns fixed error text | #69 | Complete. Reviewer APPROVE, judges-ready. |
| `eusam/fix-sec11-lows` | dd8b7e9, 2026-11-30, refund ledger failure logs at error | none found | Unfinished: PRS.md says "building". |
| `eusam/feat-motion-part2` | 426cde8, 2026-11-30, dialog, sheet, button use motion tokens (FE-03 part 2) | #70 or #71 | Complete, waiting for judges. Which number: check. |
| `eusam/feat-admin-users-part2` | ddc418b, 2026-12-02, admin users page: bidi emails, focusable lists (#76 review) | #76 | Complete, waiting for judges. |
| `eusam/fix-admin-users-lows` | e5bcc2e, 2026-12-02, a suspended user has no grant (#74 review) | #74 | Complete, waiting for judges. |
| `eusam/feat-mode-change-notice` | 176c377, 2026-12-02, player notice live region (#80 review) | #80 | Complete, waiting for judges. |
| `eusam/feat-practice-standard` | 5b9572b, 2026-12-02, reply with no score is unevaluated (#73 review) | #73 | Complete. Has migration practice 0003: do not deploy with the frontend-only sheet. |
| `eusam/feat-practice-standard-page` | 21c8a48, 2026-12-02, practice panel named list (#77 review) | #77 | Complete, stacked: includes the 2 commits of #73. Merge #73 first. |
| `eusam/fix-refresh-blacklist` | 6a81498, 2026-12-02, lock API failure falls back to a plain refresh (#82 review) | #82 | Complete, waiting for judges. |
| `eusam/test-practice-legal-coach` | 072fc3f, 2026-11-27, Merge main into the branch | #11 | Superseded: content merged via #14 (32fdb0b). Owner may close. |
| `feat/masar-no-auto-enrol` | 1aec3b3, 2026-11-23, suggest courses instead of auto-enrolling | #1 | Superseded by #5 (d60e3f4). Owner may close. |
| `production-ready` | 4249ccf, 2026-07-14, guard silk URLs behind DEBUG | none | Old team. Its PR #2 merged earlier (356a721); this later commit is not in main. Not reviewed. |
| `setup/local-development` | c2193d4, 2026-06-26, seed scripts and backend config | none | Old team. Unfinished, not reviewed. |
| `fix/phase-0-critical-fixes` | c947676, 2026-08-09, complete implementation file | none | Old team. Superseded by later main work. Not reviewed. |
| `local/server-agentai/fix-phase-0-critical-fixes` | 04c0961, 2026-08-10, merge of the branch above | none | Duplicate of the branch above. |
| `local/server-agentai/stash-mvp-ready-v1` | fc1ef6a, 2026-06-26, WIP on mvp-ready-v1 | none | Unfinished stash. |
| `local/docs/legal-privacy-master-audit` | edf505a, 2026-10-20, Phase 0 audit docs | none | Docs. Its PR #8 merged earlier (a147742). |
| `archive/reflog-pc-2026-11-24` | cb5cd1f, 2026-11-24, reflog-only commits from PC | none | Archive. Keep, do not merge. |
| `archive/untracked-docs-2026-11-24` | dfe8de7, 2026-11-24, 7 untracked report docs | none | Archive. Keep, do not merge. |

## Update 2026-12-05 eusam live

New facts from the owner's server output and chat-3's public checks (14:52 UTC). Docs only. Worktree branch `closeout/2026-12-05-live`, from origin/main bcd0f21.

- Server hostname is `the production host`, not "agent-ai". Repo `/home/ubuntu/.openclaw/workspace-architect/E-USAM`. Live before: `e63d9e4` (server `git rev-parse`), clean tree.
- Frontend backup: `/var/www/eusam.rollback-2026-12-02b` (5.2M).
- Fast-forwarded to `bcd0f21`. Diff from e63d9e4: frontend only, one backend test file, docs. So the backend runtime is unchanged.
- `npm ci` and the vite build passed (BUILD-OK, 3469 modules). rsync published to `/var/www/eusam`.
- chat-3 checks: home 200; new assets `index-MJsd2U6-.js` and `index-B_18-PzY.css` load and match the build; the JS has the skip-link code; `/api/v1/health/` healthy; `eusam-backend` healthy; worker, db, redis up and unchanged.
- Marks changed: #81 and #83 Deployed ✅. Verified live ✅ only on the frontend bundle and health (first row). Skip link on screen, focus move and Archived badge stay ❓ (owner browser checks, DEPLOY_NOW-FOLLOWUP-3 step 8).
- New P1 in REMAINING: disk 95-96% full (2.9G free of 58G). New P1: npm audit triage, 31 vulnerabilities in frontend packages (15 moderate, 13 high, 3 critical). Not triaged here.
- Not run by this pass: tests, gh, any server command. All facts are from the reports above.

## Not checked

- No GitHub PR state was read (no network). PR numbers come from PRS.md and commit subjects.
- Server facts for the frontend (2026-12-05) come from the owner's pasted output and chat-3's public checks. Older rows still rest on the recorded e63d9e4.
- Merge shas of #2 to #43 were not each tested with `is-ancestor`. They are on the first-parent line before `e63d9e4`.
- Whether the owner did the nginx CSP step for fonts: not recorded.
- Homepage sends no CSP header (parked, chat-3).

## Pass 2 (2026-12-05): 71 rows checked, 28 fixed

Checked: 51 feature rows, 20 branch rows, and the REMAINING and VERIFY_COMMANDS files. Base used: pass 1 commit ae35030 on top of main fec3b88. The docs-only merge 0a1fe1e is not in this clone (no fetch allowed), so it was not checked.

Fixed:
1. 27 feature rows had Deployed ✅ with the live sha only recorded. Changed to ❓ (brief rule 3). The reading rule in "How to read the marks" now says so.
2. The reading rule text for "Deployed" was rewritten (1 text fix). Total 27 rows plus 1 rule = 28.

Confirmed, no change:
- Branches: `git branch -r --no-merged fec3b88` lists the same 20 branches plus `origin/closeout/2026-12-05` (pass 1 docs branch, not work). Last commit sha, date and subject match for all 20.
- Merge shas: all cited merges exist and are on the first-parent line of main. 224ae3f, 356a721, 3517a89 and c388639 exist and are ancestors of `e63d9e4` (exit 0). `ff2a669` is not an ancestor of `e63d9e4` (exit 1). `rev-list --count e63d9e4..fec3b88` = 5.
- VERIFY_COMMANDS: steps 3, 6, 7 and the undo match DEPLOY_NOW-FOLLOWUP-1, -2 and -3 (REPO path, rollback folder 2026-12-02b, `npm ci --legacy-peer-deps=false`, rsync lines).
- REMAINING: every ❌ and ❓ item has a priority. The two newest live facts do not change it: #81 and #83 stay "not deployed".

Open points, not fixed (no evidence in files):
- PRS.md has no row for #70, #71, #74, #76, #77, #80, #82. PR numbers come from commit subjects.
- REQUIREMENTS_MATRIX.md still says "open PR #41 (race fix)" for ADM-06. The merge is #47 c524f3a. Fix the matrix in usam-ops-status.
- PRS.md row for #17 still reads "draft, held". The merge 11a3b35 is on main.
- The `rev-list` count of 5 and the branch list are from the local clone. They need a fetch to include 0a1fe1e.
