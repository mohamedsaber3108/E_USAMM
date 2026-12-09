# REMAINING QUEUE: every task of the pack that is not live yet

Date: 2026-12-08, status refreshed against main `cb6840f` (PR 339 merged). Source of the task lists: `docs/decisions/ALL-SLICES-PLAN.md` sections 2, 3, 3A (status letters N, O, F, M; X rows are superseded and left out). Rulings and file ownership: `docs/decisions/NEXT-PHASES-AUDIT-AND-PLAN.md` and `docs/kiro-pack/07_CONSISTENCY_AND_OWNERSHIP.md`. Owner list: `docs/OWNER_ACTIONS.md` (OA ids below).

How the Status column was made (2026-12-08, tracker): each task id was looked up on main with `git log` (subjects of the 179 non-merge commits since tag `release-20261207-6`), `git grep` and `git ls-files` for the flags, models, commands and files named in the plan row, and the merge commits for PR numbers. Branches were read with `git branch -v` in the main clone. Not run: tests, build, server, GitHub. A task counts as on main only when code for its done-condition is there; where only part is there, the package is PARTIAL and the missing part is named. PRs 322 to 339 were taken as merged (given by the Lead) and not re-checked on GitHub.

## Status words

- **DONE** = every task id of the package is on main. Moved to "Done on main" below, with the PR or sha.
- **IN-PROGRESS** = an agent is working and a branch `eusam/*` is cut in the main clone. Where tasks of the package are already on main, they are named in the Status cell. A branch with no commit of its own counts as in progress, not as started code.
- **PARTIAL** = some task ids are on main, no branch is working on the rest. The Status cell says `n/m` and names the done ids.
- **NOT-STARTED** = no code on main and no branch.
- On main is not live. Live needs a live tag plus the flag on (see `docs/PROGRESS.md`).

## How to read

- One package = one agent, 2 to 5 hours, one branch `eusam/<type>-<name>` cut from the current `origin/main`, one PR, never build on unmerged code (stack only as the Depends column says, merged first).
- "Main files" are the owned areas (directories, per doc 07). Exact owned files are in the phase plan file. Migration numbers come from the coordinator.
- Depends = packages (RQ ids) or task ids that must be merged first. "none" = can start now. A package listed under "Done on main" counts as merged.
- Blocked-by-owner = OA id, or none. A package with an OA id has a free part: the agent builds everything the OA does not need, behind a flag, and says in the PR what waits.
- Wave: W1 to W5 from the next-phases order; for the older pack P1 critical, P2 visible product, P3 admin, P4 shared and later (owner order of 2026-11-30).
- Helper rules still apply: one plain shell command per call, no network, the Lead pushes. Files in `.github/workflows/` are never uploaded by agents: a package that needs one keeps that commit local and says "blocked: workflow permission".
- Flags stay off by default. Payments stay off. AI content stays draft.
- Before an agent starts a package it must re-check main for the ids in the Status cell (`git log`, `git grep`) and drop done ids.

## Counts (2026-12-08, main `cb6840f`)

| Status | Section A (168) | Section B (31) | Total (199) |
|---|---|---|---|
| DONE on main | 7 | 0 | 7 |
| IN-PROGRESS | 18 | 0 | 18 |
| PARTIAL | 48 | 0 | 48 |
| NOT-STARTED | 95 | 29 | 124 |
| Blocked by owner, free part DONE on main | 0 | 2 (RQ-230, RQ-231) | 2 |

Check: 7 + 18 + 48 + 124 + 2 = 199.

---

## Done on main (moved out of section A)

| Pkg | Task ids | Evidence on main |
|---|---|---|
| RQ-002 | P01 T12, P03 T18, P07 T11, P07 T14, P08 T3, P08 T6 | P01 T12: `6fb28f6c` (pilot_journey command), `1af3f86f` (owner-run script). P03 T18: PR 271 (`6bcbc365`). P07 T11: PR 239 (`e283183b`). P07 T14: PR 263 (`efa0f203`). P08 T3 and T6: PR 278 (`4409963e`). |
| RQ-005 | P26-A0-T1, P26-A0-T2 | PR 336 (`1b018bca`, `d265786a`): `require_recent_mfa` in `users/staff_mfa.py`, used by `admin_ai/views_ai_control.py` and `core/views_mailbox.py`; `mfa_readiness` command; tests `tests_staff_mfa.py`, `tests_staff_mfa_r2.py`. |
| RQ-006 | P24-A1-T4, P24-A1-T5, P24-A1-T11 | PR 325 (`3e9e837`, preview and fix) and PR 337 (`6bfc914`, commit actions, approval, adapter registry in `people/adapters.py`). Actions on main: invite, create, contact. |
| RQ-022 | P20-A3-T1, P20-A3-T3 | PR 335 (`7ee7836`): `OutboxEmail` model, `notifications/outbox.py` (enqueue, release, send modes), `unsubscribe.py`, `unsubscribe_views.py`, List-Unsubscribe headers, migration 0003. The function is named `enqueue`, not `send_via_outbox`. |
| RQ-034 | P25-A1-T3, P25-A1-T4 | PR 330 (`0bb499b`): kinds `stakeholder_roleplay` and `investigation`, flag `SIM_V3_KINDS_ENABLED` (off). |
| RQ-073 | P25-A1-T5, P25-A1-T6, P25-A1-T7 | PR 333 (`3eda22a`): kinds `supply_chain`, `competitive_rounds`, `agent_market` (flag off). |
| RQ-102 | P13B-S2-T01, T02, T03 | T01: PR 261 (at tag -6). T02: `610806e6` (PR 304). T03: `0d5fcc91`. All behind `entitlements.enforce` (off). |

---

## A. Not blocked by the owner (start in this order)

### A1. W1 and open work

| Pkg | Status | Task ids | Main files | Depends | Blocked | Wave |
|---|---|---|---|---|---|---|
| RQ-001 | PARTIAL 9/10. On main: P24-A1-T1 to T3 (PR 325), P24-A5-T1, T2 (PR 328), P20-A1-T1, T2 (PR 324), P20-A2-T1 (`ad7b9a8`), ADR-T1 (PR 323). Left: P20-A1-T4, the "Live now" admin page (only the `online-now` API is on main; the nav placeholder was removed in `246d6b3`) | Finish W1 branches: P24-A1-T1, T2, T3; P24-A5-T1, T2; P20-A1-T1, T2, T4; P20-A2-T1; ADR-T1 | `backend/api/people/`, `payments/pricing.py`, `analytics/`, `services/notification_service.py`, `deploy/`, `docs/runbooks/staging.md` | none | none (P20-A2-T1 merge needs the OA-28 read, 5 min) | W1 |
| RQ-003 | IN-PROGRESS, branch `eusam/feat-rq003-slice1-set2` (no commit yet). 5/6 already on main: P13C T11, T12 (PR 274 `ebd4d3d`, routes `users/<id>/entitlements/`, `packages/`, `overrides/`), P13C T18 (PR 274 `098a91d`, `AdminUserPackages.tsx`), P14 T12 (`practice/v2/history/`), P14 T13 (PR 277 `ad715cf`). Left: P14 T14 (no hook file or mastery call in `practice/`) | Open slice-1 branches, set 2: P13C T11, T12, T18; P14 T12, T13, T14 | `billing/`, `practice/`, admin packages | none | none | P2 |
| RQ-004 | IN-PROGRESS, branch `eusam/feat-rq004-slice1-set3` (no commit yet). 6/7 already on main: P17 T13 (PR 259 `7e85845`, `ExploreMap.tsx`, `ReturnToPath.tsx`), P18 T11 and T13 (`a448892`, `f97a3cd`), P18 T12 (PR 270 `11442798`, `2b8512f`), P18-S2-T13 and T16 (same commits: routes list, soft reset). Left: P17 T8 (no `journey/map/` endpoint; PR 259 built the map client-side in `exploreTree.ts`) | Open slice-1 branches, set 3: P17 T8, T13; P18 T11, T12, T13; P18-S2-T13, T16 | `courses/services/scene_spec.py`, `core/ai_*`, `admin_ai/` | none | none | P1 |
| RQ-007 | PARTIAL 1/3. On main: P24-A1-T7 (PR 337: 24 h undo, audit, error file, purge, resume). Left: T6 (enrol, grant, tag actions; the adapter has only invite, create, contact), T8 (`PeopleImport` UI; no such file) | P24-A1-T6, T7, T8 (enrol/grant/tag actions, undo and audit, `PeopleImport` UI) | `people/`, `frontend/.../AdminUsers.tsx` | RQ-006 | none | W1 |
| RQ-008 | IN-PROGRESS, branch `eusam/feat-rq008-users-bulk` (no commit yet). Nothing of it on main (no tag model, no bulk actions) | P24-A2-T1, T2, T3, T5 (tags, bulk actions, bulk export, bulk bar UI) | `users/`, `frontend/.../AdminUsers.tsx` | RQ-001 | none | W1 |
| RQ-009 | IN-PROGRESS, branch `eusam/feat-promo-field-switch` (no commit yet). Nothing on main (`promo_field_visible` not found) | P24-A4-T1, T2, T3, T4 (promo field switch, hidden/soft-delete codes, scope rules, auto-apply link) | `payments/`, `AdminPromoCodes.tsx` | none | none | W1 |
| RQ-010 | IN-PROGRESS (per the Lead's agent list "promo switch + price UI"; no own branch seen). On main only the backend of T1, T2 (PR 328). T3 (warning band UI) and T4 (`PriceChange` history) not found | P24-A5-T3, T4 (pricing UI warning band, `PriceChange` history) | `payments/`, `AdminPricing.tsx` | RQ-001 | none | W1 |
| RQ-011 | IN-PROGRESS, branch `eusam/feat-segments` (no commit yet). Nothing on main (no `Segment` model) | P20-A1-T3, T5, T6 (`services/segments.py`, Learner 360 API and `AdminLearner360.tsx`) | `analytics/`, `frontend/.../AdminLearner360.tsx` | RQ-001 | none | W1 |
| RQ-012 | IN-PROGRESS, branch `eusam/feat-mailbox-adapters` (no own commit yet). On main: P20-A2-T2 (PR 338 `1c16839`: mailbox fields, encrypted write-only secrets, step-up and audit). Left: P20-A2-T3 adapters, P24-A3-T1, T2 (`mailbox_pool.py` not found) | P20-A2-T2, T3 with P24-A3-T1, T2 (one agent: `GmailAccount` fields, secret box, adapters Gmail OAuth/SMTP/SES, pool selector, schedule evaluator) | `core/models.py`, `services/mailbox_pool.py`, `core/secret_box` | RQ-001, RQ-005 | none | W1 |
| RQ-013 | NOT-STARTED | P24-A3-T3, P20-A7-T1, P20-A2-T7 (mailboxes page, nav group, `ops.mailboxes_max` key). Note: P20-A7-T1 (Learner Ops nav group) is already on main, PR 329 (`e58cfea`, `246d6b3`); drop it from this package | `frontend/.../navConfig`, `AdminMailboxes` | RQ-012 | none | W1 |

### A2. W2

| Pkg | Status | Task ids | Main files | Depends | Blocked | Wave |
|---|---|---|---|---|---|---|
| RQ-014 | PARTIAL 1/2. On main: P19-A1-T1 (PR 332 `0dffd20`: `Cohort`, `CohortMember`, three constraint swaps in `0006`, reverse guard). P19-A13-T1: only the isolation tests inside `tests_cohorts.py`, no full fixture set | P19-A1-T1 (cohort models, ALL THREE constraint swaps in one migration) and P19-A13-T1 (isolation fixtures). Tested on a restored dump in a throwaway container only | `programs/models.py`, `programs/migrations/` | none | W2 |
| RQ-015 | PARTIAL 1/3. On main: P19-A1-T4 (PR 332: `cohort_scope.py`, cohort-aware enrol and sessions, leak fix `e387336`). Left: T2 (object-scope permission class and catalogue codes), T3 (cohort admin API) | P19-A1-T2, T3, T4 (object-scope permission, cohort admin API, cohort-aware enrol and sessions view incl. leak fix) | `programs/` | RQ-014 | none | W2 |
| RQ-016 | NOT-STARTED | P19-A1-T5, P19-A12-T1, T2, T3 (cohort page tab shells, feature keys, kill switches, nav) | `frontend/.../admin/programs`, `billing/seed_registry.py` | RQ-015 | none | W2 |
| RQ-017 | IN-PROGRESS, branch `eusam/feat-rq017-sessions-qr` (no commit yet). Nothing on main | P19-A8-T1, T2, T5 (session fields, staff session API, checklist) | `programs/` | RQ-015 | none | W2 |
| RQ-018 | IN-PROGRESS, same branch as RQ-017. Nothing on main (no `Attendance`) | P19-A8-T3, T4 (attendance, rotating QR check-in, survey) | `programs/` | RQ-017 | none | W2 |
| RQ-019 | IN-PROGRESS, branch `eusam/feat-rq019-cohort-signup` (no commit yet). Nothing on main (`joinable_cohort` and `seats_left` helpers in `cohort_scope.py` only) | P19-A4-T1, T5 (cohort signup modes, capacity, waitlist) | `programs/` | RQ-015 | none | W2 |
| RQ-020 | IN-PROGRESS, branch `eusam/feat-p19-roster` (no own commit yet). Nothing on main (the adapter registry from PR 337 is ready for it) | P19-A4-T3, T4, T7 (roster adapter, invitation and 18+, register button and Roster tab) | `programs/`, `people/` adapter, frontend | RQ-006, RQ-019 | none | W2 |
| RQ-021 | NOT-STARTED | P10-S2-T05, P19-A4-T2 (paid program order and grant on verified payment, payments off) | `payments/`, `bundles/`, `programs/` | RQ-019 | none | W2 |
| RQ-023 | NOT-STARTED | P20-A3-T2, T4, T8 (templates, automation engine and 6 seeds, bounce handling) | `mailops/` | RQ-022 (done) | none | W2 |
| RQ-024 | PARTIAL 1/3. On main: P20-A5-T1 (PR 335: `resolve_mode`, `never_auto` deny list, `submit_for_approval`, no-self-approval test). Left: T2 Approval Center UI, T3 pause and digest | P20-A5-T1, T2, T3 (approval kinds, send modes, Approval Center UI, pause, digest) | `ops/`, `mailops/`, frontend | RQ-022 (done) | none | W2 |
| RQ-025 | NOT-STARTED | P20-A3-T6, P24-A3-T4, P20-A2-T6 (manual campaigns, scheduled sends, mailbox health and DNS checker) | `mailops/`, `core/` | RQ-023, RQ-024 | none | W2 |
| RQ-026 | NOT-STARTED | P20-A1-T7, T8, P24-A2-T4 (remaining segments, funnels and heatmap, filters) | `analytics/`, `users/` | RQ-011 | none | W2 |
| RQ-027 | PARTIAL 0/3. PR 331 (`3874c2e`) added `services/card_patterns.py` (registry, `validate_pattern_use`, `check_variety`). Not found: `docs/content/PATTERNS.md` (only `CARD_GRAMMAR.md`), `select_pattern`, objective classifier | P23-A1-T1, T2, P23-A5-T1 (24 patterns doc, registry, classifier) | `docs/content/PATTERNS.md`, `courses/services/card_patterns.py` | none | none | W2 |
| RQ-028 | PARTIAL 0/2. PR 331 added `services/card_elements.py` (backend element registry, `validate_element`). Not shown: one table shared with the frontend, the 12 new blocks | P23-A2-T1, T2 (one block registry, first 12 blocks on installed libraries) | `courses/services/scene_spec.py`, `frontend/.../blocks` | P17 merged | none | W2 |
| RQ-029 | NOT-STARTED | P23-A2-T3 (second 7 blocks, new libraries, DEPENDENCIES.md rows, 7-day rule) | frontend blocks, `DEPENDENCIES.md` | RQ-028 | none | W2 |
| RQ-030 | PARTIAL 2/3. On main (PR 331): P23-A4-T1 (`card_richness.py` scorer), P23-A4-T3 (gate 11 in `quality_bar.py`, report-only). Left: T2 AI judge (the file says "no AI judge yet") | P23-A4-T1, T2, T3 (richness scorer, AI judge via AI Control, gate 11 warn mode) | `courses/services/quality_bar.py`, `CardExperience` | RQ-027 | none | W2 |
| RQ-031 | PARTIAL 1/2. On main: P23-A4-T4 (lesson average 80 rule in `card_richness.course_findings`). Left: T5 generator retry loop | P23-A4-T4, T5 (lesson rule, generator retry loop) | `courses/services/` | RQ-030 | none | W2 |
| RQ-032 | IN-PROGRESS, branch `eusam/feat-rq032-sim-db-store` (no commit yet). Nothing on main (simulations migrations stop at 0018) | P25-A0-T1, T2, T3 (ADR, migration 0019, `load_spec` DB first) | `simulations/models.py`, `simulations/engine/` | none | none | W2 |
| RQ-033 | PARTIAL 1/2. On main: P25-A1-T1 (PR 330, `kinds/registry.py`). `queue_ops.py` code is on main (PR 330) but the 1,000-tick benchmark result is not recorded anywhere, so T2 stays open | P25-A1-T1, T2 (kind registry, `queue_ops` with 1,000-tick benchmark) | `simulations/engine/kinds/` | none | none | W2 |
| RQ-035 | NOT-STARTED | P24-A4-T5, P24-A5-T6, T7 (partner report, sale schedule, same controls for bundles and programs) | `payments/`, `bundles/`, `programs/` | RQ-009, RQ-010 | none | W2 |

### A3. W3

| Pkg | Status | Task ids | Main files | Depends | Blocked | Wave |
|---|---|---|---|---|---|---|
| RQ-036 | IN-PROGRESS, branch `eusam/feat-copilot-readonly-tools` (no commit yet; the Lead's "copilot read-only" agent). The P08 tool registry (PR 220) is on main; `WRITE` set, `report` tool not found | P26-A1-T1, T5, P26-A2-T1, T2 (registry as allow-list, `report`, plan lifecycle, autonomy) | `admin_ai/` | RQ-005 (done) | none | W3 |
| RQ-037 | NOT-STARTED | P26-A1-T2, T3, P26-A3-T1 (real `create_course`, `revise_course`, quality loop). `create_course` is still preview only on main | `admin_ai/`, `courses/` | RQ-036 | none | W3 |
| RQ-038 | NOT-STARTED | P26-A2-T4, T5, T6 (rq executor, undo, audit completeness) | `admin_ai/` | RQ-036 | none | W3 |
| RQ-039 | IN-PROGRESS, same branch as RQ-036. Nothing of it on main (no read tools with fence beyond P08, no React `/admin/ai`) | P26-A4-T1, T2, T3, P26-A5-T1, T2 (read tools with fence, memory, model routing, React `/admin/ai`, redirect) | `admin_ai/`, frontend `/admin/ai` | RQ-036 | none | W3 |
| RQ-040 | IN-PROGRESS, branch `eusam/feat-rq040-decks-app` (no commit yet). Nothing on main (no `decks` app, no `Course.is_internal`) | P21-A1-T1, T2, T3, T4 (ADR, `Course.is_internal`, `decks` app, deck settings) | `courses/models.py`, `decks/` (new) | none | none | W3 |
| RQ-041 | NOT-STARTED | P21-A2-T1, T2, P21-A8-T3 (deck grammar, quality hook, feature keys and kill switch) | `decks/`, `quality_bar.py` | RQ-040 | none | W3 |
| RQ-042 | NOT-STARTED | P21-A4-T1, T2, T4 (presenter view, console, self-study view) | frontend `/present`, `decks/` | RQ-040 | none | W3 |
| RQ-043 | NOT-STARTED | P21-A7-T1, T2 (AI deck builder, instructor tools; budget default per OA-24) | `decks/`, `ai/` | RQ-041 | none | W3 |
| RQ-044 | NOT-STARTED | P20-A1-T10, P20-A3-T5, T7 (at-risk score, remaining automations, AI template drafts) | `analytics/`, `mailops/` | RQ-026, RQ-023 | none | W3 |
| RQ-045 | IN-PROGRESS, branch `eusam/feat-rq045-assessment-items` (no commit yet). Nothing on main | P20-A6-T1, T2, T5 (item visibility fields, generator, cross-content page) | `courses/`, `practice/`, frontend | none | none | W3 |
| RQ-046 | NOT-STARTED | P20-A6-T3, T4 (AI rubric grading, feedback via outbox) | `ai_workspace/`, `mailops/` | RQ-045, RQ-022 (done) | none | W3 |
| RQ-047 | NOT-STARTED | P25-A2-T1, T2, T3 (v3 dashboard, charts, lever unlock) | frontend `features/simplay/` | RQ-032 | none | W3 |
| RQ-048 | NOT-STARTED | P25-A2-T4, T5, T6 (stakeholders panel, rounds, debrief) | `simulations/`, frontend | RQ-034 (done), RQ-032 | none | W3 |
| RQ-049 | IN-PROGRESS, branch `eusam/feat-p25-kinds-batch3` (no own commit yet; the Lead's "P25 kinds 9-10 + playtest" agent). Nothing of the playtest on main | P25-A5-T1, T2, T3 (bot policies, playtest, publish gate and CI job) | `simulations/engine/analysis/` | RQ-033 | none | W3 |
| RQ-050 | NOT-STARTED | P19-A2-T1, T2, P19-A5-T1, T2 (materials model and learner API, mailbox per cohort, program templates) | `programs/`, `mailops/` | RQ-015, RQ-023 | none | W3 |
| RQ-051 | NOT-STARTED | P19-A5-T3, T4, T5 (11 automations, send-mode rules, `.ics`) | `programs/`, `mailops/` | RQ-050, RQ-024 | none | W3 |
| RQ-052 | NOT-STARTED | P24-A3-T6, P24-A1-T9, P24-A5-T8 (calendar view, course and campaign mounts, optional second approval) | `people/`, frontend | RQ-025, RQ-007 | none | W3 |
| RQ-053 | NOT-STARTED | P20-GATE run and notes for items that need no owner (4 and 5) and the release note | `docs/releases/` | RQ-044, RQ-046 | none (items 1 to 3 need OA-13, OA-14, see B) | W3 |

### A4. W4

| Pkg | Status | Task ids | Main files | Depends | Blocked | Wave |
|---|---|---|---|---|---|---|
| RQ-054 | NOT-STARTED | P19-A2-T3, T4, T5 (learner path, instructor page, deck kind) | `programs/`, frontend `/teach` | RQ-050, RQ-042 | none | W4 |
| RQ-055 | NOT-STARTED | P19-A3-T1, T5, T6 (`ProgramVersion`, price band suggestion, `AIUsageLog` scope) | `programs/`, `core/` | RQ-015 | none | W4 |
| RQ-056 | NOT-STARTED | P19-A3-T2, T3 (brief form, outline generation, per-session job) | `programs/`, `ai/` | RQ-055, RQ-043, RQ-031 | none | W4 |
| RQ-057 | NOT-STARTED | P19-A3-T4, T7 (quality wiring and fix queue, builder wizard) | `programs/`, frontend | RQ-056 | none | W4 |
| RQ-058 | NOT-STARTED | P19-A6-T1, T2, T3 (learner state machine, join-click tracking, at-risk tasks) | `programs/`, `analytics/` | RQ-011, RQ-017 | none | W4 |
| RQ-059 | NOT-STARTED | P19-A6-T4, P10-S2-T09, P10-S2-T14 (cohort dashboard, instructor view, completion rule keys) | `programs/`, frontend | RQ-058, RQ-018 | none | W4 |
| RQ-060 | NOT-STARTED | P19-A7-T1, T2, T3 (assignment models, submission API, grader queue) | `programs/` | RQ-015, RQ-017 | none (upload limits: default taken, OA-27) | W4 |
| RQ-061 | NOT-STARTED | P19-A7-T4, T5, T6, T7 (AI rubric suggestion, pre/post and exam gate, disputes, integrity) | `programs/`, `ai_workspace/` | RQ-060, RQ-046 | none | W4 |
| RQ-062 | NOT-STARTED | P19-A13-T2, P19-GATE-S3, P19-GATE-S4 (pilot gate scripts and evidence) | `docs/releases/`, scripts | RQ-051, RQ-057, RQ-061 | none | W4 |
| RQ-063 | NOT-STARTED | P21-A3-T1, T2, T3 (live block schema, components, public strip) | `decks/`, frontend blocks | RQ-028, RQ-040 | none | W4 |
| RQ-064 | NOT-STARTED | P21-A5-T1, T2 (ADR Channels, ASGI service, nginx, systemd, deploy block text; memory test) | `config/asgi.py`, `deploy/` | RQ-040 | none | W4 |
| RQ-065 | NOT-STARTED | P21-A5-T3, T4, T5, P21-A4-T3 (live session models, resync and moderation, poll fallback, audience view) | `decks/`, frontend `/join` | RQ-064, RQ-063 | none | W4 |
| RQ-066 | NOT-STARTED | P21-A5-T6, P21-A6-T1, P21-A7-T3, P21-A8-T1 (offline bundle, points via XPRule, PDF handout, admin) | `decks/`, `gamification/` | RQ-065 | none | W4 |
| RQ-067 | NOT-STARTED | P21-A9-T1, P21-A6-T2, P21-A8-T2, P21-GATE (load test, tracking feed, live monitor, gate run) | `decks/`, `docs/` | RQ-065 | none | W4 |
| RQ-068 | NOT-STARTED | P22-A1-T1, T2, P22-A2-T1 (context builder, inject into `CoachChatView`, role router) | `ai_coach/`, `programs/program_context.py` | RQ-015, RQ-050 | none | W4 |
| RQ-069 | NOT-STARTED | P22-A2-T2, T3 (tutor hints with release-state check, coach plan) | `ai_coach/` | RQ-068, RQ-060, RQ-024 | none | W4 |
| RQ-070 | NOT-STARTED | P22-A2-T4, P22-A3-T1, T3 (staff assistant, grounded answers, logging) | `ai_coach/`, `programs/` | RQ-068, RQ-058 | none | W4 |
| RQ-071 | NOT-STARTED | P22-A4-T1, T2, T3, T4 (`MasarProgramSettings`, enforcement, feature keys, settings UI) | `programs/`, frontend | RQ-015 | none | W4 |
| RQ-072 | NOT-STARTED | P22-A5-T1, T3, T4, T5 (leak tests, nudge test, escalation tests, pilot run) | tests, `docs/` | RQ-069, RQ-070 | none (A5-T2 and A3-T2 are OA, see B) | W4 |
| RQ-074 | IN-PROGRESS, branch `eusam/feat-p25-kinds-batch3` (no own commit yet). 2/3 on main: P25-A1-T8 `crisis_timeline`, T9 `portfolio_project` (PR 333). Left: T10 `workspace` | P25-A1-T8, T9, T10 (kinds `crisis_timeline`, `portfolio_project`, `workspace`) | `simulations/engine/kinds/` | RQ-033 | none | W4 |
| RQ-075 | NOT-STARTED | P25-A2-T7, P25-A5-T4, P25-A6-T1 (element kit, content checks, studio editors) | frontend, `simulations/` | RQ-028, RQ-049, RQ-032 | none | W4 |
| RQ-076 | NOT-STARTED | P25-A6-T2, P25-A3-T1, T2 (playtest page, instructor-led run, teaching note) | `simulations/`, frontend | RQ-075, RQ-048 | none | W4 |
| RQ-077 | NOT-STARTED | P25-A3-T3 (teams and multiplayer on the real-time layer) | `simulations/`, `decks/` consumers | RQ-065 | none | W4 |
| RQ-078 | NOT-STARTED | P25-A4-T1, T2, T3 (inventory job, richer v1 extractor, archetype classifier) | `simulations/` | RQ-032 | none | W4 |
| RQ-079 | NOT-STARTED | P25-A4-T6, P25-A7-T1 (first 3 exemplars, then rest; upgraded flag with v1 fallback) | `simulations/`, seeds | RQ-049, RQ-032 | none | W4 |
| RQ-080 | NOT-STARTED | P25-A7-T1 remaining exemplars (22 total, 4 to 6 per sitting; split in two PRs) | seeds | RQ-079 | none | W4 |

### A5. W5

| Pkg | Status | Task ids | Main files | Depends | Blocked | Wave |
|---|---|---|---|---|---|---|
| RQ-081 | NOT-STARTED | P19-A9-T1, T2, P19-A4-T6 (certificate template FK, `Sponsor`, `SeatPool`) | `programs/` | RQ-015, RQ-019 | none | W5 |
| RQ-082 | NOT-STARTED | P19-A9-T3, T5, P19-A6-T5 (issue rules and batch approval, public verify, cross-program overview) | `programs/` | RQ-081, RQ-061 | none | W5 |
| RQ-083 | NOT-STARTED | P19-A10-T1, T2, P19-A11-T1 (survey AI summary, cost dashboard, sponsor pipeline) | `programs/` | RQ-055, RQ-081 | none | W5 |
| RQ-084 | NOT-STARTED | P19-A11-T2, T3, P19-GATE-S5 (without Arabic PDF), S6, S7 | `programs/`, `docs/` | RQ-083 | none | W5 |
| RQ-085 | NOT-STARTED | P23-A2-T4, P23-A3-T1 (heavy blocks, domain packs) | frontend blocks, `card_patterns` data | RQ-028 | none | W5 |
| RQ-086 | NOT-STARTED | P23-A6-T1, T3 (30 exemplar cards, CI regression) | `courses/`, CI | RQ-030 | none | W5 |
| RQ-087 | NOT-STARTED | P23-A6-T2, P23-A7-T1, P23-A8-T1 (patterns admin page, diagram style, snapshots) | frontend | RQ-085 | none (Playwright run waits for OA-06, see B) | W5 |
| RQ-088 | NOT-STARTED | ADR-T2, ADR-T4 (licence scan and SBOM job kept local if workflow file, Valkey note) | `deploy/`, `docs/decisions/` | none | none | W5 |

### A6. Older pack, P1 critical (security, ops, AI control, entitlements, payments code)

| Pkg | Status | Task ids | Main files | Depends | Blocked | Wave |
|---|---|---|---|---|---|---|
| RQ-089 | PARTIAL 2/5. On main: P09-S2-T02 (`e5ccdcd8` dependency audit gate script), P09-S2-T14 (`de07655c` bundle budget script). Left: P00-S2-T01, T02, P09-S2-T01 | P00-S2-T01, T02, P09-S2-T01, T02, T14 (audit profile, re-audit, Trivy/Semgrep, pip-audit/npm audit gate, bundle budget; workflow files stay local) | `docs/audit/`, `.github/` (local only), `scripts/` | none | none | P1 |
| RQ-090 | NOT-STARTED | P09 T4, T7, P09-S2-T17, T18 (slice-1 leftovers, metrics ADR, CSP report-only) | `config/`, `docs/decisions/` | none | none | P1 |
| RQ-091 | PARTIAL 1/5. On main: P09-S2-T11 (`20b7bac0` host health on System Health). Left: T09, T10, T12, T13 | P09-S2-T09, T10, T11, T12, T13 (security mentor, containment, system health, incidents, release health) | `analytics/`, `core/`, admin pages | RQ-090 | none | P1 |
| RQ-092 | PARTIAL 2/6. On main: P12-S2-T09 (`74701dab`, `da8182e2`), P12-S2-T10 (`512f01ee`). Left: P12 T13, P09-S2-T15, P12-S2-T04, T08 | P12 T13, P09-S2-T15, P12-S2-T04, T08, T09, T10 (slice-1 leftover, restore drill automation, progressive flag enable, cron prune, report template, 24 h watch) | `deploy/`, `docs/ops/` | none | none | P1 |
| RQ-093 | PARTIAL 3/4. On main: P18-S2-T02 (`995e19b8` `check_ai_vault`), T07 (`d81ca2b2` scrubber), T27 (`fd828d2f` vault Django admin). Left: T03 `reencrypt_ai_vault` (not found) | P18-S2-T02, T03, T07, T27 (`check_ai_vault`, `reencrypt_ai_vault`, scrubber, vault Django admin) | `core/ai_credentials*`, `core/management/` | none | none | P1 |
| RQ-094 | PARTIAL 2/3. On main: P18-S2-T04 (`f6d9aaad`), T05 (PR 336 `d265786`, `staff_mfa.py` stores the key through `secret_box`). T06: the data migration `users/0016_encrypt_staff_totp_keys.py` is on main, the command `encrypt_staff_totp_keys` is not | P18-S2-T04, T05, T06 (encrypted TOTP key, enrol uses secret box, encrypt command) | `users/staff_mfa*`, migrations | RQ-005 (done) | none | P1 |
| RQ-095 | PARTIAL 0/5. `is_primary` and primary-first order exist in `core/models.py`; `rotation_due_at` and a route pause field were not found; no resolver order test found | P18-S2-T08, T09, T10, T11, T42 (primary credential, resolver order, probe uses resolver, hot rotation test) | `core/ai_*` | RQ-093 | none | P1 |
| RQ-096 | PARTIAL 1/6. On main: P18 T7 (step-up, replaced the stub, PR 336). Left: P18 T14, T16, P18-S2-T12, T18, T20 | P18 T7, P18 T14, P18 T16, P18-S2-T12, T18, T20 (step-up, notification mail, budgets API, usage board API) | `core/`, `admin_ai/` | RQ-005 (done) | none | P1 |
| RQ-097 | PARTIAL 2/5. On main: P18-S2-T21, T22 (PR 336: `AdminStaffMFA.tsx`, `StaffStepUp.tsx`). Left: T24, T25, T26 tabs | P18-S2-T21, T22, T24, T25, T26 (security pages, step-up retry, credentials/test/routing/budget tabs) | frontend `/admin/security`, `/admin/ai-control` | RQ-094, RQ-095 | none | P1 |
| RQ-098 | PARTIAL 2/5. On main: P18-S2-T28 (`c77d849d`, PR303 `633c7226`), T29 (`674af921`). Left: T30 `go_live_preflight` (not found), T39 (only `no-coming-soon.test.ts` exists, not the full scan), T40 (`docs/LAUNCH_STATE.md` exists, the every-flag test does not) | P18-S2-T28, T29, T30, T39, T40 (launch-state API and card, `go_live_preflight`, static scan, LAUNCH_STATE.md) | `core/`, `docs/` | none | none | P1 |
| RQ-099 | PARTIAL 1/4. On main: P18-S2-T37 report mode (`30772677` `audit_feature_wiring`). Left: T36 map, T38 strict mode, P12-S2-T05 | P18-S2-T36, T37, T38, P12-S2-T05 (feature switches map, wiring audit and strict mode, flag command) | `billing/`, `core/management/` | RQ-098, RQ-105 | none | P1 |
| RQ-100 | NOT-STARTED | P18-S2-T31, T32 (provider adapter interface behind flag, openai-compatible adapter) | `ai/`, `core/` | RQ-095 | none | P1 |
| RQ-101 | NOT-STARTED | P18 activation steps without an OA: P18-S2-A02, A07, A09, A10, A12, A14, A15 (each a deploy-sheet step with evidence; Lead and owner run on live) | `docs/releases/`, `deploy/` | RQ-099, RQ-105 | none | P1 |
| RQ-103 | PARTIAL 2/3. On main: P13B-S2-T04 (`aa0b6ae7` practice submit), T05 (`09fc2282` sandbox execute). Left: T06 certificate issue | P13B-S2-T04, T05, T06 (wire practice, sandbox, certificate issue) | `practice/`, `courses/`, `certificates` | none | none | P1 |
| RQ-104 | NOT-STARTED. `can_access_course` exists in `services/entitlements.py` but enrol and content views do not call it | P13B T5, T6, T7, P13B-S2-T07, T08 (slice-1 leftovers, enroll and content call `can_access_course`) | `billing/`, `courses/` | RQ-102 (done) | none | P1 |
| RQ-105 | NOT-STARTED | P13B-S2-T09, T11, T12, T13, T14 (package purchase wiring, backfill, scheduled versions, org tables, counter benchmark) | `billing/`, `payments/` | RQ-104 | none | P1 |
| RQ-106 | NOT-STARTED | P13B-S2-T15, T18, P14-S2-T20 (frontend meters and upsell modal, free tutorial always open, practice entitlements) | frontend, `billing/` | RQ-103 | none | P1 |
| RQ-107 | NOT-STARTED | P07 T1, T3, T4, T5 (slice-1 payments leftovers) | `payments/` | none | none | P1 |
| RQ-108 | PARTIAL 1/4. On main: P07-S2-T14 (`dee6387b` funnel events). Left: P07 T13, T15, P07-S2-T13 | P07 T13, T15, P07-S2-T13, T14 (slice-1 leftovers, webhook framework, payment funnel events) | `payments/`, `analytics/` | RQ-107 | none | P1 |
| RQ-109 | PARTIAL 1/5. On main: P07-S2-T11 (`7bf3aa21`, `758c5d21`, PR 295). Left: T16, T18, T19, T20 | P07-S2-T11, T16, T18, T19, T20 (promo batch and race safety, reconciliation, subscriptions dunning, PDF invoices, abandoned order email consent-aware) | `payments/` | RQ-108 | none (T20 mail waits for OA-10, free part first) | P1 |
| RQ-110 | NOT-STARTED | P06 T3, P06-S2-T01, T03 (slice-1 leftover, permission catalogue seed, endpoint matrix test) | `users/permissions*`, tests | none | none | P1 |
| RQ-111 | PARTIAL 1/5. On main: P06-S2-T09 (`74a44027` kill switch with reason, audit, inbox notification). Left: T10 to T13 | P06-S2-T09, T10, T11, T12, T13 (kill switches, field encryption, email accounts page, integrations page, session list) | `core/`, `users/` | RQ-110 | none | P1 |

### A7. Older pack, P2 visible product (learner side)

| Pkg | Status | Task ids | Main files | Depends | Blocked | Wave |
|---|---|---|---|---|---|---|
| RQ-112 | PARTIAL 3/4. On main (PR 310): P01-S2-T01 (`994d7eda`), T02 (`56bce8ee`), T03 (`4bbec376`). Left: T05 legacy redirect | P01-S2-T01, T02, T03, T05 (lesson start/end screens, review mode, mobile drawer, legacy redirect) | `frontend/src/features/learn*` | none | none | P2 |
| RQ-113 | NOT-STARTED | P11 T9, T10, P01-S2-T04, P11-S2-T07, T08, T11 (slice-1 leftovers, player a11y, motion language, tour, admin tokens) | frontend | none | none | P2 |
| RQ-114 | PARTIAL 2/3. On main (PR 286): P11-S2-T06 (`4459461b`), P11-S2-T09 (`947d5691`). T05 only partly: `888a9047` lazy-loads recharts simulation views, not Monaco, Sandpack, Pyodide, Excalidraw, React Flow | P11-S2-T05, T06, T09 (lazy load heavy libs, empty/error states, UX audit list) | frontend | RQ-089 | none | P2 |
| RQ-115 | NOT-STARTED | P11-S2-T10, P11-S2-T02, T01 (top 15 fixes, consistency pass, CMS landing redesign) | frontend | RQ-114, RQ-143 | none | P2 |
| RQ-116 | NOT-STARTED. P02 T12 is partly on main (Module Mastery Check and remediation, PR 291 `c2795a0`); T10, T11, T13, T14 not found (no exit ticket, no `CodeChallengeCard`, no remediation command) | P02 T10, T11, T12, T13, T14 (slice-1 leftovers) | `courses/`, `practice/` | none | none | P2 |
| RQ-117 | PARTIAL 2/3. On main (PR 296): P02-S2-T06 (`1a79f58c`), T07 (`bd6038b6`). Left: T01 knowledge variants | P02-S2-T01, T06, T07 (knowledge variants, feedback contract UI, confidence marking) | `courses/`, frontend | RQ-116 | none | P2 |
| RQ-118 | PARTIAL 1/3. On main: P02-S2-T08 (`d5e69432`). Left: T02, T09 | P02-S2-T02, T09, T08 (quiz variants, assessment blueprint, skip-if-known) | `courses/` | RQ-116 | none | P2 |
| RQ-119 | NOT-STARTED | P02-S2-T03, T04, T05, T10, T12 (action, discussion, power variants, question bank, rebuild pilot with gate proof) | `courses/`, frontend | RQ-117, RQ-118 | none | P2 |
| RQ-120 | NOT-STARTED | P03 T4, T6, T7, T10, T11, T12 | `gamification/`, `analytics/`, `learning` | none | none | P2 |
| RQ-121 | NOT-STARTED | P03 T13, T14, T15, T16, T17, T19, T21 | same | RQ-120 | none | P2 |
| RQ-122 | PARTIAL 2/4. On main: P03-S2-T01 (PR 284 `f9f8700b` skill tree), T03 (`4f625ea8` achievements). Left: T02 career ladder, T04 challenges | P03-S2-T01, T02, T03, T04 (skill tree, career ladder, achievements, challenges) | `analytics/`, `careers/`, frontend | RQ-120 | none | P2 |
| RQ-123 | PARTIAL 2/4. On main: P03-S2-T05 (PR 285 leagues), T07 (`23c99b81` learner insights). Left: T06 retention test, T16 (seed leaderboard exists in `b1553f9c`, per-seed and difficulty boards not confirmed) | P03-S2-T05, T06, T07, T16 (leagues, retention test, analytics page, seeded boards) | `gamification/`, frontend | RQ-121 | none | P2 |
| RQ-124 | PARTIAL 2/3. On main (PR 287 `2f02304c`): P03-S2-T08 (threads, posts, reports), T09 (moderation). Left: T10 AI helper | P03-S2-T08, T09, T10 (discussions app, moderation queue, AI helper) | new app `discussions/` | none | none | P2 |
| RQ-125 | PARTIAL 1/4. On main: P03-S2-T12 (`ca9d03b3` reminder policy). Left: T13, T14, T15 | P03-S2-T12, T13, T14, T15 (reminder policy, review reminder job, anchored rubric, companion mode) | `notifications/`, `ai_coach/` | RQ-121 | none (frequency numbers: default taken) | P2 |
| RQ-126 | NOT-STARTED | P03-S2-T11, P05-S3-T20 (team missions) | `gamification/`, `simulations/` | RQ-133 | none | P2 |
| RQ-127 | PARTIAL 2/4. On main (PR 298): P04-S2-T06 (`2f9090dd`), T07 (`0fbea0bd`). Left: P04 T6, P04-S2-T08 | P04 T6, P04-S2-T06, T07, T08 (AI skin, attribution, expert policies, advisor dialogue) | `simulations/engine/` | none | none | P2 |
| RQ-128 | PARTIAL 1/5. On main: P04-S2-T11 (`37299d44` expression linter). Left: T09, T10, T12, T13 | P04-S2-T09, T10, T11, T12, T13 (rubric, evidence rules, expression linter, rival policy, snapshot retention) | `simulations/engine/` | RQ-127 | none | P2 |
| RQ-129 | PARTIAL 3/5. On main (PR 292): P05 T10 (`6b98bc9a`), T13 (`31a175b5`), T14 (`b1553f9c`). Left: T15, T17 | P05 T10, T13, T14, T15, T17 (slice-1 leftovers) | `simulations/`, frontend | none | none | P2 |
| RQ-130 | NOT-STARTED | P05-S2-T01, T02, T03 (hero packs 1 to 3) | `simulations/` seeds | RQ-033, RQ-129 | none | P2 |
| RQ-131 | NOT-STARTED | P05-S2-T10, T11, T12, T21, T22, T23 (weekly challenge, tournaments, skill trees, black swan, unlock, limits) | `simulations/`, frontend | RQ-129, RQ-122 | none | P2 |
| RQ-132 | NOT-STARTED | P05-S2-T13, T14, T16, T17, T18 (studio editor, causal map, AI draft, debrief comparison) | frontend studio, `simulations/` | RQ-128, RQ-075 | none | P2 |
| RQ-133 | NOT-STARTED | P05-S3-T04, T05, T06 (packs 4 to 6) | seeds | RQ-130 | none | P2 |
| RQ-134 | NOT-STARTED | P05-S3-T07, T08, T09, T24 (packs 7 to 9, remaining domains) | seeds | RQ-133, RQ-074 | none | P2 |
| RQ-135 | PARTIAL 2/4. On main: P14 T15 (`b5da7201` `code_trace`), P14-S2-T04 (`9c770bf2` `chart_read`, `diagnosis_logs`). Left: S2-T02 `sql_query`, S2-T03 SymPy families | P14 T15, P14-S2-T02, T03, T04 (slice-1 leftover, `sql_query`, numeric and expression families with SymPy, chart_read and logs) | `practice/` | none | none | P2 |
| RQ-136 | PARTIAL 2/4. On main (PR 299): P14-S2-T06 (`design_critique`), T08 (`b3c4ec15` mutation check). Left: T05, T07 | P14-S2-T05, T06, T07, T08 (case, writing, estimation, critique, flashcard families, mutation check) | `practice/` | RQ-135 | none | P2 |
| RQ-137 | PARTIAL 1/6. On main: P14-S2-T11 (`8972bd65`, `3caf7403` Daily Drill). S2-T10 only partly (`practice_selector.py`; the `PRACTICE_ADAPTIVE` switch was not confirmed). Left: T09, T12, T17, T18 | P14-S2-T09, T10, T11, T12, T17, T18 (item stats, adaptive selection, drill modes, course link, analytics, XP rules) | `practice/`, frontend | RQ-136 | none | P2 |
| RQ-138 | NOT-STARTED | P14-S2-T13, T14, T15, T19, P08-S2-T25 (exam prep, interview prep, boss set, Practice Studio, tools) | `practice/`, frontend | RQ-137 | none | P2 |
| RQ-139 | PARTIAL 2/5. On main (PR 305): P15-S2-T04 (`f5d3072c`, `cf164700`), T06 (`4da1b997`). Left: P15 T9, S2-T01, T02 | P15 T9, P15-S2-T01, T02, T04, T06 (slice-1 leftover, ingestion jobs, duplicates, sources panel, public library check) | `knowledge/` | none | none | P2 |
| RQ-140 | PARTIAL 3/5. On main: P15-S2-T05 (`deb042c7`), P16-S2-T01 (`512daf30`), P16-S2-T03 (`5f4782c3`) (PR 301, 305). Left: P15-S2-T03 hybrid retrieval, P16 T8 | P15-S2-T03, T05, P16 T8, P16-S2-T01, T03 (hybrid retrieval, KB manager screens, slice-1 leftover, `KnowledgeAsset`, asset quota) | `knowledge/`, `courses/services/quality_bar.py` | RQ-139 | none | P2 |
| RQ-141 | PARTIAL 1/4. On main: P16-S3-T06 (`5f4782c3` gate 3 overlap). Left: P16-S2-T02, S3-T04, T05 | P16-S2-T02, S3-T04, T05, T06 (asset drafting, claim-level grounding, faithfulness judge, overlap guard) | `knowledge/`, `ai/` | RQ-140 | none | P2 |
| RQ-142 | NOT-STARTED | P16-S4-T07, T08, T09, T11, T12, T13 (quality index badge, golden sets, freshness job, expert bonus, learner report, gate 6) | `knowledge/`, `courses/` | RQ-141 | none | P2 |
| RQ-143 | PARTIAL 1/4. On main: P07-S2-T09 (`e1465c13` missing i18n key CI test). Left: T07, T08, T10 | P07-S2-T07, T08, T09, T10 (landing section registry, `Landing.tsx` reads sections, i18n key CI check, link governance) | `core/`, frontend `Landing.tsx` | none | none | P2 |
| RQ-144 | NOT-STARTED. Not found on main: `ExplainerCanvas`, `StepDiagram`, Scene Studio API or page, `experience_report` (the `seed_pilot_scenes` command, PR 290, is a different task) | P17 T11, T12, T14, T15, T16, T17 (slice-1 leftovers) | `courses/services/scene_spec.py`, frontend | none | none | P2 |
| RQ-145 | PARTIAL 3/5. On main (PR 306): P17-S2-T01 (`f4aa53f2`), T02 (`0b263692`), T03 (`8b18e158`). Left: T04, T05 | P17-S2-T01 to T05 (blocks code_walkthrough, math_plot, data_story, what_if_slider, compare_split) | frontend blocks | RQ-028 | none | P2 |
| RQ-146 | NOT-STARTED | P17-S2-T06 to T10 (blocks timeline, hotspot_image, analogy_bridge, character_moment, sketchnote_summary) | frontend blocks | RQ-028 | none | P2 |
| RQ-147 | NOT-STARTED | P17-S2-T11, T13, T14, T15, T17, T18, T19, T21 (scene studio, side-by-side mode, meaning judge, Arabic generation, scenes, today path, beat events, registry keys) | `courses/`, frontend | RQ-144 | none | P2 |

### A8. Older pack, P3 admin and P4 shared

| Pkg | Status | Task ids | Main files | Depends | Blocked | Wave |
|---|---|---|---|---|---|---|
| RQ-148 | PARTIAL 1/4. On main (PR 311): P06-S2-T04 (`6fa0cacd` admin inbox). Left: T02, T05, T06 | P06-S2-T02, T04, T05, T06 (role builder, notifications channel, export controls, user directory) | `users/`, frontend admin | RQ-110 | none | P3 |
| RQ-149 | PARTIAL 1/6. On main: P06-S2-T08 (`3e620858` AdminModule registry). Left: T07, T14, T15, T16, T17 | P06-S2-T07, T08, T14, T15, T16, T17 (user actions, module registry, URL prefix, offboarding, audit UI, approval policies) | `users/`, `ops/`, frontend admin | RQ-148 | none | P3 |
| RQ-150 | NOT-STARTED | P06-S2-T18, T19 (header command palette, admin design components) | frontend admin | none | none | P3 |
| RQ-151 | NOT-STARTED | P07 slice-1 admin: P07-S2-T01, T02, T03, T04, T05, T06 (course tree editor, statuses, bulk actions, question bank, media library, versioning) | `courses/`, frontend admin | RQ-119, RQ-149 | none | P3 |
| RQ-152 | NOT-STARTED | P07-S2-T21, T22, T23, T30 (read models, dashboards, course analytics, metric dictionary) | `analytics/`, frontend | RQ-108 | none | P3 |
| RQ-153 | NOT-STARTED | P07-S2-T24, T25, T26, T27, T31 (segments builder, win-back segments and campaign flow, holdout, consent handling; mail text waits for OA-10, free part first) | `analytics/`, `mailops/` | RQ-152, RQ-023 | none | P3 |
| RQ-154 | NOT-STARTED | P07-S2-T15, T28, T29 (finance dashboards, report builder, five reports) | `analytics/`, `payments/` | RQ-152 | none | P3 |
| RQ-155 | NOT-STARTED | P08 T7, T8, T10 (slice-1 leftovers), P08-S2-T01, T02, T03 (docked chat, agent loop, read tools) | `admin_ai/`, `ai/` | RQ-039 | none | P3 |
| RQ-156 | NOT-STARTED | P08-S2-T04, T05, T06, T07, T08, T09 (draft tools, reversible and sensitive write tools) | `admin_ai/` | RQ-155 | none | P3 |
| RQ-157 | PARTIAL 2/5. On main (PR 314): P08-S2-T11 (`f2807b09` search-query log), T13 (`5d653f69` course health job); `93d616cf` adds the insights page. Left: T10, T12, T14 | P08-S2-T10, T11, T12, T13, T14 (trends list, search log, content calendar, course health, weekly trends) | `analytics/`, `ai/` | RQ-155 | none (T10 uses the owner-approved source list; start with an empty list) | P3 |
| RQ-158 | NOT-STARTED | P08-S2-T15 to T21 (agent duties model and six duties) | `admin_ai/` | RQ-155 | none | P3 |
| RQ-159 | PARTIAL 1/3. On main: P08-S2-T24 (`a36613e0` Arabic intent rules, 20 briefs). Left: T22, T23 | P08-S2-T22, T23, T24 (certificate designer, revoke and reissue, Arabic intent tests) | `certificates`, `admin_ai/` | RQ-155 | none | P3 |
| RQ-160 | NOT-STARTED | P09-S2-T05, T06, T07, T08 (link crawler, raw key detector, results to `TestRun`, Quality and Issues page; runner on staging in B) | `core/`, frontend admin | RQ-089 | none | P3 |
| RQ-161 | NOT-STARTED. `4d9085af` (programs and v2 scenarios admin pages) may overlap P10-S2-T04; not mapped, check before starting | P10 T5, P10-S2-T02, T04, T10, T11, T12, T13 (slice-1 leftover, diploma rule, admin program builder, spaced review, recipe, cohort leaderboard) | `programs/`, frontend | RQ-021, RQ-059 | none | P3 |
| RQ-162 | NOT-STARTED | P13C-S2-T01, T02, T03, T04, T06 (KPIs, pricing rules, bundles+programs screen, offers, credits) | `billing/`, frontend admin | RQ-105, RQ-152 | none | P3 |
| RQ-163 | NOT-STARTED | P13C-S2-T07, T08, T10, T11, T12 (segment actions, orgs screen, pricing simulator, rounding tests, per-feature kill switch) | `billing/`, frontend admin | RQ-162 | none | P3 |
| RQ-164 | PARTIAL 2/7. On main (PR 307): P13C T3 (`b4cc513e` public packages list and resolver), T4 (`99b871a2` audit rows for bundle price writes). Left: T15, T19, T20, T21, T22. Also on main but missing from this package: P13C T13 (`bf065a68` pricing history read and restore) | P13C T3, T4, T15, T19, T20, T21, T22 (slice-1 leftovers) | `billing/`, frontend admin | none | none | P3 |
| RQ-165 | NOT-STARTED | P13A T2 to T13 (slice-1 price book, ladders, seeds; numbers stay `pack proposal, owner to confirm` and draft) | `billing/price_book_v1.json`, `billing/` | none | none for build (merge of T7 file needs OA-18 sign-off, see B) | P3 |
| RQ-166 | NOT-STARTED | P13A-S2-T02, T03, T04, T05, T06, T07, T08 (referral, upgrade credit, win-back rows, launch promos draft, tier suggest, org seats, display currency) | `billing/`, `payments/` | RQ-105, RQ-165 | none | P3 |
| RQ-167 | NOT-STARTED | P16-S4-T10, T14, T15 (admin tabs, gate 8, gate 10 and enforce mode) | frontend admin, `quality_bar.py` | RQ-142, RQ-147 | none | P3 |
| RQ-168 | NOT-STARTED. Release steps are the Lead's and the owner's; code of the listed ids is mostly on main now (see Done and PARTIAL rows above) | Release steps for code already merged or flag off: deploy sheets, flag turn-on checks with evidence for P03 T1, T2, T5, T9, T20; P05 T7, T8, T9, T11, T12, T16; P06 T10; P07 T2, T7, T8, T10; P08 T2, T4, T5; P12 T9, T11; P13B T3, T4; P15 T3, T6, T8; P17 T1 to T7, T9, T10; P18 T4, T5, T8, T10; P10-S2-T01, T06, T15; P13B-S2-T01, T03 | `deploy/`, `docs/releases/` | merged first | none (items marked OA in B: P06 T10 OA-08, P18 T4 T5 T8 T10 OA-07, P07 T2 T7 T8 T10 payments stay off) | P1 |

---

## B. Blocked by the owner (build the free part first)

| Pkg | Status | Task ids | Main files | Depends | Blocked | Free part first | Wave |
|---|---|---|---|---|---|---|---|
| RQ-201 | NOT-STARTED | P26-A0-T3 (turn `ADMIN_MFA_REQUIRED` on) then P26-A2-T3, P26-A1-T4, T6, P26-A6-T1 high-risk set | `admin_ai/`, `users/` | RQ-005 (done), RQ-038 | OA-08 | Build approval flow and tests with the flag off in tests; flip waits | W3 |
| RQ-202 | NOT-STARTED | P26-A1-T7, T8, T9, T10, T11, P26-A3-T2 (simulation, program, import, promo, campaign tools, pricing helper) | `admin_ai/` | RQ-201, RQ-006, RQ-009, RQ-024 | OA-08 | Tool code and tests with flag off | W5 |
| RQ-203 | NOT-STARTED | P26-GATE (full gate run) | `docs/` | RQ-202 | OA-08, OA-05 | none | W5 |
| RQ-204 | NOT-STARTED | P20-A2-T4, T5 (service-account JSON adapter, add-mailbox UI) | `core/`, frontend | RQ-012 | OA-13 | Upload and storage code, fake-account tests | W1 |
| RQ-205 | NOT-STARTED | P20-A4-T1 to T5 (inbox: fetch, classify, grounded draft, UI, edit feedback) | `mailops/`, frontend `/admin/ops/inbox` | RQ-204, RQ-022 (done) | OA-14 | Everything with a fake fetch; real read waits | W5 |
| RQ-206 | NOT-STARTED | P20-A1-T9, P19-A5-T6 (communication timeline inbound, inbox link flag) | `analytics/`, `programs/` | RQ-205 | OA-14 | Outbound part | W5 |
| RQ-207 | NOT-STARTED | P20-A1-T11 (privacy page text and retention statement) | `docs/`, frontend `PrivacyPage` | RQ-001 | OA-16 | Draft in PR as draft | W1 |
| RQ-208 | NOT-STARTED | P24-A3-T5 (prospect invitation sequence with unsubscribe and consent text) | `mailops/`, `people/` | RQ-025 | OA-10, OA-25 | Sequence engine, text placeholders | W2 |
| RQ-209 | NOT-STARTED | P24-A4-T6 (promo stacking) | `payments/` | RQ-009 | OA-26 | Default no stacking is built | W3 |
| RQ-210 | NOT-STARTED | P24-A5-T5, P24-GATE (275 EGP sandbox buy; gate run) | `payments/`, `docs/` | RQ-010, RQ-025 | OA-15 for the sandbox gateway (default: test provider, report says so) | Run on test provider | W2 |
| RQ-211 | NOT-STARTED | P07-S2-T12, T17, P18-S2-A16 (Mastercard adapter, saved cards by tokens, `PAYMENTS_ENABLED`) | `payments/` | RQ-108 | OA-15 (live also hard stop 4) | `manual` + `sandbox_fake` adapters | P1 |
| RQ-212 | NOT-STARTED. Staging runbook and the `deploy.sh` staging guard are on main (PR 323, ADR-T1); the staging build, cutover and rollback rehearsal are not | P12-S2-T01, T02, T06 (staging build, Docker cutover, rollback rehearsal) | `deploy/`, `docs/runbooks/staging.md` | RQ-001 | OA-06 | Scripts and checklists | P1 |
| RQ-213 | NOT-STARTED | P09-S2-T03, T04, T16, P12-S2-T03, T07 (Playwright on staging, synthetic runner, ZAP, full checklist run, production smoke) | `e2e/`, `deploy/` | RQ-212, RQ-089 | OA-05, OA-06 | Specs written to run locally | P1 |
| RQ-214 | NOT-STARTED | P01-S2-T06, P05-S2-T25, P17-S2-T16, P11-S2-T03, T04, P18-S2-T41, P19-A13-T3, P21-A9-T2, P23-A8-T1 run (Playwright and snapshot suites) | `e2e/` | RQ-213 | OA-05, OA-06 | Specs | P2 |
| RQ-215 | NOT-STARTED | P18-S2-A01, A04, A05, A08 (master key, first credential, vault on, strict) | `deploy/` | RQ-093, RQ-097 | OA-07 | Deploy sheets | P1 |
| RQ-216 | NOT-STARTED | P18-S2-A03 (`ADMIN_MFA_REQUIRED=true` activation sheet), P06 T10 flag on | `deploy/` | RQ-094, RQ-097 | OA-08 | Sheet and break-glass test | P1 |
| RQ-217 | NOT-STARTED | P18-S2-A06, T33, T34, T35 (extra provider flag and adapters) | `ai/` | RQ-100 | OA-31 | none (adapters only on request) | P4 |
| RQ-218 | NOT-STARTED | P18-S2-A17 (Bedrock IAM role, last) | `deploy/` | RQ-215, A08 stable 7 days | OA-03, OA-31 | Sheet | P4 |
| RQ-219 | NOT-STARTED | P19-A9-T4, P10-S2-T03, P19-GATE-S5 Arabic part (Arabic certificate PDF) | `programs/`, `certificates` | RQ-082 | OA-20 | PDF without Arabic font | W5 |
| RQ-220 | NOT-STARTED | P22-A3-T2, P22-A5-T2 (escalation wording, golden 20 questions) | `ai_coach/`, tests | RQ-070 | OA-19, OA-23 | Default message, drafted questions | W4 |
| RQ-221 | NOT-STARTED | P25-A4-T4, T5, T7, P25-A8-T1, P25-GATE (convert pipeline, first 47 templates, progress job, test suite, gate) | `simulations/` | RQ-078, RQ-049 | OA-21 | Pipeline end to end on one template | W4 |
| RQ-222 | NOT-STARTED | P23-GATE (3 pilot lessons regenerated) | `courses/`, `docs/` | RQ-031, RQ-086 | OA-22 | none | W5 |
| RQ-223 | NOT-STARTED | AI-cost tasks that wait for a budget number: P19-A3 live runs, P23-A4-T2 calibration run, P25-A4 batch runs | `ai/` | RQ-056, RQ-030, RQ-221 | OA-24 | Code with stub models | W3 |
| RQ-224 | NOT-STARTED | P13A-S2-T01, P13A-S2-T09, P13B-S2-T10, T16, T17, P13C-S2-T05, T09, T13, T14 (student verification, edge cases, revoke on refund, grace days, verified email rule, student queue, experiments, subscriber notice, VAT) | `billing/` | RQ-166 | OA-18 | Everything with defaults off | P3 |
| RQ-225 | NOT-STARTED | P13A T7 price book merge sign-off, P13A T8 (launch seeds after sign-off) | `billing/price_book_v1.json` | RQ-165 | OA-18 | File with `pack proposal` labels | P3 |
| RQ-226 | NOT-STARTED | P14-S2-T01, T16, T21, P02-S2-T11 (isolated code runner, solution gallery, escape tests, server grading) | new container, `practice/` | RQ-137 | OA-31 | Escape-test harness | P4 |
| RQ-227 | NOT-STARTED | P17-S2-T12, T20, P05-S3-T19 (narration and Polly, dependency approvals one by one, workspace libraries) | frontend, `DEPENDENCIES.md` | RQ-146 | OA-31 | Captions-only part | P4 |
| RQ-228 | NOT-STARTED | ADR-T3 (Langfuse) | `docs/decisions/` | none | OA-31 | none | P4 |
| RQ-229 | NOT-STARTED | P12-S2-T05 final run and P18-S2-A01 style checks that need live read access | `deploy/` | RQ-215 | OA-28 | none | P1 |
| RQ-230 | Blocked by owner. Free part DONE on main: the script `deploy/release/email_worker_cutover_v1.sh` is built and tested (PR 334 `4ca2490`, `1cc93c3`; tagged in `release-20261211-11`). The run waits for the OA ids | Email worker cutover run: `deploy/release/email_worker_cutover_v1.sh` steps with `SES_PRODUCTION_READY=yes`, `START_DEFAULT_WORKER=yes`, then `EMAIL_UNSUBSCRIBE_LIVE` | `deploy/release/` | RQ-022 (done) | OA-01, OA-02, OA-09, OA-10, OA-11, OA-12 | Script is built and tested | P1 |
| RQ-231 | Blocked by owner. Free part DONE on main: command `seed_career_goals` (PR 320 `8736361`, goals unpublished). Publish waits for OA-17 | Careers goals publish (8 inactive goals) | admin data only | none | OA-17 | none | P3 |

---

## C. Counts and checks

- Section A packages: RQ-001 to RQ-168 = 168. Section B packages: RQ-201 to RQ-231 = 31. Total 199. RQ-002, 005, 006, 022, 034, 073, 102 are in "Done on main" and no longer in the section A tables (161 rows remain there).
- Status counts are in the table near the top. DONE 7, IN-PROGRESS 18, PARTIAL 48, NOT-STARTED 124 (95 in A, 29 in B), free part done 2.
- Tasks proven on main by this check that the plan still showed as N or O: 116 task ids (all packages, plus ids that are in no package). The phase split is in `docs/PROGRESS.md` and the per-row letters are in `docs/decisions/ALL-SLICES-PLAN.md`.
- Order inside section A: W1, W2, W3, W4, W5 of the next phases, then the older pack in owner order (P1 critical, P2 visible, P3 admin, P4 shared).
- Coverage: the packages are built from the N, O, F and M rows of the plan sections named above. A row is in a package only by id; ids written as ranges (`P17-S2-T01 to T05`, `P13A T2 to T13`, `P08-S2-T15 to T21`) cover every id in the range. Coverage was read by eye, not by script. Run a script before the first wave closes: list every non-live id of the plan and diff against the ids here.
- Known gaps: P13C-S2-T05 and T13 sit in B. P13C slice-1 T13 is in no package (it is on main, `bf065a68`). Rows with status X are intentionally absent. P18 full-plan numbers `P18-S2-T13` and `T16` are in RQ-004. P20-A7-T1 is in RQ-013 but already on main.
- Not checked: the `n/m` counts are file and commit evidence, not test runs. Whether tags `release-20261207-7` to `release-20261211-11` are deployed is not in the repo, so nothing here says "live".
- After this file: the Lead assigns migration numbers per package, keeps `docs/PROGRESS.md` as the one tracker, and updates this queue when a package merges (move to done, recompute counts).
