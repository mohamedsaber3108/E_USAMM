# WIRE-AUDIT: merged backend with no UI a real role can reach

Base: `origin/main` ac13b5be. Read-only audit. Method: `git grep` over backend `urls.py` files (config, admin_ai, programs, decks, discussions, ops, people, billing, notifications, analytics, users), then over `frontend/src` for each endpoint path, `App.tsx` routes and `admin/design/navConfig.ts`. A gap means: the API is routed on main, and no page or button in `frontend/src` calls it. Not done: no browser run, no `Navbar.tsx` link-by-link check, no role login. "Reachable" means a caller exists in code, not that it was clicked.

## 1. audit_feature_wiring --strict

Run with `--skip-frontend` on a fresh dev DB (billing tables not migrated, so package keys are unreadable). Exit 1.

`SUMMARY|audit_feature_wiring pass=13 warn=12 fail=10`

- 10 FAIL: guided_path, card_experience, sim_v2_scenarios, sim_v2_advisors, sim_v2_what_if, sim_v2_debrief, sim_v2_rewind, practice_v2_drill, practice_v2_families, programs_certificates. All are "billing table missing" (no migrate and seed on this DB), not code faults. Re-run after migrate and `seed_entitlement_registry` to get a true number (an earlier run did: fail=0).
- 12 WARN: 10 "no API path declared" (mastery_check, sim_v2_daily, practice_v2_ratings, practice_v2_code_trace, programs_capstone, programs_sessions, leaderboard_optout, knowledge_terms, admin_programs, admin_scenarios); leagues and discussions "package keys unreadable".
- The registry has 35 rows. It has no row for any programs, decks, people-import, bulk-user, risk or mailbox-send-test endpoint, so the tool cannot see the gaps below. Fix: each WG item adds its registry row (A10 re-run).

## 2. Admin nav entries that point to a missing route

No rendered entry 404s. Every entry without `flag` has a route in `App.tsx`. Entries with `routeReady: true` (opsLive, opsMailboxes, opsApprovals, adminSessions) have routes.

Five entries have a flag but no `routeReady` and no route. They never render today (`isNavItemVisible`), so no 404, but each is a latent 404 if someone sets `routeReady`:

| Nav key | Path | Route in App.tsx | Owner WG |
|---|---|---|---|
| opsLearner360 | `/admin/ops/learner-360` | none | WG-14 |
| opsSegments | `/admin/ops/segments` | none | WG-2 |
| opsAutomations | `/admin/ops/automations` | none | WG-3 |
| opsInbox | `/admin/ops/inbox` | none (the live page is `/admin/inbox`) | WG-19 |
| opsPeopleImport | `/admin/ops/people-import` | none (ADR names `/admin/people-import`) | WG-4 |

Other findings:
- F-1: `/admin/programs/cohorts` uses `ProtectedRoute`, not `AdminRoute` (`App.tsx` line 265). The server decides access, but the other admin routes use `AdminRoute`. Check it is deliberate (instructor role).
- F-2: `frontend/src/pages/MasarShowcase.tsx` has no route and no importer (orphan page). See WG-20.

## 3. Gap table

Role: A = staff admin, I = instructor, L = learner, S = sponsor. Pack id is the sync-report task id where known. Wave follows PACK-BUILD-ADR section 11.

| WG | Pack id | Endpoint (under /api/v1) | Role | Current UI | Proposed page | Wave |
|---|---|---|---|---|---|---|
| WG-1 (confirmed, wider) | P19 A7-T1..T7, A6-T5 | `programs/admin/cohorts/{id}/grading-queue/`, `submissions/{id}/claim|grade|file|ai-suggestion/`, `assessment-gate/`, `disputes/` (+`resolve/`), `integrity/scan|flags/` | A, I | none | new `AdminGradingQueue.tsx` with tabs Queue, Disputes, Integrity | W3 |
| WG-2 (confirmed, API missing) | P20 A1-T5 | none routed. Segment service exists, but `analytics/urls.py` and `admin_ai/urls.py` have no segments path | A | none | `AdminSegments.tsx` after C2 adds the route | W2 |
| WG-3 (confirmed) | P20 A5-T1 | `programs/admin/cohorts/{id}/automations/` only. No general mail-automation endpoint | A | none (nav hidden, no route) | `AdminAutomations.tsx`; cohort part goes in WG-7 tab | W2 |
| WG-4 (partly confirmed) | P24 A1-T1..T11 | `admin/import/` preview, options, batches, rows, commit, dry-run, undo, errors.csv | A | `PeopleImport.tsx` is mounted only in `AdminUsers.tsx`; no dedicated page, nav entry has no route | route `/admin/people-import` (align nav path), 24 h undo list | W2 |
| WG-5 (confirmed, API missing) | P20 A3-T6, P24 A3 | no campaign endpoint in any `urls.py` | A | none | `AdminCampaigns.tsx` after C4c | W2 |
| WG-6 (confirmed, API missing) | P20 A1-T8 | none routed | A | none | `AdminFunnels.tsx` after C2 | W2 |
| WG-7 (confirmed) | P19 A1-A8 | `programs/admin/cohorts/{id}/roster/` (+import, member, move), `sessions/` (+checklist, qr, attendance, survey), `materials/`, `assignments/`, `automations/`, `learner-states/`, `at-risk-tasks/`, `version/` | A, I | only `AdminCohortDashboard.tsx` (dashboard, export, instructor list) and `ProgramTeach.tsx` (teach view) | `AdminCohort*.tsx` with the 9 tabs | W2 |
| **WG-8 (new)** | P19 A2/A7 | learner: `programs/{slug}/cohorts/{id}/assignments/` (+detail, submit, submission file, gate, dispute) | L | none; `ProgramPath.tsx` shows materials only | `/programs/:slug/cohorts/:id/assignments` list, submit, grade, dispute | W3 |
| **WG-9 (new)** | P19 A4-T1, T2, T7 | learner `programs/{slug}/cohorts/{id}/signup/`; admin `admin/cohorts/{id}/signups|promote/`, `admin/signups/{id}/approve|reject/` | L, A | none; `programsApi` has only enroll, mine, myCertificates | Register button on `ProgramDetail.tsx` (B4); Signups tab in WG-7 | W3 |
| **WG-10 (new)** | P19 A8-T1..T5 | `programs/sessions/{id}/join|checkin|survey|ics/`, `programs/{slug}/sessions/` | L | `ProgramSessions.tsx` lists sessions; no join, check-in, survey or calendar button | buttons in `ProgramSessions.tsx` and `ProgramPath.tsx` | W3 |
| **WG-11 (new)** | P19 A11-T1..T3 | `programs/admin/sponsors/` (+detail), `cohorts/{id}/seat-pools/`, `seat-pools/{id}/assign|release|transfer/` | A, S | none | `AdminSponsors.tsx` plus Seats tab | W4 |
| **WG-12 (new)** | P22 A4, P19 A9 | `programs/admin/programs/{id}/versions|price-band/`, `versions/{id}/publish/`, `version-offers/{id}/approve|decline/` | A | `AdminPrograms.tsx` uses only list and detail | Versions panel in `AdminPrograms.tsx`; offers inbox | W4 |
| **WG-13 (new)** | P21 A8-T1, T2, A4 | `decks/admin/decks/` (+detail, cards, settings, notes, approve), `decks/{id}/build|tools|rehearsal|run-of-show|live/`, `decks/live/{sid}/presenter|control|moderate/` | A, I | `decksApi` has only join, poll, respond, study, present. No admin list, no host controls | `AdminDecks.tsx`, live host console with moderate | W4 |
| **WG-14 (new)** | P20 A1-T6 | `admin/users/{id}/360/` | A | none (nav hidden, no route) | `AdminLearner360.tsx`, link from `AdminUsers.tsx` | W3 |
| **WG-15 (new)** | P06 users bulk | `admin/users/tags/` (+detail), `bulk/`, `bulk/export/` (+file) | A | none | bulk bar and tag filter in `AdminUsers.tsx`; export goes through Approvals | W3 |
| **WG-16 (new)** | P20 risk | `admin/learner-risk/settings/`, `admin/learner-risk/{user_id}/` | A | none | At-risk settings card in cohort Tab (WG-7) and a flag in WG-14 | W4 |
| **WG-17 (new)** | P20 A3 | `notifications/admin/templates/ai-draft/`, `templates/{id}/approve/` | A | none (no `ai-draft` caller; `AdminNotifications.tsx` does not use it) | AI draft and approve buttons in `AdminNotifications.tsx` | W3 |
| **WG-18 (new)** | P20 A2, P06 | `admin/mailboxes/{id}/send-test/`; `admin/ai-control/agent-caps/`, `ai-control/fx/` | A | `api/index.ts` has mailbox list and credential only; no caller for send-test, agent-caps, fx | button in `AdminMailboxes.tsx`; two cards in `AdminAIControl.tsx` | W3 |
| **WG-19 (new)** | P20 A4 | `admin/inbox/` works on `/admin/inbox`. Nav `opsInbox` (`/admin/ops/inbox`) has no route | A | `AdminInbox.tsx` (reachable); duplicate flagged nav entry | point `opsInbox` at `/admin/inbox` or drop it; later ops inbox is P20 A4 | W2 |
| **WG-20 (new)** | P18 Masar | none (static page) | L | `MasarShowcase.tsx` has no route | add route and Features or Programs link, or mark for removal (needs owner) | W3 |

Reachable, for the record (caller found): admin users (stats, list, access, timeline, notes, grants), packages and pricing admin, approvals, inbox, XP rules, AI control (credentials, routes, switches, budgets, limits, feature-groups, pause, reports), staff sessions, launch state, mailboxes list and credential, discussions moderation, masar settings, programs list and detail, cohort dashboard, learner path and teach, decks present, study, join, poll and respond.

## 4. Not verified

- Learner-side links in `Navbar.tsx`, `Features.tsx` and page buttons were not traced one by one. A page can exist (route, caller) and still have no menu link.
- `programs/{slug}/sessions/` and `me/certificates/` have callers, but I did not check that a visible link reaches the page.
- Endpoints for practice, sandbox, simulations, careers, courses and gamification were not walked in this pass (earlier audits cover them; `audit_feature_wiring` lists leaderboard_optout, sim daily and practice ratings with no declared path).
- Flag state on live is unknown (no server access).
