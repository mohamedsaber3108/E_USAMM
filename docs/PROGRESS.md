# PROGRESS (the only tracker)

## LIVE BOARD (2026-12-07)

Source: the Lead's facts of 2026-12-07 and the audit below. PR state was not re-read from GitHub for this board. The older board further down is history.

### Overall
34% = plan tasks in live code / 254 tasks. Live code = tag `release-20261206-5` = 86 tasks.
Merged to main but not deployed: 18 PRs today.

### Agents
| Agent | Package | Branch / PR | Status | Started | ETA |
|---|---|---|---|---|---|
| A1 | Docs and release scripts | `eusam/chore-deploy-release-6-script` (cd9f5e0), `eusam/docs-features-launch-state` (PR 258) | Script commit pushed. This board in progress. | 2026-12-07 | Lead sets |
| A2 | Admin pages: approvals, xp-rules, flag "wired" badge | not opened yet | Working | 2026-12-07 | Lead sets |
| A3 | AI Control T11 and T13 | not opened yet | Working | 2026-12-07 | Lead sets |
| A4 | Learn entry button and fallback | PR 259 | Open | 2026-12-07 | Lead sets |
| A5 | P17 T4 | PR 226 | Open | 2026-12-07 | Lead sets |
| A6 | Simulation visible to users | PR 262 | Open | 2026-12-07 | Lead sets |
| A7 | Fix for the PR 246 CI failure | PR 246 | Working | 2026-12-07 | Lead sets |
| A8 | Payment result pages | new PR | Working | 2026-12-07 | Lead sets |
| A9 | P15 T2 | not opened yet | Working | 2026-12-07 | Lead sets |
| A10 | Round 2 review | n/a | Working | 2026-12-07 | Lead sets |

Started and ETA are not recorded in any file. "Lead sets" means the Lead fills the ETA.

### Done today (merged to main, not deployed)
PRs 218, 220, 224, 225, 227, 228, 229, 231, 232, 233, 234, 235, 238, 240, 241, 242, 243, 244. That is 18.

### Ready queue
- Merge the AI Control page (`/admin/ai-control` is now on main for staff).
- The learn entry button (PR 259) and the simulation screens (PR 262).
- Practice v2 branches in order: T2, T4, T6, T9.
- P10 programs as one package, then upload `eusam/feat-p10-t4-program-certificate` (it is local only).
- Links for `/pricing`, `/certificates`, `/my-path`, `/simulations/history`.

### Blocked, and what the owner must do
| Item | Owner action |
|---|---|
| `AI_VAULT_ENABLED` | Set `AI_CREDENTIALS_MASTER_KEY` on the server (name only). Until then the flag stays off. |
| `PAYMENTS_ENABLED` | Stays off. Needs sandbox end to end and Mastercard inputs first (hard stop). |
| 400-day event retention (`feat-privacy-retention-400d`) | First-time legal text: the owner must decide. |
| `ENTITLEMENTS_ENFORCE` | No code reads it yet. No owner action; code first. |
| Synthetic checks timer (P12) | The owner decides whether to turn the unit on. |

### Last deploy
`release-20261206-5`, 2026-12-06 15:39 UTC, PASS.

### Next deploy
`release-20261207-6`, from main after CI is green.
Merges: 218, 220, 224, 225, 227, 228, 229, 231, 232, 233, 234, 235, 238, 240, 241, 242, 243, 244.
Flags turned ON in the same run, after the check passes: `JOURNEY_V2_ENABLED`, `SIM_ENGINE_V2_ENABLED`.
Script: `deploy/release/deploy_release_v5.sh` (cd9f5e0). It writes the real commit for health and turns each flag on one at a time. A flag that fails its check goes back to off.

## Audit: built vs visible (2026-12-07)

Code reading only. No network, no tests, no changes. Sources: main `5588299`, tag `release-20261206-5` = `090ae91`, `origin/eusam/*` branches, this file, `VISIBILITY_2026-12-06.md`. Full original (Arabic): `/home/ec2-user/projects/usam-ops-status/outputs/eusam/reports/AUDIT_BUILT_VS_VISIBLE_2026-12-07.md`.

### Short answer
| List | Count |
|---|---|
| Merged, not deployed | 8 PRs (at the time of the audit) |
| Deployed but switched off | 14 flags |
| Works, but no menu link | 7 pages |
| Reachable but broken (from code) | 3 |
| Unpushed local work | 1 branch with no copy on origin, and 4 local branches with no correct upstream |
| `/admin` routes missing from the menu on main | 0 (20 of 20 are there) |

Main finding: nothing links to `/learn/:slug` (the journey player). `CourseDetail.tsx` and `MyLearning.tsx` open `/player/:slug` only. Turning on `JOURNEY_V2_ENABLED` shows nothing to a visitor.

Not checked: PR numbers 237 to 257 (the audit used branch names). The "default" flag value is read from `base.py` on main. The live state is from the Lead's list (all off). "Menu link" means a `to=` or `href=` in `Navbar.tsx`, `Footer`, `Dashboard`, `QuickActions` or `adminConfig/navConfig`. A link inside another component may be missed. "Works end to end" was not tested: it needs a live probe (see the probe results below).

### A. Merged to main
Dep = deployed in tag -5. "ORPHAN" = no menu link or button on main.

| Feature | PRs | Deployed | Flag (default) | In menu? | URL | Problem and fix |
|---|---|---|---|---|---|---|
| Journey service, API and `/learn` player | 95, 99, 103, 106, 108, 111 | yes | `JOURNEY_V2_ENABLED` (off) | ORPHAN | `/learn/:slug`, `/api/v1/courses/<slug>/journey/outline/` | No link to `/learn`. Fix: a "start the journey" button in `CourseDetail.tsx` and `MyLearning.tsx`, shown only when `/api/v1/flags/` returns the flag and `structure_version=2`. Owner A4. The pilot course (P01-T12, branch `feat-p01-t12-pilot-journey`) is not merged. |
| MCQ card and server grader | 118, 119, 120, 121, 123, 126, 128 | yes | `JOURNEY_V2_ENABLED` | ORPHAN (inside `/learn`) | `/api/v1/courses/<slug>/journey/card/<id>/attempt/` | Same `/learn` problem. A5. |
| ConceptMastery, card quality rules | 144, 151, 162 | yes | none | no screen | none | No screen. Add a read panel in `/admin/content-standards` (A5). |
| Drag and order cards (`order_steps`, `match`) | 202 | yes (-4) | `JOURNEY_V2_ENABLED` | ORPHAN (inside `/learn`) | `/learn/:slug` | Same `/learn` problem. A5. |
| Sim v2 engine and API | 134, 138, 147, 156, 158, 170 | yes | `SIM_ENGINE_V2_ENABLED` (off) | ORPHAN (no React page) | `/api/v1/simulations/sim/v2/sessions/` | No screen on main. Branch `feat-p05-t5-t6-operate` adds `SimulationPlayV2.tsx` and a link. A6. |
| Sim certificate, balance job, adapter | 197, 207, 208 | yes (-4) | none | no screen | none | No screen, no link to `/admin/certificates`. A6. |
| Sim v2 scenarios | 229 | no | `SIM_ENGINE_V2_ENABLED` | ORPHAN | `/api/v1/simulations/sim/v2/scenarios/` | No screen. Merge branch `feat-p05-t3-t4-briefing` (A6). |
| Practice server grading | 198 | yes (-2) | none | yes (`/practice`) | `/practice`, `/api/v1/practice/problems/` | No problem seen. |
| ItemTemplate and generator | 214, 211 | yes (-4) | `PRACTICE_V2_ENABLED` (off) | no screen | none | `/api/v1/practice/v2/*` is not on main. It comes from branch `feat-p14-t5-t6-practice-v2-api`. A7. |
| Admin shell and sidebar | 113 | yes | none | yes | `/admin` | None. |
| Feature flags API and page | 100 | yes | `FeatureFlag` table | yes | `/admin/feature-flags`, `/api/v1/flags/` | Flags have no effect: `flags.py` says no feature reads `is_enabled()`. Fix: wire each module to `is_enabled()` (A2, `backend/api/admin_ai/flags.py`). |
| Permissions, access, approvals, staff MFA | 96, 98, 107, 110, 140 | yes | `ADMIN_MFA_REQUIRED` | no approvals page | `/mfa-verify` | No page for approval requests (`ops.ApprovalRequest`). A2: add `/admin/approvals`. |
| Billing: models, seed registry, UserPackage, resolver | 173, 196, 209 | yes | `ENTITLEMENTS_ENFORCE` (off) | ORPHAN | none | No code reads the flag. `entitlements.has()` is called by no view. Fix (A3): call `can_access_course` and the usage counter in `courses/views`. `billing/urls.py` comes with the P13C branch. |
| Payments: kill switch, order ref v2, promo, receipts, bundle v2 | 141, 149, 155, 165, 168, 171, 199 | yes | `PAYMENTS_ENABLED`, `ORDER_REF_V2`, `PROMO_ENGINE_V2`, `RECEIPTS_ENABLED`, `ORDER_BUNDLE_V2_ENABLED` (all off) | yes (`/checkout/:slug`) | `/checkout/:slug`, `/api/v1/payments/promo/preview/` | `/admin/finance` does not show receipts or the new order list. P07-T3 and T4 are not built. A8. |
| Knowledge: rights, chunks, retrieve, grounding | 137, 143, 150, 159, 169 | yes | `KB_PUBLIC_LIBRARY_ENABLED`, `KB_GROUNDING_ENABLED` (off) | yes | `/knowledge`, `/api/v1/knowledge/sources/` | The page shows, but the flag blocks anonymous visitors. Grounding has no chunks (P15-T6 not built). A9. |
| KB manager panel and update alerts | 225 | no | none | yes (inside `/admin/knowledge`) | `/api/v1/knowledge/kb-manager/alerts/` | None. |
| Quality Bar (gate log) | 227 | no | `PUBLISH_FLOOR_MODE` (warn) | no screen | none | No screen for the result. Show `GenerationAudit` in `/admin/content-standards` (A9, A5). |
| Gate result storage (GenerationAudit) | 203 | yes (-4) | `PUBLISH_FLOOR_MODE` (warn) | no screen | none | Same as above. |
| AI vault: credentials, discovery, routes | 101, 102, 104, 109, 116, 135, 148, 157 | yes | `AI_VAULT_ENABLED` (off) | page now on main (`/admin/ai-control`) | `/api/v1/admin/ai-control/credentials/`, `/api/v1/admin/ai-control/routes/` | `AI_CREDENTIALS_MASTER_KEY` is not set on the server (owner). |
| AIUsageLog writer | 218 | no | none | no screen | none | No usage screen. A3: Usage tab in `/admin/ai-control`. |
| Agent tool registry and fence | 220 | no | `ai.agent` (not there yet, P08-T3) | no screen | none | Called from no route. A3. |
| Agent plans | 228 | no | none | no screen | none | Django admin only. A3. |
| XP rules and seed | 233 | no | none | no screen | none | No screen and no use. A2: page `/admin/xp-rules`. Run `seed_xp_rules` in the deploy script (done in cd9f5e0). |
| 18+ gate at sign-up | 223 | yes (-5) | `AGE_GATE_EFFECTIVE_AT` (empty) | yes (`/register`) | `/register` | Needs an env step before the restart (done by the deploy script). |
| `verify_production` admin update | 224 | no | none | none | none | None. |
| Motion, focus, skip link | 71, 83 | yes | none | yes | all pages | None. |
| Practice standard and page | 73, 77 | yes | none | yes (`/practice`) | `/practice` | None. |
| Admin users, courses, health | 74, 76, 79, 81, 136 | yes | none | yes | `/admin/users`, `/admin/courses`, `/admin/system-health` | None. |
| Learning events, P12 run docs | 215 (?), 213 | yes (-4) | `learning_events` (off) | no screen | none | No screen for events. A2. |

### B. Open (not merged at the time of the audit)

| Feature | PR or branch | Flag | Problem and fix |
|---|---|---|---|
| `/admin/ai-control` page | `feat-p18-t15-ai-control-page` | `AI_VAULT_ENABLED` | Now on main (staff). |
| P10 programs: models | PR 191 | `programs` (off) | A8. |
| P10 T2 and T3 programs API | `feat-p10-t2-t3-programs-api` | `programs` | Needs 191. |
| P10 T6 `/programs` pages | `feat-p10-t6-programs-pages` | `programs` | Holds all of P10 T1 to T3 (30 files). Merge as one package. No admin page for programs (A8: `/admin/programs`). |
| P10 T4 program certificate | `eusam/feat-p10-t4-program-certificate` (local only) | none | Not uploaded. A8: upload it. |
| P13C packages editor UI | `feat-p13c-packages-editor-ui` | `ENTITLEMENTS_ENFORCE` | Changes `entitlements.py` (258 lines) and `core/permission_catalogue.py`. Needs review first. A3. |
| P13C T2, T5 to T8, T9, T10 (catalogue, read, write, publish prices) | `feat-p13c-*` | none | Stacked branches. Merge in order T2, T8, T9, T10, then the UI. A3. |
| P13B T4 usage counter (and T5 enforce) | `feat-p13b-t4-usage-counter` | `ENTITLEMENTS_ENFORCE` | `feat-p13b-t5-enforce` has the same sha. A3. |
| P07 T11 order expiry | `feat-p07-t11-order-expiry` | none | Migration payments 0013. A8. |
| P08 T9 certificate template drafts | PR 235 | none | A8. |
| P05 T1 to T6 sim v2: presentation, briefing, run | `feat-p05-t2-presentation`, `feat-p05-t3-t4-briefing`, `feat-p05-t5-t6-operate` | `SIM_ENGINE_V2_ENABLED` | Adds a link in `SimulationDetail.tsx`. A6. |
| P14 T2 item instance | `feat-p14-t2-item-instance` | `PRACTICE_V2_ENABLED` | A7. |
| P14 T4 graders | PR 234 | `PRACTICE_V2_ENABLED` | A7. |
| P14 T5 and T6 learner UI v2 | `feat-p14-t5-t6-practice-v2-api` | `PRACTICE_V2_ENABLED` | A7. |
| P14 T7 to T11 validator and 12 draft templates | `feat-p14-t7-t11-validator-pilot` | `PRACTICE_V2_ENABLED` | No screen to review drafts. A7. |
| P14 T9 Drill tab | `feat-p14-t9-drill-tab` | `PRACTICE_V2_ENABLED` | Needs T6. A7. |
| P17 T1 scene validator | PR 226 | none | Mostly tests. A5. |
| P03 T2 event emit | `feat-p03-t2-emit-events` | `learning_events` | A2. |
| P03 T9 nearby leaderboard | PR 236 | gamification flag | No link in `/leaderboard`. A4. |
| P12 T7, T8, T11 (synthetic checks, release watch, timer) | `feat-p12-t7-synthetic-job`, PR 232, PR 231 | none | The owner decides whether to turn the unit on. |
| Event retention 400 days | `feat-privacy-retention-400d` | none | Needs new legal text (owner decision). |
| P18 full plan | PR 194 | none | Document only. |
| Deploy scripts -4, -5, -6 and `flags_on_v1.sh` | `chore-deploy-release-*`, `chore-flags-on-v1` | turns flags on | Merge the last branch before running the flags. |

### C. Lists

Merged, not deployed at the time of the audit (8):

| PR | Content | Needs |
|---|---|---|
| 218 | AIUsageLog writer | no screen |
| 220 | Agent tool registry | not called |
| 224 | verify_production admin 302 | nothing |
| 225 | KB update alerts (migration knowledge 0009) | migration |
| 227 | Quality Bar registry | nothing |
| 228 | Agent plans (migration admin_ai 0010) | migration |
| 229 | Sim v2 scenarios | nothing |
| 233 | XP rules (migration gamification 0009, `seed_xp_rules`) | migration and seed |

Also: health showed commit `unknown`. The fix is in deploy script cd9f5e0 (it writes `GIT_SHA` before the restart and checks it after).

Deployed but switched off (14):

| Flag | Default | What it opens | Is turning it on enough? |
|---|---|---|---|
| `JOURNEY_V2_ENABLED` | off | `/learn/:slug`, journey API | No. No link, and no course with `structure_version=2`. |
| `SIM_ENGINE_V2_ENABLED` | off | `/api/v1/simulations/sim/v2/*` | No. No screen on main. |
| `PRACTICE_V2_ENABLED` | off | nothing on main | No. |
| `PROMO_ENGINE_V2` | off | coupon preview | Yes, when codes exist. |
| `ORDER_REF_V2` | off | order number `E-YYYY-...` | Yes. |
| `RECEIPTS_ENABLED` | off | receipts | No effect until orders are paid. |
| `ORDER_BUNDLE_V2_ENABLED` | off | bundle order | No screen. |
| `PAYMENTS_ENABLED` | off | providers other than manual | Hard stop. |
| `KB_PUBLIC_LIBRARY_ENABLED` | off | `/knowledge` for visitors | Yes. |
| `KB_GROUNDING_ENABLED` | off | generation with chunks | No chunks yet. |
| `AI_VAULT_ENABLED` | off | reading the vault | No. `AI_CREDENTIALS_MASTER_KEY` is missing. |
| `ENTITLEMENTS_ENFORCE` | off | nothing (no code reads it) | No effect. |
| `learning_events` (FeatureFlag row) | off | nothing | No effect. |
| `PUBLISH_FLOOR_MODE` | warn | `block` stops publishing under 35 cards | Yes, after checking the courses. |

Works, but no menu link (7):

| Path | State | Fix (owner, file) |
|---|---|---|
| `/learn/:slug` | ORPHAN. Only `McqCard` inside it links there. | Button in `CourseDetail.tsx` (A4). |
| `/pricing` | One link, from `BundleDetail.tsx`. | Add to `Navbar.tsx` (A8). |
| `/certificates` | No link found. | Add to the user menu in `Navbar.tsx` (A8). |
| `/notifications` | No text link found. May be the bell. | Check the bell component (A2). |
| `/my-path` | No link found. | Add to the user menu (A4). |
| `/simulations/history` | No link found. | Link from `/simulations` (A6). |
| `/career-journey/:sequenceId` | No link in menus. | Link from `/careers/:slug` (A4). |

`/badges` and `/careers` are reached from `Profile.tsx` and `QuickActions.tsx`. `/analytics` from `Dashboard.tsx`. `/leaderboard` and `/practice` from `Navbar`.

Reachable but broken (from code):

| # | State | Evidence | Fix |
|---|---|---|---|
| 1 | Opening `/learn/:slug` directly gives a 404 from the API while the flag is off. | `frontend/src/api/index.ts:213` (comment: every call returns 404 while `JOURNEY_V2_ENABLED` is off) | On 404 show "not available" and send the user to `/player/:slug` (A4, `LearnPlayer.tsx`). |
| 2 | Flag switches in `/admin/feature-flags` change nothing. | `backend/api/admin_ai/flags.py` lines 7 and 8 | Wire modules to `is_enabled()`, or hide flags with no effect (A2). |
| 3 | `ENTITLEMENTS_ENFORCE` has no reader. | Only `base.py` and a test mention it. | A3: call `services/entitlements.py` from the views. |

Local or unpushed work:

| Branch | State | Action |
|---|---|---|
| `eusam/feat-p10-t4-program-certificate` (`e71b4d3`) | Not on origin. One commit above T3. | Upload it (A8). |
| `eusam/feat-p05-t7-t12-advisor-debrief` (`0310b22`) | Not on origin by name. Same sha as `feat-p05-t5-t6-operate`. | No work lost. |
| `eusam/feat-p13b-t5-enforce` (`a863fa4`) | Not on origin by name. Same sha as `feat-p13b-t4-usage-counter`. | No work lost. |
| `eusam/chore-deploy-release-2-script`, `-3-script` | No upstream, not on origin. | Old. Not needed. |
| Eight branches whose upstream is `origin/release/1` (old) | Ahead by 1 or 2. | Names exist on origin and the work is merged. Only the upstream is wrong. |
| Eleven branches ahead of `origin/main` | Each has a same-name branch on origin. | Check the last commit is uploaded (not checked). |
| `eusam/fix-admin-permission-gaps` | Ahead 2 of `origin/eusam/test-route-permissions`. | The name exists on origin. |

Five branches (`feat-p03-t9-leaderboard-nearby`, `feat-p08-t9-cert-template-drafts`, `feat-p12-t11-synthetic-timer`, `feat-p12-t8-release-watch`, `feat-p14-t4-graders`) carry a "review fixes" commit above the PR head. It is not known if it was uploaded.

### D. Super Admin menu: `App.tsx` against `navConfig.ts`

All 20 `/admin` routes in `App.tsx` are in `ADMIN_NAV_GROUPS` (`frontend/src/admin/design/navConfig.ts`). Missing from the menu: 0.

The 20 routes: `/admin`, `/admin/simulations/generate`, `/admin/challenges`, `/admin/users`, `/admin/knowledge`, `/admin/courses`, `/admin/bundles`, `/admin/certificates`, `/admin/notifications`, `/admin/learning-paths`, `/admin/roadmaps`, `/admin/content-standards`, `/admin/system-health`, `/admin/backup`, `/admin/integrations`, `/admin/feature-flags`, `/admin/audit-log`, `/admin/leaderboard-analytics`, `/admin/finance`, `/admin/pricing`.

Pages that are still missing (an API or model exists, no screen on main):

| Page | State | Owner |
|---|---|---|
| `/admin/ai-control` | Now on main (staff). | A3 |
| `/admin/packages` | In branch `feat-p13c-packages-editor-ui`. | A3 |
| `/admin/programs` | No page in any branch. | A8 |
| `/admin/approvals` | No page. | A2 |
| `/admin/xp-rules` | No page. | A2 |
| Error report and monthly report (`server-errors`, `monthly-report`) | API in `admin_ai/urls.py`. No page found that calls it (not fully checked). | A2 |

`/admin/pricing` on main edits old course prices. The new packages editor is `/admin/packages`, in a branch.

### E. Fix order

| Order | Fix | Owner | File |
|---|---|---|---|
| 1 | Deploy main with the migrations (knowledge 0009, admin_ai 0010, gamification 0009) and `GIT_SHA` | A1, A10 | deploy script |
| 2 | `/admin/ai-control` on main. Turn on `AI_VAULT_ENABLED` after the master key is set. | A3 | `AdminAIControl.tsx`, `navConfig.ts` |
| 3 | "Start the journey" button and `structure_version` check | A4 | `CourseDetail.tsx`, `MyLearning.tsx` |
| 4 | A reader for `ENTITLEMENTS_ENFORCE` and `billing/urls.py` (comes with P13C) | A3 | `services/entitlements.py` |
| 5 | Links for `/pricing`, `/certificates`, `/my-path`, `/simulations/history` | A8, A4, A6 | `Navbar.tsx` |
| 6 | Merge P14 branches in order T2, T4, T6, T9, then `PRACTICE_V2_ENABLED` | A7 | `Practice.tsx` |
| 7 | Merge P05, then `SIM_ENGINE_V2_ENABLED` | A6 | `SimulationPlayV2.tsx` |
| 8 | Upload `feat-p10-t4-program-certificate`, merge P10 | A8 | `backend/api/programs/` |
| 9 | Wire `is_enabled()` into modules, or hide flags with no effect | A2 | `admin_ai/flags.py` |
| 10 | Pages: approvals, xp-rules, programs | A2, A8 | `frontend/src/pages/` |

### F. Live probe by the Lead (anonymous, 2026-12-07)

| Answer | Paths |
|---|---|
| 401 (needs login) | `/api/v1/flags/`, the journey outline, `/payments/providers/`, `/knowledge/sources/`, `/admin/ai-control/credentials/` |
| 404 | `/simulations/sim/v2/sessions/` (flag off), `/api/v1/programs/` (not deployed) |
| 200 | `/practice/problems/`, `/pricing/courses/`, `/pricing/bundles/`, `/legal/policies/current/`, `/sitemap.xml`, `/courses/` |
| 302 | `/api/v1/admin/dashboard/` |

Reading: the 401 paths are closed to anonymous visitors, as intended. The 404 paths are off or not deployed. The checks that need a learner or staff login are not done yet.

---

## Older board (2026-12-06, history)

Owner order 2026-12-06: this file is the only tracker. It replaces `docs/EXECUTION_CHECKLIST.md`, which stays as a one-line pointer with its old text under "Archived". Update this file in the same PR as the work.

Updated 2026-12-06 14:10 UTC (round 4, second update) from: `docs/decisions/*-SLICE1-PLAN.md`, `docs/kiro-pack/07_CONSISTENCY_AND_OWNERSHIP.md`, `docs/closeout/REMAINING.md`, the owner visibility report of 2026-12-06 (files checked in tag `release-20261206-3`), and the Lead's facts of 14:10 UTC (releases, tags, open PR list). Main is `090ae91`. PR state was not re-read from GitHub for this file. PR link form: `https://github.com/mohamedsaber3108/E_USAMM/pull/<number>`.

## UPDATE 2026-12-10, main `4e5b16c0`: release 14 contents and release 15 queue (tracker)

Release 14 contents, all merged to main, not live (no release tag after `release-20261213-13` was read): PRs 379, 380, 381, 382, 383, 384, 385, 386, 387, 388, 389, 390, 391, 392.
- 379 presenter view (RQ-042), 380 live blocks (RQ-063), 381 owner actions r13 (docs), 382 learner state (RQ-058), 383 AI deck builder (RQ-043), 384 cohort automations (RQ-051), 385 Masar program context (RQ-068), 386 assignments (RQ-060), 387 learner path and teach page (RQ-054), 388 cohort dashboard (RQ-059), 389 Masar staff assistant (RQ-070), 390 dashboard CSV guard (fix), 391 `SECRET_KEY_FALLBACKS` (chore), 392 tutor hints (RQ-069).

Release 15 queue, all "approved, not merged" (no PR in this list is on main):
- 394 AI-COST-A (cost control engine and limits API).
- 397 AI-COST-B (read API and CSV).
- AI-COST-C (Budgets & Limits page). No PR number given yet.
- 393 RQ-081.
- 395 RQ-110 (permissions). Needs every superuser to have `is_staff` first: OA-37.
- 396 RQ-064 (live classroom). Needs a new dependency approved by the owner: OA-36.
- 398 hint lows (small fixes after PR 392).

Percent: the whole-pack figure is unchanged at 15.7% (140 of 891; slice 1 stays 48.0%). Method (the file's own rule): live = code in a live tag AND flag on. Nothing new is live since `release-20261213-13`, so the live count stays 140. The 14 release-14 PRs and the queue are merged or approved only, so they add 0. Old 15.7% -> new 15.7%. Not run: GitHub, server, tests.

## LIVE UPDATE 2026-12-09, tag `release-20261213-13` (`935622a5`) is live (tracker)

Live since 2026-12-09 about 19:30 UTC (Lead's check: health 200, commit `935622a`, no pending migrations; users 46, courses 70, enrolments 38). The tag includes release 12 (`release-20261212-12`, `db2a97c0`) and release 13. Main is `30af06ab`; PRs 379 and 380 are on main after the tag, so they are merged, not live.

Moved from merged-not-live to live:
- Release 12 PRs: 333, 335, 336, 337, 338, 339, 340, 341, 342, 354, 364, 365, 370, 371.
- Release 13 PRs: 349, 372, 373, 374, 375, 376, 377, 378.
- Still merged, not live: PR 379 (presenter view, RQ-042) and PR 380 (live blocks, RQ-063).

Flags ON live (in `/etc/eusam/flags.env`): `EMAIL_UNSUBSCRIBE_LIVE`, `PEOPLE_IMPORT_ENABLED`, `MAILBOX_ADMIN_API_ENABLED`. Older live flags (`JOURNEY_V2_ENABLED`, `SIM_ENGINE_V2_ENABLED`, `PRACTICE_V2_ENABLED`, `PROGRAMS_ENABLED`) were not re-read. `ADMIN_MFA_REQUIRED` is off. `AI_CREDENTIALS_MASTER_KEY` is set (OA-07 done). Live `backend/.env` uses production settings names.

Recount, same rule as below (live = code in a live tag AND its flag on, or no flag). I counted only the 36 rows that `docs/decisions/ALL-SLICES-PLAN.md` marks `MND` (the plan shows state at main `cb6840f`). Rows from PRs 339 to 378 are not mapped to task ids in the plan, so they are not counted: the numbers are a floor. Not run: tests, build, GitHub; flag states other than the three above were not read.
- Newly live, 16 rows: P24-A1-T1, T2, T3, T4, T5, T7, T11 (7, `PEOPLE_IMPORT_ENABLED` on); P20-A3-T3 (1, `EMAIL_UNSUBSCRIBE_LIVE` on); P20-A2-T2 (1, `MAILBOX_ADMIN_API_ENABLED` on); P26-A0-T1, T2 (2, no flag); P20-A2-T1 (1, bug fix, no flag); ADR-T1 (1, runbook and guard, no flag); P10-S2-T01, T06, T15 (3, `PROGRAMS_ENABLED` on).
- Left as not live, flag state unknown or off, 20 rows: P19-A1-T1, T4; P20-A1-T1, T2; P20-A3-T1; P20-A5-T1; P20-A7-T1; P23-A4-T1, T3, T4; P24-A5-T1, T2; P25-A1-T1, T3 to T9.

| Number | Live | Of | Percent | Before |
|---|---|---|---|---|
| Slice 1 (254 tasks) | 122 | 254 | 48.0% | 122 of 254 = 48.0% (none of the 16 is slice 1) |
| Whole pack (891 tasks) | 140 | 891 | 15.7% | 124 of 891 = 13.9% |
| Whole pack before P19 to P26 (606 tasks) | 127 | 606 | 21.0% | 124 of 606 = 20.5% |

Check: 140 live + 26 flag off + 119 on main not live (135 - 16) + 606 not started = 891. The 119 and 26 are the old figures minus the 16 moved rows, not a new count.

## TRUE PROGRESS REFRESH 2026-12-08, main `cb6840f` (tracker)

Same counting rule as below, unchanged: live = code present in a live tag AND its flag on live (or no flag). One task = one count. Main `cb6840f` has everything up to PR 339. Tags `release-20261207-7` to `release-20261211-11` exist (tag -11 = PR 334 merge `06bc84a`), but no file in the repo says which of them the server runs, and flags ON live are still the four listed below. So the live count is held at the tag -6 reading and not raised. If tag -11 is the live tag, every task below that has no flag and sits at or before PR 334 becomes live; the Lead must read the live sha and the flags and then move those rows.

| Number | Live | Of | Percent | Old live percent (before refresh) |
|---|---|---|---|---|
| Slice 1 (the 254 tasks of the slice-1 plans) | 122 | 254 | 48.0% | 48.0% |
| Whole pack incl. P19 to P26 and the ADR | 124 | 891 | 13.9% | 13.9% |
| Whole pack before P19 to P26 (254 + 352) | 124 | 606 | 20.5% | 20.5% |

Merged, not yet live (on main, not live; shown apart from the two numbers above):

| Number | On main, not live | Flag off at tag -6 | Of | Percent of the pack that is on main but not live | Old |
|---|---|---|---|---|---|
| Slice 1 | 38 | 25 | 254 | 15.0% | 15 of 254 = 5.9% |
| Whole pack | 135 | 26 | 891 | 15.2% | 19 of 891 = 2.1% |
| Code on main in total (live + flag off + on main not live) | 285 | | 891 | 32.0% | 169 of 891 = 19.0% |

Reading: 116 task ids were found on main that the plan still showed as not started or open PR (found with `git log`, `git grep`, `git ls-files` on main; the per-row evidence is the St column of `docs/decisions/ALL-SLICES-PLAN.md`, the package view is `docs/decisions/REMAINING-QUEUE.md`). Nothing of them is live by this file's rule. Not run: tests, build, server, GitHub.

Per phase, whole pack (891 tasks):

| Phase | Total | Live | Flag off | On main, not live | Open PR | Not started |
|---|---|---|---|---|---|---|
| P00 | 6 | 4 | 0 | 0 | 0 | 2 |
| P01 | 18 | 11 | 0 | 4 | 0 | 3 |
| P02 | 27 | 10 | 0 | 3 | 0 | 14 |
| P03 | 37 | 2 | 2 | 11 | 0 | 22 |
| P04 | 18 | 9 | 0 | 3 | 0 | 6 |
| P05 | 41 | 6 | 0 | 9 | 0 | 26 |
| P06 | 29 | 8 | 1 | 3 | 0 | 17 |
| P07 | 46 | 2 | 5 | 5 | 0 | 34 |
| P08 | 35 | 2 | 3 | 5 | 0 | 25 |
| P09 | 27 | 7 | 0 | 3 | 0 | 17 |
| P10 | 19 | 5 | 0 | 3 | 0 | 11 |
| P11 | 14 | 1 | 0 | 2 | 0 | 11 |
| P12 | 23 | 10 | 2 | 2 | 0 | 9 |
| P13A | 22 | 1 | 0 | 0 | 0 | 21 |
| P13B | 25 | 2 | 3 | 4 | 0 | 16 |
| P13C | 36 | 11 | 0 | 6 | 0 | 19 |
| P14 | 36 | 11 | 0 | 7 | 0 | 18 |
| P15 | 17 | 7 | 2 | 4 | 0 | 4 |
| P16 | 23 | 7 | 0 | 3 | 0 | 13 |
| P17 | 38 | 0 | 4 | 9 | 0 | 25 |
| P18 | 69 | 8 | 4 | 16 | 0 | 41 |
| P19 | 69 | 0 | 0 | 2 | 0 | 67 |
| P20 | 41 | 0 | 0 | 8 | 0 | 33 |
| P21 | 30 | 0 | 0 | 0 | 0 | 30 |
| P22 | 18 | 0 | 0 | 0 | 0 | 18 |
| P23 | 19 | 0 | 0 | 3 | 0 | 16 |
| P24 | 36 | 0 | 0 | 9 | 0 | 27 |
| P25 | 39 | 0 | 0 | 8 | 0 | 31 |
| P26 | 29 | 0 | 0 | 2 | 0 | 27 |
| ADR (Education OS) | 4 | 0 | 0 | 1 | 0 | 3 |
| Total | 891 | 124 | 26 | 135 | 0 | 606 |

Check: 124 + 26 + 135 + 0 + 606 = 891. Open PR is 0 because every branch that had commits is merged. Fifteen branches were cut with no commit yet (agents working: P19 roster, signup and sessions with QR, segments with Learner 360, mailbox adapters with pool, promo switch with price UI, copilot read-only, RQ-003, RQ-004, RQ-008, RQ-032, RQ-040, RQ-045 and P25 kinds 9 and 10 with playtest). They count as not started here. Three tasks went back from open PR to not started because the merged PR does not contain them: P14 T14 (no mastery or event hook), P17 T8 (map built client-side, no `journey/map/` endpoint), P20-A1-T4 (the "Live now" API is on main, the page is not).

Queue view (`docs/decisions/REMAINING-QUEUE.md`, 199 packages): done on main 7, in progress 18, partly on main 48, not started 124, blocked by owner with free part done 2.

Older tables below are history. Where they disagree with this block, this block is right.

## TRUE PROGRESS AFTER RELEASE -6 (2026-12-07)

Two numbers. Same method for both: live = code present at tag `release-20261207-6` (`613e0b3`) AND its flag on live (or no flag: staff page, data model, script, doc, test). Flags ON live: `JOURNEY_V2_ENABLED`, `SIM_ENGINE_V2_ENABLED`, `PRACTICE_V2_ENABLED`, `PROGRAMS_ENABLED`. Payments OFF. `KB_PUBLIC_LIBRARY_ENABLED` OFF. One task = one count. Main is `9508352`.

| Number | Live | Of | Percent |
|---|---|---|---|
| Slice 1 (the 254 tasks of the slice-1 plans) | 122 | 254 | 48.0% |
| Whole pack incl. P19 to P26 and the ADR (254 + 352 + 285 tasks) | 124 | 891 | 13.9% |
| Whole pack before P19 to P26 (254 + 352), for comparison with the 2026-12-07 figure (616 rows, 20.1%) | 124 | 606 | 20.5% |

Update 2026-12-08 (main `dd11b52`): the owner order `docs/kiro-pack/next/00_SEND_FIRST_OWNER_ORDER.md` added P19 to P26 and the Education OS ADR. 276 task ids were added to the plan (section 3A of `docs/decisions/ALL-SLICES-PLAN.md`; audit and rulings in `docs/decisions/NEXT-PHASES-AUDIT-AND-PLAN.md`). The whole-pack percentage fell from 20.1% to 13.9% because the denominator grew by 276 and the live count did not change. Slice 1 is unchanged.

Update 2026-12-08, plan review round 2: 13 duplicate rows were marked superseded and removed from the denominator (3 of the 276 new rows, 10 of the 616 old rows: P04 7, P05 1, P10 2), and 12 rows were added (P24-A1-T11, three step-up MFA rows P26-A0-T1 to T3, five P19 gate rows, and the P20, P21 and P24 gate rows). 892 - 13 + 12 = 891. The new rows are 285. P10 was recounted: P10-S2-T01, T06 and T15 are on main (PR 300) and not in tag -6, so they moved from not started to merged, not deployed. The live count is still 124 and the whole-pack percentage is still 13.9% (124 of 891; it was 124 of 892). The older pack alone is 124 of 606 = 20.5% (it was 20.1% of 616 because 10 duplicates left the denominator). Superseded rows stay visible in the plan with status X and are in no count.

Counting rule (same for every row): one task = one count, whatever its size. A task is live only if its code is in tag `release-20261207-6` (`613e0b3`) AND its flag is on live (or it has no flag). Code on main but not in the tag, code on a branch, and code with its flag off are not live. None of the 285 new tasks is in that tag, so all 285 count as not live. Ten of them are in progress on branches today (P24-A1-T1 to T3, P24-A5-T1 and T2, P20-A1-T1, T2 and T4, P20-A2-T1, ADR-T1) and show under "Open PR / in progress". When one is merged and deployed with its flag on, move it to Live and recompute both numbers with the same formula: live divided by total.

The whole-pack list is `docs/decisions/ALL-SLICES-PLAN.md` (every task has an id, done-condition, dependency and size). The earlier 34% (86 of 254 at tag -5) counted slice 1 only and is retired. Older boards below stay as history.

### Per phase, whole pack (all slices)
"Flag off" = code is at tag -6, the flag that makes it act is off. It is not live.

| Phase | Total | Live | Flag off | Merged, not deployed | Open PR | Not started |
|---|---|---|---|---|---|---|
| P00 | 6 | 4 | 0 | 0 | 0 | 2 |
| P01 | 18 | 11 | 0 | 0 | 1 | 6 |
| P02 | 27 | 10 | 0 | 0 | 0 | 17 |
| P03 | 37 | 2 | 2 | 3 | 1 | 29 |
| P04 | 18 | 9 | 0 | 0 | 0 | 9 |
| P05 | 41 | 6 | 0 | 6 | 0 | 29 |
| P06 | 29 | 8 | 1 | 0 | 0 | 20 |
| P07 | 46 | 2 | 5 | 0 | 2 | 37 |
| P08 | 35 | 2 | 3 | 0 | 2 | 28 |
| P09 | 27 | 7 | 0 | 0 | 0 | 20 |
| P10 | 19 | 5 | 0 | 3 | 0 | 11 |
| P11 | 14 | 1 | 0 | 0 | 0 | 13 |
| P12 | 23 | 10 | 2 | 0 | 0 | 11 |
| P13A | 22 | 1 | 0 | 0 | 0 | 21 |
| P13B | 25 | 2 | 3 | 1 | 0 | 19 |
| P13C | 36 | 11 | 0 | 0 | 3 | 22 |
| P14 | 36 | 11 | 0 | 0 | 3 | 22 |
| P15 | 17 | 7 | 2 | 1 | 0 | 7 |
| P16 | 23 | 7 | 0 | 0 | 0 | 16 |
| P17 | 38 | 0 | 4 | 5 | 2 | 27 |
| P18 | 69 | 8 | 4 | 0 | 5 | 52 |
| P19 | 69 | 0 | 0 | 0 | 0 | 69 |
| P20 | 41 | 0 | 0 | 0 | 4 | 37 |
| P21 | 30 | 0 | 0 | 0 | 0 | 30 |
| P22 | 18 | 0 | 0 | 0 | 0 | 18 |
| P23 | 19 | 0 | 0 | 0 | 0 | 19 |
| P24 | 36 | 0 | 0 | 0 | 5 | 31 |
| P25 | 39 | 0 | 0 | 0 | 0 | 39 |
| P26 | 29 | 0 | 0 | 0 | 0 | 29 |
| ADR (Education OS) | 4 | 0 | 0 | 0 | 1 | 3 |
| Total | 891 | 124 | 26 | 19 | 29 | 693 |

Check: 124 + 26 + 19 + 29 + 693 = 891. Before P19 to P26: 606 total, 19 merged not deployed, 19 open PR, 418 not started (same rows as above). Slice 1 alone: 122 live, 25 flag off, 15 merged not deployed, 17 open PR, 75 not started = 254. In P19 to P26 and the ADR, "Open PR" means a task being built on a branch with no merged PR yet.

How it was counted: merge history `e33d772..613e0b3`, files added in that range, `git grep` at `613e0b3`, and unmerged branches on origin (open PRs 239 259 263 267 268 270 271 273 274 275 277 278 258; mapped to tasks by branch name, numbers not re-read from GitHub). Not run: tests, build, server. The live-versus-flag-off split is a judgement; see section 2 of the plan file.

Main-only (merged, not in -6): PR 236 (leaderboard nearby), PR 265 (admin approvals and XP rules pages), PR 269 (P05 advisors, what-if, debrief), PR 272 and PR 276 (P17 beat player, beat progress, termbase; P15 ingestion job).

Finish estimate: see `/home/ec2-user/projects/usam-ops-status/outputs/eusam/reports/ALL-SLICES-NUMBERS.md`.

## Rule for "live" (board legend)

- Method, stated once: real % = tasks whose code is in the live tag `release-20261206-3` (`e33d772`) divided by the tasks in the phase slice-1 plan. Every task counts as one, whatever its size. It does not measure quality, and it does not mean a visitor can see the feature. Most new code is behind flags that are off.
- Live = the code is in the tag on the live server. Nothing else is called live.
- Tagged, not deployed = in tag `release-20261206-4` (release 2, `253f358`) or in `090ae91` (tag `release-20261206-5`, release 1.2). Merged, but the server does not run it.
- Open PR = a PR is open and not merged. Not started = no PR.
- No claim without a PR number or other evidence. A task with no PR is "not started".
- Planned = the task table of the phase slice-1 plan. Counts for P03, P05, P12, P13A, P13C, P14 and P17 come from the visibility report (plan files read there).
- The task table at the bottom still shows the status of the earlier snapshot (main `0a8638c`) in its Status and Deployed columns. Where it disagrees with the per-phase table, the per-phase table is right. Row-by-row update is still to do.

## Top board

### Releases
| Release | Content | Tag | Status |
|---|---|---|---|
| Release 1 | PR 174, release/1 to main | `release-20261206-1` at `0a8638c` | Live |
| Release 1.1 | PRs 198, 200, 201 (practice graded on the server, hint level set by the server, leaderboard privacy) | `release-20261206-2` at `2064cfb` | Live |
| Release 1.1.1 | Fixes on top of 1.1 | `release-20261206-3` at `e33d772` | Live. This is what the server runs now. |
| Release 2 | Batch 2 merges (PRs 196, 197, 199, 202, 207, 208, 209, 211, 214, 215, 203 and others) | `release-20261206-4` at `253f358` | Tagged, not deployed |
| Release 1.2 | The 18+ gate | `release-20261206-5` at `090ae91` (main) | Tagged, not deployed |
| Release 3 (batch) | Open PRs 218, 220, 224, 225, 226, 227, 228, 229 | no tag | Open PRs, not merged |

### Overall
Method: tasks in live code (tag -3) / tasks in the plans. 75 of 254 = 29.5%, shown as 30%.

| Count | Tasks |
|---|---|
| Planned (slice 1, all 21 phase plans) | 254 |
| Live (in tag -3) | 75 (30%) |
| Tagged, not deployed (-4 or -5) | 11 |
| Open PR, not merged | 35 |
| Not started (no PR) | 133 |

Check: 75 + 11 + 35 + 133 = 254.
After -4 and -5 are deployed: 86 of 254 = 34%.
Before this update (live count of 2026-12-06 13:40 against the old board): the old board counted merged tasks, 73 of 136 = 54%. That number is retired. It counted tasks merged to main, not tasks live, and covered 7 phases fewer.
Caveats: PR 220 is counted as P08 T2 and T4 together (the old board said so). PR 224 is a P12 PR and is counted as one task. PR 237 (privacy 400d), PR 194 (P18 launch plan doc), PR 235's P10 side and the 18+ gate are not plan tasks and are not counted. P12 tasks in tag -4 (deploy scripts, RQ worker unit, synthetic checks) have no confirmed task ids, so they sit under Not started for P12 (7). P00 and P11 live counts come from the earlier board, not re-checked in -3.

### Per phase (P00 to P18)
| Phase | Live (-3) | Tagged, not deployed | Open PR | Not started | Planned | Real % (live) | Note |
|---|---|---|---|---|---|---|---|
| P00 | 4 | 0 | 0 | 0 | 4 | 100% | all live |
| P01 | 11 | 0 | 0 | 1 | 12 | 92% | T12 pilot courses not started. No course is converted, so the learner sees 0% |
| P02 | 9 | 1 | 0 | 5 | 15 | 60% | T9 (PR 202) in -4. T10 to T14 not started |
| P03 | 0 | 1 | 3 | 17 | 21 | 0% | T1 in -4. PRs 233 (T3), 236 (T9), 243 (T2) open |
| P04 | 6 | 3 | 0 | 1 | 10 | 60% | T8, T9, T10 in -4. T6 AI skin not started |
| P05 | 0 | 0 | 6 | 11 | 17 | 0% | PRs 229 (T1), 238 (T2), 245 (T3+T4), 249 (T5+T6) open |
| P06 | 9 | 0 | 0 | 1 | 10 | 90% | T3 not started |
| P07 | 6 | 1 | 1 | 7 | 15 | 40% | T10 (PR 199) in -4. PR 239 (T11) open |
| P08 | 0 | 0 | 5 | 5 | 10 | 0% | PRs 218 (T1), 220 (T2+T4), 228 (T5), 235 (T9) open |
| P09 | 7 | 0 | 0 | 2 | 9 | 78% | T4, T7 not started |
| P10 | 0 | 0 | 4 | 2 | 6 | 0% | PRs 191 (T1), 248 (T2+T3), 250 (T6) open |
| P11 | 1 | 0 | 0 | 2 | 3 | 33% | shares the P09-P11 plan |
| P12 | 2 | 0 (see note) | 4 | 7 | 13 | 15% | PRs 224, 231 (T11), 232 (T8), 241 (T7) open. Scripts, RQ unit and synthetic checks are in -4, task ids not confirmed, counted under Not started |
| P13A | 0 | 0 | 0 | 13 | 13 | 0% | 17 pricing inputs wait for the owner |
| P13B | 1 | 2 | 1 | 3 | 7 | 14% | T2, T3 in -4. PR 240 (T4) open |
| P13C | 0 | 0 | 0 | 22 | 22 | 0% | |
| P14 | 0 | 2 | 7 | 6 | 15 | 0% | T1, T3 in -4. PRs 234 (T4), 242 (T2), 246 (T5+T6), 247 (T9), 251 (T7+T11) open |
| P15 | 7 | 0 | 1 | 3 | 11 | 64% | PR 225 (T11) open. T2, T6, T9 not started |
| P16 | 3 | 1 | 1 | 3 | 8 | 38% | T3 in -4. PR 227 (T4) open |
| P17 | 0 | 0 | 1 | 16 | 17 | 0% | PR 226 (T1) open |
| P18 | 9 | 0 | 1 | 6 | 16 | 56% | PR 244 (T15, AI Control page) open. PR 194 (launch plan doc) is not a task |
| Total | 75 | 11 | 35 | 133 | 254 | 30% | 34% once -4 and -5 are deployed |

Not in the table: PR 237 (privacy 400d) is outside the plan task lists. The 18+ gate (-5, release 1.2) is not a plan task.

### Per track (tracks from `docs/kiro-pack/07_CONSISTENCY_AND_OWNERSHIP.md` and the owner order)
P00 and P12 are outside the tracks.
| Track | Phases | Live | Tagged, not deployed | Open PR | Not started | Planned | Real % (live) |
|---|---|---|---|---|---|---|---|
| T1 | P06 + P18 | 18 | 0 | 1 | 7 | 26 | 69% |
| T2 | P01 + P02 | 20 | 1 | 0 | 6 | 27 | 74% |
| T3 | P07, P13B, P13A, P13C | 7 | 3 | 2 | 45 | 57 | 12% |
| T4 | P15 + P16 | 10 | 1 | 2 | 6 | 19 | 53% |
| T5 | P17 | 0 | 0 | 1 | 16 | 17 | 0% |
| T6 | P04, P05, P14 | 6 | 5 | 13 | 18 | 42 | 14% |
| T7 | P09, P11, P03 | 8 | 1 | 3 | 21 | 33 | 24% |
| T8 | P08 + P10 | 0 | 0 | 9 | 7 | 16 | 0% |
| Outside | P00 + P12 | 6 | 0 | 4 | 7 | 17 | 35% |
| Overall | | 75 | 11 | 35 | 133 | 254 | 30% |

Track sums: live 18+20+7+10+0+6+8+0+6 = 75. Tagged 0+1+3+1+0+5+1+0+0 = 11. Open 1+0+2+2+1+13+3+9+4 = 35. Not started 7+6+45+6+16+18+21+7+7 = 133. Planned 26+27+57+19+17+42+33+16+17 = 254.

### What the owner can SEE now (live = tag -3, `e33d772`)
Paths are on the live site host (OWNER: check the host name, the report gives paths only). Public pages, no login: `/courses` and `/courses/<slug>` (58 courses), `/player/<slug>` (old player), `/simulations` and `/simulations/<slug>`, `/practice`, `/pricing`, `/knowledge`, `/learning-paths`, `/careers`, `/certificates/verify/<certificate_id>`.
Needs a learner login: `/checkout/<slug>` (manual payment only), `/learn/<slug>` (shows nothing until the journey flag is on and a course is converted).
Needs a staff login: `/admin`, `/admin/feature-flags`, `/admin/audit-log`, `/admin/system-health`, `/admin/finance`, `/admin/pricing`, `/admin/users`, `/admin/courses`, `/admin/knowledge`, with the grouped sidebar. The admin assistant chat works (read only).
Not there: `/programs`, `/admin/ai-control`, any new simulation engine screen, any new practice screen. All new engines sit behind flags that are off. Changing a flag in `/admin/feature-flags` only changes `/api/v1/flags/`, because the -3 code does not read the flags yet.
Flags the owner could turn on today for a visible change: `KB_PUBLIC_LIBRARY_ENABLED` (public knowledge library), `PROMO_ENGINE_V2` (promo code box at checkout). `JOURNEY_V2_ENABLED` shows nothing until a course is converted. Do not turn on `PAYMENTS_ENABLED` or `AI_VAULT_ENABLED` yet. Source: the visibility report of 2026-12-06.

### Next releases
1. Release 2 (-4, `253f358`): tagged, not deployed. Adds drag-and-drop cards, simulation certificate, balance job, `PRACTICE_V2_ENABLED` and item templates, entitlement registry and `UserPackage`, bundle orders, quality-gate storage, learning events. Mostly behind flags: little the owner can see.
2. Release 1.2 (-5, `090ae91`): tagged, not deployed. The 18+ gate.
3. Release 3 batch: PRs 218, 220, 224, 225, 226, 227, 228, 229. Review, merge, tag, deploy.
4. Visible batch, in this order: PR 244 (AI Control page), PRs 245 and 249 (simulation scenarios and screens, P05), PRs 246, 247 and 251 (practice screens, P14, including the Drill tab), PRs 248 and 250 (programs, P10, `/programs` pages).
Each deploy needs a database backup first, and its id recorded. Also open: PRs 231 to 236, 237, 238, 239, 240, 241, 242, 243, and 191. They go into the releases above as they merge.

### Agents running now (the Lead fills this)
Nothing in progress without a PR as of 14:10 UTC. The Lead fills this table.

| Agent / chat | Task or PR | Branch | Started (UTC) | Budget | Last report |
|---|---|---|---|---|---|
| | | | | | |

### Ready queue
Ready = not started, and the plan names no dependency, or the dependency is merged or in review as named. Order as given by the lead on 2026-12-06. "After NNN" means start when that PR is merged, or stack on it.

| Order | Task | After | Note |
|---|---|---|---|
| 1 | P08 T3, T6 | PR 220 | |
| 2 | P13B T5, T6, T7 | PR 240 | |
| 3 | P10 T4, T5 | PRs 191, 248 | |
| 4 | P15 T9 | | |
| 5 | P16 T6 to T8 | PR 227 | |
| 6 | P09 T7 | | |
| 7 | P01 T12 | | pilot courses, needed before the journey shows anything |

The queue of 2026-12-06 morning (P13B T4, P12 T7 and T11, P07 T11, P14 T2, P03 T2 and others) is now all open PRs. Not in this queue, still not started: P02 T10 to T14, P04 T6, P06 T3, P07 T1, T3 to T5, T13 to T15, and the follow-up rows in `docs/closeout/REMAINING.md` marked P1 and P2.

Plans in progress or open (no task table on main yet): P03, P05 (PR 182), P12 (PR 183), P13A (PR 185), P13C, P14 (PR 184), P17, P18-full.

### Migration numbers assigned
| App | Number | PR |
|---|---|---|
| users | 0012 | 201 |
| payments | 0012 | 199 |
| payments | 0013 | planned for P07 T11 (after 199) |
| simulations | 0014 | 197 |
| billing | 0002 | 209 |
| core | 0005 | 210 |
| practice | 0004 | 214 |
| analytics | 0002 | 215 |

### Blocked items and owner asks
1. Deploy releases 2 (-4) and 1.2 (-5) when the Lead sends the block. Agents have no server access.
2. Login check after each deploy (owner, in a browser).
3. Bedrock IAM role: later. Keep the env keys until then.
4. Rotate the old secrets (the AWS key and 2 others that were in old docs; PR 92 only redacted them).
5. Mastercard env values: see `docs/kiro-pack/06_MASTERCARD_GATEWAY_INPUTS.md`. Payments stay off until the sandbox E2E (PR 141 holds the kill switch).
6. 17 pricing inputs from PR 185 (P13A plan).
7. Also open from REMAINING: `AI_CREDENTIALS_MASTER_KEY` generation on the server (blocks the P18 vault use); disk 95-96% full on the server; owner checks after earlier deploys. See `docs/closeout/REMAINING.md` "Blocked or owner decision".

### Deploys
- Live now: tag `release-20261206-3` at `e33d772` (release 1.1.1), after releases 1 (`0a8638c`) and 1.1 (`2064cfb`). Server data of the Lead at 13:40 UTC.
- Tagged, not deployed: `release-20261206-4` (`253f358`, release 2) and `release-20261206-5` (`090ae91`, release 1.2, the 18+ gate).
- Older line, kept for the record: deploy `5f1493c` of 2026-12-05 17:27 UTC (frontend `bcd0f21` at 14:54 UTC per REMAINING).
- One live hotfix, by hand: on 2026-12-05 at 22:50 UTC, migrations `users.0009` and `courses.0111` were applied to the live database `eusam_db`. The code for them is not deployed.
- Production runtime: systemd `eusam-backend.service` on host `postgres`. Not docker.
- Releases 1, 1.1 and 1.1.1 are live. Before each deploy: backup first, and record its id.

## Package table

Status words: merged (on main) / PR open (open PR in review, not merged) / in progress (work running, no PR) / not started (no PR). This table is the snapshot of main `0a8638c`. Its Deployed column says `no` for all rows, which is out of date: rows merged through PR 174 and releases 1.1 and 1.1.1 are live, and rows in -4 are tagged, not deployed. The per-phase table above has the current counts. Evidence = the PR (link form above) or the plan file. Rows that were "in release 1" are now "merged" through PR 174 (`0a8638c`).

| Phase | Track | Task | Title | Layer | Owner files / apps | PR | Status | Merged | Deployed | Evidence |
|---|---|---|---|---|---|---|---|---|---|---|
| P00 | - | P00-R | Code-only audit report | docs | docs/audit | 90 | merged | yes | no | PR 90 |
| P00 | - | P00-F01 | Redact AWS key id from 4 old docs | docs | docs | 92 | merged | yes | no | PR 92 |
| P00 | - | P00-F02 | Default DRF throttles, permission guard test | backend | config settings, tests | 91 | merged | yes | no | PR 91 |
| P00 | - | P00-F03 | Per-user AI budget on workspace, practice, dynamic sim | backend | ai, ai_workspace, practice, simulations | 93 | merged | yes | no | PR 93, via 174 |
| P01 | T2 | P01-T1 | structure_version, JOURNEY_V2_ENABLED flag | backend | courses | 95 | merged | yes | no | PR 95 |
| P01 | T2 | P01-T2 | unlock_policy, mastery_threshold | backend | courses | 99 | merged | yes | no | PR 99 |
| P01 | T2 | P01-T3 | LearningObjective model | backend | courses | 99 | merged | yes | no | PR 99 |
| P01 | T2 | P01-T4 | Card lesson, phase, variant, estimated_seconds | backend | courses | 99 | merged | yes | no | PR 99 |
| P01 | T2 | P01-T5 | Lesson and Module additive fields | backend | courses | 99 | merged | yes | no | PR 99 |
| P01 | T2 | P01-T6 | CardProgress fields, CardAttempt | backend | courses | 103 | merged | yes | no | PR 103 |
| P01 | T2 | P01-T7 | LessonProgress, ModuleProgress | backend | courses | 103 | merged | yes | no | PR 103 |
| P01 | T2 | P01-T8 | journey_service | backend | courses | 108 | merged | yes | no | PR 108 |
| P01 | T2 | P01-T9 | Journey API behind the flag | backend | courses | 108 | merged | yes | no | PR 108 |
| P01 | T2 | P01-T10 | journeyize_courses command, JourneyMigrationLog | backend | courses | 106 | merged | yes | no | PR 106 |
| P01 | T2 | P01-T11 | /learn/:slug journey player | frontend | frontend learn pages | 111 | merged | yes | no | PR 111, via 174 |
| P01 | T2 | P01-T12 | Pilot courses | data | courses | - | not started | no | no | P01-SLICE1-PLAN.md |
| P02 | T2 | P02-T1 | Variant registry and validators | backend | courses cards | 118 | merged | yes | no | PR 118, via 174 |
| P02 | T2 | P02-T2 | Deterministic grader | backend | courses cards | 118 | merged | yes | no | PR 118, via 174 |
| P02 | T2 | P02-T3 | Learner-safe card read, no answer keys | backend | courses journey | 119 | merged | yes | no | PR 119, via 174 |
| P02 | T2 | P02-T4 | Grade attempts server-side | backend | courses journey | 121 | merged | yes | no | PR 121, via 174 |
| P02 | T2 | P02-T5 | Card.objectives M2M, Card.concept FK | backend | courses | 151 | merged | yes | no | PR 151, via 174 |
| P02 | T2 | P02-T6 | Card registry, McqCard renderer | frontend | frontend learn | 120 | merged | yes | no | PR 120, via 174 |
| P02 | T2 | P02-T7 | Card quality rules in warning mode | backend | courses cards | 144 | merged | yes | no | PR 144, via 174 |
| P02 | T2 | P02-T8 | ConceptMastery, mastery rule | backend | learning | 162 | merged | yes | no | PR 162, via 174 |
| P02 | T2 | P02-T9 | Drag-and-drop and other renderers | frontend | frontend learn | 202 | PR open | no | no | PR 202, in review |
| P02 | T2 | P02-T10 | Exit ticket with confidence | backend+frontend | courses, frontend learn | - | not started | no | no | P02-SLICE1-PLAN.md |
| P02 | T2 | P02-T11 | code_challenge, practice-only | backend | courses, practice | - | not started | no | no | P02-SLICE1-PLAN.md |
| P02 | T2 | P02-T12 | Module Mastery Check, remediation, question bank | backend | courses | - | not started | no | no | P02-SLICE1-PLAN.md |
| P02 | T2 | P02-T13 | Generation emits the journey schema | backend | courses generation | - | not started | no | no | P02-SLICE1-PLAN.md |
| P02 | T2 | P02-T14 | Read-only remediation list for seed courses | docs/data | courses | - | not started | no | no | P02-SLICE1-PLAN.md |
| P02 | T2 | P02-T15 | Legacy answer-key leak follow-up | backend | courses serializers | 123 | merged | yes | no | PR 123, via 174 |
| P04 | T6 | P04-T1 | Bound and validate legacy AI output (KPI clamp) | backend | simulations | 134 | merged | yes | no | PR 134, via 174 |
| P04 | T6 | P04-T2 | Engine core, engine_version, seed | backend | simulations | 138 | merged | yes | no | PR 138, via 174 |
| P04 | T6 | P04-T3 | definition_v2 validator, tick snapshots | backend | simulations | 147 | merged | yes | no | PR 147, via 174 |
| P04 | T6 | P04-T4 | stocks_flows kind, events engine, fixture | backend | simulations | 156 | merged | yes | no | PR 156, via 174 |
| P04 | T6 | P04-T5 | Runtime API behind SIM_ENGINE_V2_ENABLED | backend | simulations | 158 | merged | yes | no | PR 158, via 174 |
| P04 | T6 | P04-T6 | AI skin: narrator and classifier | backend | simulations | - | not started | no | no | P04-SLICE1-PLAN.md |
| P04 | T6 | P04-T7 | Competency engine v1 | backend | simulations | 170 | merged | yes | no | PR 170, via 174 |
| P04 | T6 | P04-T8 | Certification rule model and evaluator | backend | simulations | 197 | PR open | no | no | PR 197, in review. Migration simulations 0014 |
| P04 | T6 | P04-T9 | Balance job | backend | simulations | 208 | PR open | no | no | PR 208, in review |
| P04 | T6 | P04-T10 | Legacy adapter proof | backend | simulations | 207 | PR open | no | no | PR 207, in review |
| P06 | T1 | P06-T1 | Permission catalogue, finance adapter | backend | core permission_catalogue | 96 | merged | yes | no | PR 96, via 174 |
| P06 | T1 | P06-T2 | DRF HasPermission class | backend | core | 98 | merged | yes | no | PR 98, via 174 |
| P06 | T1 | P06-T3 | Replace local IsSuperuser with HasPermission | backend | admin views | - | not started | no | no | P06 plan on PR 96 |
| P06 | T1 | P06-T4 | Audit extra columns | backend | core audit | 98 | merged | yes | no | PR 98, via 174 |
| P06 | T1 | P06-T5 | FeatureFlag rollout columns, evaluator, /api/v1/flags/ | backend | admin_ai | 100 | merged | yes | no | PR 100 |
| P06 | T1 | P06-T6 | access app: roles and grants | backend | access | 107 | merged | yes | no | PR 107, via 174 |
| P06 | T1 | P06-T7 | ops app: ApprovalRequest and policy | backend | ops | 110 | merged | yes | no | PR 110, via 174 |
| P06 | T1 | P06-T8 | Admin capability matrix doc | docs | docs | 105 | merged | yes | no | PR 105 |
| P06 | T1 | P06-T9 | Admin shell, grouped sidebar | frontend | frontend admin | 113 | merged | yes | no | PR 113, via 174 |
| P06 | T1 | P06-T10 | Staff TOTP MFA, recovery codes, step-up | backend | users | 140 | merged | yes | no | PR 140, via 174 |
| P07 | T3 | P07-T1 | Finance audit trail | backend | payments | - | not started | no | no | P07-SLICE1-PLAN.md |
| P07 | T3 | P07-T2 | Order reference v2 behind ORDER_REF_V2 | backend | payments | 149 | merged | yes | no | PR 149, via 174 |
| P07 | T3 | P07-T3 | Transaction center API | backend | payments | - | not started | no | no | P07-SLICE1-PLAN.md |
| P07 | T3 | P07-T4 | Transaction center UI | frontend | frontend admin | - | not started | no | no | P07-SLICE1-PLAN.md |
| P07 | T3 | P07-T5 | sandbox_fake gateway | backend | payments | - | not started | no | no | P07-SLICE1-PLAN.md |
| P07 | T3 | P07-T6 | PAYMENTS_ENABLED kill switch | backend | payments | 141 | merged | yes | no | PR 141, via 174 |
| P07 | T3 | P07-T7 | Promo engine core, BundlePromotion adapter | backend | payments, bundles | 155 | merged | yes | no | PR 155, via 174 |
| P07 | T3 | P07-T8 | Promo preview endpoint, checkout field | backend+frontend | payments, frontend checkout | 165 | merged | yes | no | PR 165, via 174 |
| P07 | T3 | P07-T9 | BundleAdapter, read only | backend | bundles, courses | 171 | merged | yes | no | PR 171, via 174 |
| P07 | T3 | P07-T10 | Order can point at bundles.Bundle (bundle_v2) | backend | payments, bundles | 199 | PR open | no | no | PR 199, in review. Migration payments 0012 |
| P07 | T3 | P07-T11 | Pending order expiry and price lock | backend | payments | - | not started | no | no | P07-SLICE1-PLAN.md. After 199, migration payments 0013 |
| P07 | T3 | P07-T12 | Receipt numbers, credit notes | backend | payments | 168 | merged | yes | no | PR 168, via 174 |
| P07 | T3 | P07-T13 | Refund and export approval wiring | backend | payments, ops | - | not started | no | no | P07-SLICE1-PLAN.md |
| P07 | T3 | P07-T14 | Checkout return, cancel, expired, failed states | frontend | frontend checkout | - | not started | no | no | P07-SLICE1-PLAN.md |
| P07 | T3 | P07-T15 | Metric dictionary | docs/backend | analytics | - | not started | no | no | P07-SLICE1-PLAN.md |
| P08 | T8 | P08-T1 | AIUsageLog writer, one row per model call | backend | services/ai_usage_log, ai_service | - | in progress | no | no | P08-SLICE1-PLAN.md |
| P08 | T8 | P08-T2 | Tool registry core | backend | services/agent_tools, operator_policy | - | in progress | no | no | P08-SLICE1-PLAN.md. Together with T4 |
| P08 | T8 | P08-T3 | Agent permission codes and flag ai.agent | backend | core permission_catalogue, admin_ai | - | not started | no | no | P08-SLICE1-PLAN.md |
| P08 | T8 | P08-T4 | Prompt-injection fence | backend | services/agent_tools | - | in progress | no | no | P08-SLICE1-PLAN.md. Together with T2 |
| P08 | T8 | P08-T5 | AgentPlan and AgentToolCall records | backend+data | admin_ai models | - | not started | no | no | P08-SLICE1-PLAN.md |
| P08 | T8 | P08-T6 | Agent budget and stop | backend | services/ai_budget | - | not started | no | no | P08-SLICE1-PLAN.md |
| P08 | T8 | P08-T7 | draft_course_from_brief tool | backend | agent_tools, tasks | - | not started | no | no | P08-SLICE1-PLAN.md |
| P08 | T8 | P08-T8 | Trends read model, ContentOpportunity | backend+data | admin_ai trends | - | not started | no | no | P08-SLICE1-PLAN.md |
| P08 | T8 | P08-T9 | Certificate template drafts | backend+data | courses | - | not started | no | no | P08-SLICE1-PLAN.md |
| P08 | T8 | P08-T10 | draft_certificate_templates tool | backend | agent_tools, courses admin | - | not started | no | no | P08-SLICE1-PLAN.md |
| P09 | T7 | P09-T1 | System Health page reads the API shape | frontend | frontend admin | 136 | merged | yes | no | PR 136 |
| P09 | T7 | P09-T2 | i18n EN/AR parity test | test | frontend i18n | 142 | merged | yes | no | PR 142, via 174 |
| P09 | T7 | P09-T3 | Rate limiter with Redis down | backend | core ratelimit | 139 | merged | yes | no | PR 139, via 174 |
| P09 | T7 | P09-T4 | Origin check readiness test, runbook | test/docs | config, docs | - | not started | no | no | P09-P11-SLICE1-PLAN.md |
| P09 | T7 | P09-T5 | X-Request-ID middleware | backend | core middleware | 161 | merged | yes | no | PR 161, via 174 |
| P09 | T7 | P09-T6 | Error capture backend | backend | admin_ai/core | 146 | merged | yes | no | PR 146, via 174 |
| P09 | T7 | P09-T7 | Error capture frontend | frontend | frontend | - | not started | no | no | P09-P11-SLICE1-PLAN.md |
| P09 | T7 | P09-T8 | model_gaps card on System Health | frontend+backend | admin health | 167 | merged | yes | no | PR 167, via 174 |
| P09 | T7 | P09-T12 | Incident runbooks | docs | docs | 164 | merged | yes | no | PR 164 |
| P10 | T8 | P10-T1 | programs app: Program, ProgramItem, flag programs | backend+data | programs, settings, admin_ai flags | - | not started | no | no | P10-SLICE1-PLAN.md |
| P10 | T8 | P10-T2 | completion_rules, ProgramEnrollment, recompute | backend+data | programs | - | not started | no | no | P10-SLICE1-PLAN.md |
| P10 | T8 | P10-T3 | Learner API behind the flag | backend | programs, api urls | - | not started | no | no | P10-SLICE1-PLAN.md |
| P10 | T8 | P10-T4 | ProgramCertificate model and evaluator | backend+data | programs | - | not started | no | no | P10-SLICE1-PLAN.md |
| P10 | T8 | P10-T5 | Domain.lesson_recipe, seed_domain_recipes | backend+data | courses | - | not started | no | no | P10-SLICE1-PLAN.md |
| P10 | T8 | P10-T6 | Learner pages /programs | frontend | frontend pages, i18n | - | not started | no | no | P10-SLICE1-PLAN.md |
| P11 | T7 | P11-T9 | Design tokens doc and guard test | docs/test | frontend | - | not started | no | no | P09-P11-SLICE1-PLAN.md |
| P11 | T7 | P11-T10 | Accessibility gate (axe, jsx-a11y) | test | frontend | - | not started | no | no | P09-P11-SLICE1-PLAN.md |
| P11 | T7 | P11-T11 | RTL guard, shrink-only baseline | test | frontend | 166 | merged | yes | no | PR 166, via 174 |
| P13B | T3 | P13B-T1 | billing app skeleton, features, packages | backend+data | billing | 173 | merged | yes | no | PR 173, via 174 |
| P13B | T3 | P13B-T2 | Registry seed command | backend | billing | 196 | PR open | no | no | PR 196, in review (approved) |
| P13B | T3 | P13B-T3 | UserPackage, overrides, resolver | backend+data | billing | 209 | PR open | no | no | PR 209, in review. Migration billing 0002 |
| P13B | T3 | P13B-T4 | UsageCounter, consume, refund_usage | backend+data | billing | - | not started | no | no | P13B-SLICE1-PLAN.md. After 209 |
| P13B | T3 | P13B-T5 | Credits wallet and ledger | backend+data | billing | - | not started | no | no | P13B-SLICE1-PLAN.md |
| P13B | T3 | P13B-T6 | grant_package, revoke_package | backend | billing | - | not started | no | no | P13B-SLICE1-PLAN.md |
| P13B | T3 | P13B-T7 | DRF helpers, /me/entitlements | backend | billing | - | not started | no | no | P13B-SLICE1-PLAN.md |
| P15 | T4 | P15-T1 | Rights fields on KnowledgeSource | backend+data | knowledge | 143 | merged | yes | no | PR 143, via 174 |
| P15 | T4 | P15-T2 | Rights in serializers, admin write path | backend | knowledge | - | not started | no | no | P15-SLICE1-PLAN.md |
| P15 | T4 | P15-T3 | kb.public_library flag (API part) | backend | knowledge | 137 | merged | yes | no | PR 137, via 174 |
| P15 | T4 | P15-T4 | SourceDocument and SourceChunk | backend+data | knowledge | 143 | merged | yes | no | PR 143, via 174 |
| P15 | T4 | P15-T5 | Deterministic chunker | backend | knowledge | 143 | merged | yes | no | PR 143, via 174 |
| P15 | T4 | P15-T6 | Ingestion job | backend | knowledge | - | not started | no | no | P15-SLICE1-PLAN.md |
| P15 | T4 | P15-T7 | Keyword retrieve() with rights filters | backend | knowledge | 150 | merged | yes | no | PR 150, via 174 |
| P15 | T4 | P15-T8 | Grounded generation, citations, overlap guard | backend | knowledge, courses generation | 159 | merged | yes | no | PR 159, via 174 |
| P15 | T4 | P15-T9 | Embeddings | backend | knowledge | - | not started | no | no | P15-SLICE1-PLAN.md |
| P15 | T4 | P15-T10 | Certification blueprints and coverage | backend | knowledge | 169 | merged | yes | no | PR 169, via 174 |
| P15 | T4 | P15-T11 | KnowledgeUpdateAlert, KB manager additions | backend | knowledge | - | not started | no | no | P15-SLICE1-PLAN.md |
| P16 | T4 | P16-T1 | Review gate reads GenerationAudit | backend | courses/qa | 160 | merged | yes | no | PR 160, via 174 (Lead to confirm, last review: changes) |
| P16 | T4 | P16-T2 | Card count floor of 35 | backend | courses/qa | 160 | merged | yes | no | PR 160, via 174 (Lead to confirm, last review: changes) |
| P16 | T4 | P16-T3 | Store the gate result | backend+data | courses/qa | 203 | PR open | no | no | PR 203, in review |
| P16 | T4 | P16-T4 | Quality Bar gate registry | backend | courses/qa | - | not started | no | no | P16-SLICE1-PLAN.md |
| P16 | T4 | P16-T5 | One publish decision for all routes | backend | courses | 172 | merged | yes | no | PR 172, via 174 (Lead to confirm, last review: changes) |
| P16 | T4 | P16-T6 | Canon file, seed_knowledge_canon | backend/data | knowledge | - | not started | no | no | P16-SLICE1-PLAN.md |
| P16 | T4 | P16-T7 | QualityStandard fill | data | knowledge | - | not started | no | no | P16-SLICE1-PLAN.md |
| P16 | T4 | P16-T8 | quality_bar_report command | backend | knowledge | - | not started | no | no | P16-SLICE1-PLAN.md |
| P18 | T1 | P18-T1 | Bedrock client uses default credential chain | backend | services/ai_service | 101 | merged | yes | no | PR 101, via 174 |
| P18 | T1 | P18-T2 | ai_probe accepts default chain | backend | admin_ai | 102 | merged | yes | no | PR 102, via 174 |
| P18 | T1 | P18-T3 | ai_control permission codes | backend | core permission_catalogue | 102 | merged | yes | no | PR 102, via 174 |
| P18 | T1 | P18-T4 | secret_box MultiFernet helper | backend | ai | 104 | merged | yes | no | PR 104, via 174 |
| P18 | T1 | P18-T5 | Vault models | backend+data | admin_ai | 109 | merged | yes | no | PR 109, via 174 |
| P18 | T1 | P18-T6 | Log scrubber | backend | admin_ai | 109 | merged | yes | no | PR 109, via 174 |
| P18 | T1 | P18-T7 | Step-up service | backend | users, admin_ai | - | not started | no | no | P18-AI-CONTROL-PLAN.md (PR 101) |
| P18 | T1 | P18-T8 | Credential resolver, client cache | backend | admin_ai | 116 | merged | yes | no | PR 116, via 174 |
| P18 | T1 | P18-T9 | Credentials API, write-only and masked | backend | admin_ai | 148 | merged | yes | no | PR 148, via 174 |
| P18 | T1 | P18-T10 | Model discovery per credential | backend | admin_ai | 157 | merged | yes | no | PR 157, via 174 |
| P18 | T1 | P18-T11 | Routing from AITaskRoute | backend | admin_ai | - | not started | no | no | P18-AI-CONTROL-PLAN.md (PR 101) |
| P18 | T1 | P18-T12 | Budgets in USD and tokens | backend | admin_ai | - | not started | no | no | P18-AI-CONTROL-PLAN.md (PR 101) |
| P18 | T1 | P18-T13 | Kill switches | backend | admin_ai | - | not started | no | no | P18-AI-CONTROL-PLAN.md (PR 101) |
| P18 | T1 | P18-T14 | Redis invalidation for rotation | backend | admin_ai | - | not started | no | no | P18-AI-CONTROL-PLAN.md (PR 101) |
| P18 | T1 | P18-T15 | /admin/ai-control frontend | frontend | frontend admin | - | not started | no | no | P18-AI-CONTROL-PLAN.md (PR 101) |
| P18 | T1 | P18-T16 | Rotation reminders | backend | admin_ai | - | not started | no | no | P18-AI-CONTROL-PLAN.md (PR 101) |

Task ids follow each plan file. P09 and P11 use the T1-T12 numbering of the shared P09-P11 plan.

### Batch 2 PRs in phases with no plan on main (PR open, not counted in the %)
These PRs are open and in review. The phase plan is not on main, so no planned total exists. Task names are as given by the lead, titles not known here.

| Phase | Task | PR | Status | Note |
|---|---|---|---|---|
| P03 | T1 | 215 | PR open | migration analytics 0002. T2 queued after 215 |
| P12 | T1 | 206 | PR open | T10 queued after 206 |
| P12 | T2+T12 | 213 | PR open | |
| P12 | T4 | 204 | PR open | |
| P12 | T5+T6 | 210 | PR open | migration core 0005. T7 and T11 queued after 210 |
| P12 | T9 | 205 | PR open | |
| P14 | T1 | 214 | PR open | migration practice 0004. T2 queued after 214 |
| P14 | T3 | 211 | PR open | |

### Phases with a plan not yet on main (no task rows until the plan merges)
| Phase | Track | Plan | PR | Status |
|---|---|---|---|---|
| P03 | T7 | slice 1 plan | - | in progress |
| P05 | T6 | slice 1 plan | 182 | plan PR open |
| P12 | - | slice 1 plan | 183 | plan PR open |
| P13A | T3 | slice 1 plan (17 pricing inputs for the owner) | 185 | plan PR open |
| P13C | T3 | slice 1 plan | - | in progress |
| P14 | T6 | slice 1 plan | 184 | plan PR open |
| P17 | T5 | slice 1 plan | - | in progress |
| P18-full | T1 | go-live plan | - | in progress |

### Release 1.1 and fixes outside the plan tables (not counted in the %)
| PR | Title | Status | Note |
|---|---|---|---|
| 201 | Leaderboard privacy | in review | release 1.1, migration users 0012 |
| 200 | Hint level set by the server | in review | release 1.1 |
| 198 | Practice graded on the server | in review | release 1.1 |
| 212 | django.request logging fix | PR open, in review | batch 2 |

### Unmapped (no planned slice-1 task, not counted in the %)
Were "in release 1", now merged to main with PR 174 (`0a8638c`). Lead to confirm.
| PR | Title | Note |
|---|---|---|
| 126 | fix(ai_workspace): strip server-only card keys before chat and hint prompts | REMAINING P2 item |
| 128 | fix(cards): lows of PRs 123 and 126 | review fixes |
| 131 | feat(p06): owner approval thresholds, seed_approval_policies | follow-up to P06-T7 |
| 135 | feat(p18): multi-provider AI vault (ADR-P18-005) | not in the P18 plan table |
| 178, 179, 180, 181 | not in the input files | Lead to fill in title and task |

Merged to main, no task (docs, plans, ADRs, hotfixes): 127 (health hotfix), 152 (backup drill), 133, 175, 176, 177 (plans), 89, 94, 88, 124, 114, 129, 130, 132, 153, 154, 117, 112, 115, 122, 125, 145, 163, 97, and 174 (release 1 itself).
Merged to main before the pack (not part of P00-P18): PRs 20 to 87 as listed in `MERGED_PRS.tsv`. Their live status was not checked; `5f1493c` is the last known deploy.

Open PRs outside release 1: 182, 183, 184, 185 (plan PRs), the batch 2 PRs above (196 to 199, 202 to 215), and 198, 200, 201 (release 1.1).

### Other open work (not packages)
See `docs/closeout/REMAINING.md` for the follow-up rows: P1 items include the legacy answer-key leak (PR 123 is merged with 174), TOTP key encryption (after PR 104), the gates before `ADMIN_MFA_REQUIRED`, disk space, and npm audit triage.
