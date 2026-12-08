# NEXT PHASES AUDIT AND PLAN: ADR Education OS, P19 to P26

Date: 2026-12-08. Main: `dd11b52`. Branch: `eusam/docs-next-phases-audit`. Docs only. No test, build or server was run. Order: `docs/kiro-pack/next/00_SEND_FIRST_OWNER_ORDER.md` section 1.

This file is the index. The detail (code paths read, every task with done-condition, file ownership) is in three section files. They are not repeated here.

| Section file | Covers |
|---|---|
| [`next-audit/AUDIT-P19-P22.md`](next-audit/AUDIT-P19-P22.md) | P19 Programs Hub, P22 Masar in Programs |
| [`next-audit/AUDIT-P20-P24-ADR.md`](next-audit/AUDIT-P20-P24-ADR.md) | P20 Learner Ops and Email, P24 Admin control, ADR Education OS, the W1 first PRs |
| [`next-audit/AUDIT-P21-P23-P25-P26.md`](next-audit/AUDIT-P21-P23-P25-P26.md) | P21 Live Card Decks, P23 Card Richness, P25 Simulations v3, P26 Admin AI Copilot |

Every task of this file is a row in `docs/decisions/ALL-SLICES-PLAN.md` section 3A (285 counted rows, same ids; 3 more rows are shown as superseded and are not counted). Both percentages are in `docs/PROGRESS.md`.

---

## 1. Rulings (these decide conflicts between pack files)

1. **P20 and P24 own the import service and the mailbox. P19 consumes.** REF_07 has two statements. The P19 addendum lists `ImportBatch`, the Mailbox adapter, templates, automations and the Approval Center under P19. The P20 and P24 addenda list them under P20 and P24, and the order (hard rule 1) says one import service and one email system. Ruling: `people_import` (P24-A1), `GmailAccount` as the one mailbox model (P20-A2 with P24-A3), the outbox, templates, automations and the Approval Center (P20-A3, P20-A5) are built once, by P20 and P24. P19 adds a roster adapter (P19-A4-T3) and uses the outbox. P19 builds no `ImportBatch`, no mail table, no approval table. P26 wraps the same services as tools.
2. **One agent builds P20-A2 and P24-A3 together.** Both edit `core.GmailAccount`. Two agents would collide on one migration.
3. **The staging host waits for the owner.** Creating a server spends money outside the approved accounts (standing approval, hard stop 5), and `P12-SLICE1-PLAN.md` says not to invent a host. W1 delivers the no-spend part of ADR-T1: runbook, `deploy/staging.env.example`, a staging guard in `deploy.sh`, a separate database name, flags off. Provisioning stays P12-S2-T01 (status N).
4. **Owner inputs, not decisions the agents take:** legal text (privacy page statement, P20-A1-T11; Masar crisis and legal wording, P22-A3-T2), Google Workspace admin (service-account delegation, `gmail.modify` consent), Mastercard sandbox inputs (P07-S2-T12, needed for the 275 EGP sandbox buy and for any live payment).
5. **Approvals extend `ops.ApprovalRequest`.** No third approval table. New kinds: `email_send`, `email_batch`, `mailbox_cred`, `import_batch` (20-character limit on `kind`).
6. **Price points become guidance.** `PricingSettings.enforce_price_points` defaults to off. Orders already snapshot the price. Paid orders are never repriced.
7. **Defaults taken, owner may change:** the D1 to D9 defaults of the section file for P21 to P26 (see table in section 3).
8. **One block registry.** P23-A2-T1 builds it first. P21 live blocks, P25-A2-T7 and the P17 backlog register through it.
9. **P25-A0 is added.** The order says one v2 scenario is "published". It is a fixture file read from disk. Nothing can be migrated until scenarios live in the database. Largest hidden task of the four phases.
10. **Corrections to the order's wave table** (the order is not edited): (a) attendance model and QR check-in (P19-A8-T3) are in W2, because the pilot gate needs two QR sessions; (b) the P19 slice-1-plus-2 gate cannot pass at the end of W2, because reminders need P19-A5 (W3), so P19-A13-T2 runs after W3; (c) the P24 Import Service must expose a step interface (validate, preview, apply, undo) in W1, otherwise P19-A4-T3 slips to W3; (d) W3 for P26 ships the framework and tools whose service exists (`create_course`, `revise_course`, draft `create_bundle`, `report`); the other tools wait for P19, P20, P24, P25; (e) `ADMIN_MFA_REQUIRED` must be on, with staff enrolled, before any P26 high-risk tool runs. Round 2 turns (c) and (e) into tasks: P24-A1-T11 (adapter registry and step contract, in P24-A1 PR2, W1; P19-A4-T3 depends on it) and P26-A0-T1 to T3 (see ruling 14).
11. **P20-A2-T1 (email fix) merge rule.** The fix makes existing notification jobs send for real. It merges only with `PlatformSettings.email_automation_enabled` confirmed OFF on live, and the PR body records that check. Gmail sending also needs the token file on the server. Streak, digest and re-engagement mails have no unsubscribe, consent or send mode until W2 (P20-A3-T3 unsubscribe, P20-A5-T1 send modes), so they stay off until then.
12. **No staging migration on the production Postgres instance (ADR-T1 rule).** Until a staging host exists, constraint swaps and other non-additive migrations are tested only on a restored dump in a throwaway container. This is a done-condition of P19-A1-T1 and of ADR-T1.
13. **P19 constraint swaps are one migration.** All three unique-constraint swaps (enrollment, session, certificate) go in ONE migration inside P19-A1-T1, with a recorded backup id. The `ProgramSession.cohort` FK and its constraint are only in A1-T1. P19-A8-T1 adds mode, location and recording only. P19-A8-T6 (cohort filter in the learner sessions view) is folded into P19-A1-T4. P19-A9-T1 adds only the template FK. The down migration works only before the first cohort row exists; that is a hard-stop-1 check for the Lead before deploy.
14. **Step-up MFA is three tasks, in this order:** P26-A0-T1 staff TOTP enrolment, P26-A0-T2 replace the `step_up_ok` stub with the one shared `require_recent_mfa` helper, P26-A0-T3 turn `ADMIN_MFA_REQUIRED` on. They come before any P26 high-risk tool and before vault writes need step-up (P20-A2-T2 depends on T2). With the flag on and the stub in place, every vault write is refused, because the stub returns False when the flag is on. So the flag never goes on before T2 is live.
15. **No self-approval anywhere.** The requester of an approval or a copilot plan can never approve it. This applies to P20-A5 (`ops.ApprovalRequest`) and to P26 (D1 is changed to match). One case remains: the owner is the only superuser. Default taken, owner may change: the preferred fix is a second approver account (a deputy holding `ai_agent.approve`); until one exists, the sole owner releases a plan only with a second factor (step-up TOTP plus a one-time confirmation code to the second verified contact) after a cooling delay of 30 minutes, and the release is audited as the sole-owner path.
16. **Duplicate rows (13 removed from the denominator).** One piece of work has one row. The list is in `ALL-SLICES-PLAN.md` section 3A. 892 became 891 (892 - 13 + 12 new rows).

---

## 2. Findings that change the plan (found in code, not in status docs)

| # | Finding | Where | Effect |
|---|---|---|---|
| 1 | The notification email path is broken in code. `send_email_with_retry` passes `html=`; `send_email` takes `html_body`. Every call fails and returns False. | `services/notification_service.py:44-49`, `services/email_service.py:165` | P20-A2-T1 is a tiny first PR. Check live `EmailLog` before claiming mail works. It merges only with `PlatformSettings.email_automation_enabled` confirmed OFF on live (recorded in the PR), because the fix makes the notification jobs send. Gmail sending also needs the token file on the server. Streak, digest and re-engagement mails have no unsubscribe, consent or send mode until W2, so they stay off until then (ruling 11). |
| 2 | No mail goes through `core.GmailAccount` today. It holds a file path and counters, no secret. | `core/models.py:18` | Secrets need `secret_box` (exists). |
| 3 | Step-up MFA does nothing while `ADMIN_MFA_REQUIRED` is false. `step_up_ok()` in `views_ai_control.py` is a stub. | `users/staff_mfa.py:221` | Mailbox credential endpoints pass `force=True`. P26 needs one shared check and the flag on. With the flag on and the stub in place, `step_up_ok()` returns False always and every vault write is refused. Tasks P26-A0-T1 to T3 (enrol, replace stub, flag on), in that order (ruling 14). |
| 4 | Price floor is enforced in `pricing.py`, `Course.clean`, two serializers and `apply_discount` (promo floor). | `payments/pricing.py:211` | One switch must govern all of them, or 275 EGP still sells at 200 EGP with a code. |
| 5 | `ProgramEnrollment`, `ProgramSession`, `ProgramCertificate` have uniqueness constraints that block cohorts. | `programs/models.py` | Three non-additive constraint swaps. Back up, test on a copy of production data, up/down/up. |
| 6 | `ProgramSessionsView` returns join links to any enrolled learner. | `programs/views.py` | Cross-cohort leak once sessions carry a cohort. Fix ships with P19-A1-T4 (P19-A8-T6). |
| 7 | The Masar roles Guide, Tutor, Coach do not exist. `ai.masar.role` is seeded and read nowhere. | `billing/seed_registry.py` | P22-A2 builds them. |
| 8 | `TutorHelpView` and `SubmissionEvaluationView` trust client input (card text, rubric). | `ai_coach/views.py` | Never reused for programs. |
| 9 | The admin chat has one intent per message, no tool loop. `create_course` and `create_bundle` are preview-only names. | `admin_ai/views.py:69,163` | P26 promotes those names. No `create_course_draft`. |
| 10 | `AgentPlan.advance()` refuses approval by the plan's creator. | `admin_ai/models.py` | Keep the refusal. D1 is changed: no self-approval anywhere; a lone owner uses a second approver, or a second factor plus a cooling delay (ruling 15). |
| 11 | No real-time layer: no Channels, ASGI stub only. | `config/asgi.py`, `pyproject.toml` | New service, nginx and systemd. Also needed by P25-A3-T3. |
| 12 | `Card.course` is a required FK. | `courses/models.py:623` | Deck cards need a hidden container course (D8). |
| 13 | P17 is mostly not live (`EXPERIENCE_ENGINE_ENABLED` off, 7 of 14 blocks). | `services/scene_spec.py` | P21 and P23 build on a moving base. Release notes state the P17 flag state. |
| 14 | `django-anymail[brevo]` is installed. | `pyproject.toml` | Use it for SES only. Do not enable Brevo. |
| 15 | `ALL-SLICES-PLAN.md` marks P10-S2-T01, T06, T15 as N; code is on main. | plan file | Fixed in round 2: the three rows are MND (merged in PR 300, not in tag -6). P10 is 19 rows: 5 live, 3 MND, 11 not started. |
| 16 | Pack text on feature state is wrong in places (`PROGRAMS_ENABLED`, program price, Masar roles). | `AUDIT-P19-P22.md` section 0 | Re-check live env before the programs pilot. |

---

## 3. Open owner decisions

Defaults are taken so work does not stop. "Blocks" says which task waits if the owner does not answer.

| # | Decision or input | Default taken (owner may change) | Blocks | Kind |
|---|---|---|---|---|
| O1 | Staging host (spend) | Docs, guard and env example only; no server | ADR-T1 provisioning, P12-S2-T01, safe migration tests | Spend |
| O2 | Privacy statement for live tracking (heartbeat) | State the existing 400-day retention only | P20-A1-T11, live-tracking flag on | Legal text |
| O3 | Masar crisis and legal wording; escalation categories | Fixed neutral message plus staff notice; wording left to owner | P22-A3-T2 | Legal text |
| O4 | Google Workspace admin: service-account delegation; `gmail.modify` re-consent | Send-only scope in W1; read in W5 | P20-A2-T4, P20-A4-T1 | Owner access |
| O5 | Mastercard sandbox inputs (P07-S2-T12) | Run the 275 EGP buy on the test provider and say so | P24-A5-T5 gate, any live payment | Hard stop |
| O6 | Arabic certificate font and shaping (P10-S2-T03) | None | P19-A9-T4 | Owner input |
| O7 | Upload limits and private storage for submissions | 10 MB, type allow-list, private storage | P19-A7-T2 | Owner or coordinator |
| O8 | Promo stacking | No stacking; field value "no stacking" only | P24-A4-T6 (W3) | Owner |
| O9 | Import row cap per batch | 2000 | P24-A1 | Default |
| O10 | `.xls` import | No; .xlsx, .csv and paste only | none | Default |
| O11 | D1: who approves a copilot plan | No self-approval anywhere: the requester never approves their own plan (AI-proposed or human). Preferred: a second approver account with `ai_agent.approve`. If the owner is the only superuser: second factor (step-up TOTP plus a one-time code to the second verified contact) and a 30-minute cooling delay, audited as the sole-owner path. Default taken, owner may change | P26-A2-T3 | Default |
| O12 | D2: where v3 definitions live | Extend `SimulationVersion` with nullable fields | P25-A0-T1 | Default |
| O13 | D3: real-time transport | Django Channels with `channels-redis`; SSE or 2 s poll fallback | P21-A5-T1 | Default |
| O14 | D4: PDF handout library | `reportlab` (installed) | P21-A7-T3 | Default |
| O15 | D5: the three P23 pilot lessons | One cloud or software, one marketing, one sales course from the five most-enrolled | P23-GATE | Owner names courses |
| O16 | D6: playtest run count | 200 seeds in CI, 1,000 before publish | P25-A5-T3 | Default |
| O17 | D7: denominator of the 30% migration gate | 156 guided templates; first 47. The 9 dynamic journeys are separate | P25-A4-T5 | Default |
| O18 | D8: container course for deck cards | `Course.is_internal` | P21-A1-T1 | Default |
| O19 | D9: Mesa, SimPy, `inkjs`, numpy | In-house first; ADR and licence check before any dependency | P25-A1 | Default |
| O20 | Named human reviewer and time per migrated simulation | None named | P25-A4-T4, T5 | Owner input |
| O21 | `ADMIN_MFA_REQUIRED` on, all staff enrolled | Owner enrols first (lockout risk). Order: P26-A0-T1 enrol, P26-A0-T2 replace stub, P26-A0-T3 flag on. Never flag on before T2 is live | P26-A0-T3, then P26-A2-T3, A1-T4, T6 | Owner action |
| O22 | 20 golden questions for Masar | Coordinator drafts, owner approves | P22-A5-T2 | Owner input |
| O23 | AI budgets in P18 for deck builder, richness judge, migration, copilot | Set before W3; no spend outside existing accounts | W3 AI tasks | Spend |
| O24 | Egyptian PDPL legal review for marketing mail | Marketing sends held until `ConsentRecord` and unsubscribe exist | P20-A3, P24-A3-T5 | Legal |
| O25 | Live value of `PROGRAMS_ENABLED` and `PlatformSettings.email_automation_enabled` | Read live before the pilot. `email_automation_enabled` must be confirmed OFF on live before the P20-A2-T1 PR merges, and recorded in that PR | P20-A2-T1 merge, P19 pilot, P20 | Check |

---

## 4. Waves and critical path

| Wave | Packages | Notes |
|---|---|---|
| W1 | P24-A1/A2 (with the A1-T11 adapter registry in PR2) · P24-A4/A5 · P20-A1 · P26-A0 (step-up MFA, three tasks, before any vault write needs step-up) · P20-A2 + P24-A3 · ADR-T1 | Ten tasks already in progress (see plan section 3A). Coordinator lands P20-A7-T1 (nav skeleton) first. |
| W2 | P20-A3/A5 · P19-A1/A4/A8 · P23-A1/A2/A4 · P25-A0 and A1 (three kinds) | P25-A0 added to W2. |
| W3 | P26-A1/A2 · P21-A1/A2/A4/A7 · P25-A2/A5 · P20-A6 | P26 ships only tools whose service exists. |
| W4 | P25-A3/A4/A7 · P21-A3/A5 · P22 · P19-A2 instructor/A3/A6/A7 | P21-A5 real-time before P25-A3-T3. |
| W5 | P20-A4 · P19-A4-T6/A9-A11 · P23-A3/A6/A7 · P26 high-risk · ADR-T2 | Needs MFA flag on. |

Critical path: P26-A0-T1 (enrol), P26-A0-T2 (replace stub), P26-A0-T3 (`ADMIN_MFA_REQUIRED` on), then P26 high-risk. P24-A1-T11 (adapter registry), then P19-A4-T3. P24-A1 step interface (W1), then P19-A4-T3 (W2). P20-A3-T1 outbox (W2), then P19-A5, P20-A6-T4, P26-A1-T11. P23-A2-T1 registry (W2), then P21-A3 (W4). P21-A5 real-time (W4), then P25-A3-T3. P25-A0 (W2), then P25-A4 migration (W4).

Effort (midpoint of the audit scale S 0.5, M 1.5, L 4 person-days; a planning number, not a promise): P19 about 134, P20 about 105, P21 about 65, P22 about 29, P23 about 55, P24 about 67, P25 about 122, P26 about 69, ADR about 5 (round 2 added about 18 and removed about 1.5 for the 12 new and 3 superseded rows; rounded per phase). Total about 650 person-days over 285 tasks.

---

## 5. Section per order file

Sizes are S/M/L counts. Wave tags are in the plan rows.

### 5.1 ADR Education OS (4 tasks: M 3, S 1) , detail: `AUDIT-P20-P24-ADR.md` section 4
- Reuse on main: `deploy.sh` host guard (`DEPLOY_EXPECTED_HOST`), `docker-compose.yml`, `backend/Dockerfile`, `.github/workflows/ci.yml`, `deploy/backup_restore_drill.sh`, `AIUsageLog`.
- Migrations: none.
- Conflicts: order says "create staging"; P12 says do not invent a host; ruling 3. The ADR says P19 consumes P20; REF_07 P19 addendum says otherwise; ruling 1. `.github/workflows/*` cannot be uploaded by helpers (no workflow permission), so ADR-T2 is a local commit for the owner or Lead.
- Rule added in round 2: no staging migration on the production Postgres instance. Until a staging host exists, constraint swaps are tested only on a restored dump in a throwaway container (done-condition of ADR-T1 and P19-A1-T1).
- Tasks: ADR-T1 staging (W1, in progress), ADR-T2 licence scan and SBOM (W5), ADR-T3 optional Langfuse, ADR-T4 Valkey note. Outbox is P20-A3-T1.

### 5.2 P19 Programs Hub (69 counted tasks; sizes below are the original 66 and not recomputed: S 15, M 34, L 17. Round 2: A6-T6 and A8-T6 superseded, five gate rows S3 to S7 added) , detail: `AUDIT-P19-P22.md` sections 0 to 5
- Reuse on main: `programs` models (`Program`, `ProgramItem`, `ProgramEnrollment`, `ProgramItemProgress`, `ProgramSession`, `ProgramCertificate`), staff API with `AdminAuditLog`, P06 `permission_classes`, `ProgramEnrollView`, `ProgramSessionsView`, certificate issue and verify, `payments` promo and orders, `qrcode`, `reportlab`, `openpyxl`, `django-rq`, `LessonFlow` and guided path (P17), `AIUsageLog`, `practice_graders`.
- Additive migrations: `programs` 0006 to 0013 (cohorts, materials, versions, attendance and surveys, assignments, sponsors, certificate FKs, cost and pipeline, Masar settings); `core` `AIUsageLog` scope and cost fields; `payments` state-only choice change for `item_type`. Numbers assigned by the coordinator.
- Conflicts and how avoided: three constraint swaps (finding 5 and ruling 13: all three in ONE migration in P19-A1-T1, with a recorded backup id, tested only on a restored dump in a throwaway container (ruling 12); conditional constraints, legacy rows keep `cohort IS NULL`; the down migration works only before the first cohort row exists, a hard-stop-1 check for the Lead); session leak fixed in P19-A1-T4 (A8-T6 folded in); one model per new module with one import line in `models.py`; no second `ImportBatch` or mail system (ruling 1); `LectureDeck` FK added after P21, no stand-in; `SubmissionEvaluationView` not reused; `ALLOWED_KEYS` edited only by P10-S2-T14 then P19-A6-T6 and P19-A7-T5; `seed_registry.py` and `MODULES` get one commented block per phase, merged in wave order.
- Tasks: A1 cohorts (5, W2), A2 materials (5, W3/W4), A3 AI builder (7, W4), A4 enrolment (7, W2, T6 W5), A5 comms (6, W3), A6 tracking (5 counted, W4; T6 superseded by P10-S2-T14), A7 grading (7, W4), A8 sessions (5 counted, W2; T6 folded into A1-T4), A9 certificates (5, W5), A10 cost (2, W5), A11 sponsors (3, W5), A12 flags and nav (4), A13 tests (3), gates: A13-T2 for slices 1 and 2, then P19-GATE-S3 to S7 (5, proposed; the P19 file gives a gate only for slices 1 and 2).

### 5.3 P20 Learner Ops and Email (41 counted tasks, with P20-GATE added; sizes of the original 40: S 5, M 16, L 19) , detail: `AUDIT-P20-P24-ADR.md` section 3
- Reuse on main: `secret_box`, `staff_mfa`, AI vault view pattern, `ops.ApprovalRequest`, `AdminAuditLog`, `AdminNotification`, `AdminUserTimelineView`, `LearningEvent`, `UserActivity`, `UserLearningStats`, `EmailLog`, `NotificationPreference`, `reminder_policy.can_send`, `notification_tasks.py`, django-rq, `SESEmailBackend`, KB retrieval, untrusted fence.
- Additive migrations: `core` (`GmailAccount` fields, `MailboxEvent`, `MailboxThread`), `analytics` (`LearnerDailyPresence`, `Segment`, `LearnerRisk`), new app `mailops` (templates, automations, outbox, campaigns, unsubscribe, inbound, drafts, FAQ), `ops` state-only kinds, additive columns on `EmailLog`, assessment items get visibility fields.
- Conflicts and how avoided: broken send kwarg fixed first (finding 1); one send path through `send_via_outbox()`, old `scheduled_*` jobs stay as thin callers (extend, never delete); `reminder_policy.can_send` reused as the cap; no new `LearningEvent` verbs, presence in Redis plus a daily row; Learner 360 in a new `AdminLearner360.tsx`; segments built once in `services/segments.py`; inbound mail is untrusted, AI draft has no tools, forbidden categories enforced in code; mail inbox at `/admin/ops/inbox`, not on the notification inbox page.
- Tasks: A1 tracking (11, W1 to W3), A2 mailboxes (7, W1/W2), A3 templates and automations (8, W2/W3), A4 inbox (5, W5), A5 approvals (3, W2; no self-approval), A6 assessments (5, W3), A7 nav (1, W1), P20-GATE (1, five items from the P20 file). P20-A2-T1 merges only with `email_automation_enabled` confirmed OFF on live (ruling 11).

### 5.4 P21 Live Card Decks (30 counted tasks, with P21-GATE added; sizes of the original 29: S 6, M 13, L 10) , detail: `AUDIT-P21-P23-P25-P26.md` section 1
- Reuse on main: `Card`, `CardExperience`, `scene_spec`, `card_public`, `card_grammar`, `ExperienceCard`, `ProgramSession`, `XPRule`, Redis and rq, `qrcode`, `reportlab`, `framer-motion`, `feature_registry.py`.
- Additive migrations: new app `decks` (0001 deck and deck cards, 0002 live session, participant, response); `courses` `Course.is_internal`; feature keys through P13B. Deck settings as a 1:1 model in `decks`, not in `programs`.
- Conflicts and how avoided: one card engine (`DeckCard` points to `Card`); live keys in the server-only part of the beat, stripped for audience payloads, leak test; block names only through the P23 registry; hidden container course (D8) excluded from catalogue, search, sitemap, entitlements, bundles; XP only through `XPRule`; one schedule record (`ProgramSession`); no slides or PPTX, PDF handout with `reportlab`; Channels is a new ASGI service next to gunicorn, memory test before W4 deploy.
- Tasks: A1 decks (4, W3), A2 grammar (2, W3), A3 live blocks (3, W4), A4 views (4, W3/W4), A5 real-time (6, W4), A6 points and tracking (2), A7 AI builder (3, W3/W4), A8 admin (3), A9 tests (2), P21-GATE (1, four items from the P21 file).

### 5.5 P22 Masar in Programs (18 tasks: S 3, M 13, L 2) , detail: `AUDIT-P19-P22.md` section 2
- Reuse on main: `CoachChatView` (server history, entitlement with refund, AI budget), `masar_personalization_service`, `entitlements.consume`, `ai_workspace` answer-key stripping, `MasarCompanion`, KB retrieval (P15).
- Additive migrations: `programs` `MasarProgramSettings` (one row per cohort). Context is read-only, no table. Keys `masar.programs`, `masar.staff_assistant`.
- Conflicts and how avoided: roles built server-side, client cannot pick (finding 7); one thread `masar-chat`, context injected per call; tutor solution blocked by a deterministic release-state check, not by prompt alone; coach proposes into the Approval Center, never sends mail; staff assistant is members-only and drafts only, outside `AdminAIChatView` (P26 owns it); one cap counter (`entitlements.consume`); allow-list context with canary-string tests.
- Tasks: A1 context (2), A2 roles (4), A3 rules (3), A4 admin control (4), A5 tests and gate (5), all W4.

### 5.6 P23 Card Richness (19 tasks: S 1, M 7, L 11) , detail: `AUDIT-P21-P23-P25-P26.md` section 2
- Reuse on main: `card_grammar` (12 rules), `scene_spec` (7 blocks), `scene_parity`, `quality_bar` (gates 1, 3, 4, 5, 7, 9 live), TermBase, `kb_retrieval`, generators, installed libraries `framer-motion`, `@xyflow/react`, `recharts`, `@dnd-kit/*`.
- Additive migrations: `courses` `CardExperience.pattern`, `richness` (JSON), `richness_score`, `is_exemplar`; `Course.visual_style`, `Course.domain_pack`. Patterns stay as code and YAML, no table.
- Conflicts and how avoided: one registry first (P23-A2-T1); gate 11 added with the import-time assert updated in the same PR, warn mode, not in `REQUIRED_GATES` until exemplars calibrate; old cards without `CardExperience` are reported, not blocked; AI judge routed through AI Control, no model id in code; every new library gets a `DEPENDENCIES.md` row with licence; AGPL tools are never bundled; KaTeX, Shiki, rough.js and others are not installed, so "Shiki and Mafs" in P17 is not true today.
- Tasks: A1 patterns (2) and A5 classifier (1, W2), A2 elements (4, W2/W5), A4 gate (5, W2), A3 domain packs (1, W5), A6 exemplars (3, W5), A7 diagram style (1, W5), A8 tests (1), gate (1).

### 5.7 P24 Admin control (36 counted tasks: T10 superseded by P26-A1-T9, T11 and P24-GATE added; sizes of the original 35: S 4, M 25, L 6) , detail: `AUDIT-P20-P24-ADR.md` section 2
- Reuse on main: `GmailAccount.get_available_account()`, `secret_box`, `ops.ApprovalRequest` kind `export`, `PromoCode`, `promo_batch`, `AdminPromoCodes.tsx`, `PricingSettings`, `pricing.py`, `AdminPricing.tsx`, `billing/publish.py` pricing approval, `FeatureGrant`, `AdminUsersView`, `AgeConfirmPrompt.tsx`.
- Additive migrations: new app `people` (`ImportBatch`, `ImportRow`, `Contact`, `ConsentRecord`); user tags; `payments` (`PricingSettings.promo_field_visible`, `enforce_price_points`; `PromoCode` hidden, soft delete, scope, partner; `PromoVisibilityOverride`; `PriceChange`); `core` mailbox fields shared with P20-A2.
- Conflicts and how avoided: adapter registry so P19 only registers a roster adapter; invited accounts through one `create_invited_user()` (no signup serializer, 18+ on first login); undo spares users who logged in; raw file deleted, hash kept; `PROMO_ENGINE_V2` env flag kept beside the new display switch; promo codes soft-deleted (`PromoRedemption.promo` is PROTECT); old pricing tests run with the switch on, new tests with it off; whole-EGP rule kept; no second package price UI (P13C owns it); new dependencies (`openpyxl`, `phonenumbers`, `email-validator`) checked for the 7-day rule.
- Tasks: P24-GATE (1, five items from the order section 4). A1 import (10 counted, W1 to W3; T6 and T9 narrowed so cohort enrolment and the cohort Roster tab are only in P19-A4-T3 and P19-A4-T7; T11 adapter registry and step contract in PR2 of A1), A2 users bulk (5, W1), A3 pools and schedules (6, W1 to W3), A4 promo (6, W1 to W3), A5 free-form prices (8, W1 to W4). First PRs: P24-A1-T1..T3 and P24-A5-T1..T2 (in progress).

### 5.8 P25 Simulations v3 (39 tasks: S 2, M 11, L 26) , detail: `AUDIT-P21-P23-P25-P26.md` section 3
- Reuse on main: `simulations` v1 models, v2 engine (`core`, `events`, `actions`, `assessment`, `analysis/balance`, `analysis/expert`), `legacy_v1` adapter, `experience/*`, `ScenarioPresentation`, `features/simplay/*`, `SIM_ENGINE_V2_ENABLED` (on live), `SimulationCertificate`, `SimulationResult`.
- Additive migrations: `simulations` 0019 to 0022 (extend `SimulationVersion`, template link and `upgrade_state`, session pin, `SimulationRound`, `SimulationRun`, `SimulationRunMember`, teaching-note kind, `MigrationJob`). No v1 table is touched or dropped.
- Conflicts and how avoided: kinds register in a new `engine/kinds` registry (today empty) with `stocks_flows` first; numbers only from the seeded kind model, narrative slots schema-validated, test that changing LLM text never changes state hash; SimPy only if a 1,000-tick benchmark fails, Mesa and numpy only after an ADR; P04-S2-T01..T05 and T15 are the same work (build once under P25 ids); studio extends P05-S2-T13..T16; legacy adapter drops scoring and KPIs, so a richer extractor sits on top; certificates and results are never rewritten; real-time modes wait for P21-A5-T3 (async first).
- Inventory: 156 guided templates plus 9 dynamic journeys are defined in seed commands. Seed counts are not database counts. `simulation_inventory` (P25-A4-T1) replaces the guess before any batch. First 30% is 47 of 156 (Marketing 12, Business strategy 15, Data analysis 15, first 5 Cybersecurity).
- Tasks: A0 scenario store (3, W2), A1 kinds (10, W2/W4), A2 experience (7, W3/W4), A5 playtest (4, W3/W4), A6 studio (2, W4), A3 modes (3, W4), A4 migration (7, W4), A7 exemplars (1), A8 tests (1), gate (1).

### 5.9 P26 Admin AI Copilot (29 counted tasks, with P26-A0-T1 to T3 (step-up MFA) added; sizes of the original 26: S 4, M 10, L 12) , detail: `AUDIT-P21-P23-P25-P26.md` section 4
- Reuse on main: `AdminAIChatView`, `operator_policy` (8 read-only actions), `ToolRegistry`, `AgentPlan`, `AgentToolCall`, `agent_plans.py`, `ai_budget`, `ai_agent.*` permissions, `staff_mfa`, `AdminAuditLog`, untrusted fence, `django-rq`, course pipeline and `quality_bar`.
- Additive migrations: `admin_ai` 0014 (plan and tool-call fields) and 0015 (`AgentRecipe`, `CopilotToolPolicy`, `AdminChatMessage`).
- Conflicts and how avoided: registry becomes the single source of the allow-list, fail-closed tests kept; existing names promoted in place; DB plan store only for write tools, cache path retired; D1 for the two-person rule; one shared step-up helper replaces the stub; tools are thin wrappers over services owned by other phases (no direct row creation, promo through the P07 service); `publish` is the one shared function and the copilot stops on a non-pass even in warn mode; forbidden tools absent from the registry with a test; models through `AITaskRoute`, no model id in code; React `/admin/ai` is a new page, the legacy template stays until it is live.
- Tasks: A0 step-up MFA (3, W1: enrol, replace stub, flag on; before any high-risk tool and before vault writes need step-up). No self-approval anywhere (D1 changed, ruling 15). A1 tools (11, W3 to W5), A2 plans, approval, undo (6, W3), A3 quality (2), A4 reads and memory (3), A5 React page (2), A6 security tests (1), gate (1).

---

## 6. Migration numbering and shared files

- Heads on main: `programs` 0005, `core` 0006, `notifications` 0002, `analytics` 0002, `users` 0014, `payments` 0014, `admin_ai` 0013, `ops` 0002, `simulations` 0018, `courses` before 0126, `knowledge` before 0013. Open PRs were not read, so numbers may already be taken. Workers never guess; the coordinator numbers each migration. Every migration gets an up, down, up test.
- Shared files with one serial owner (the coordinator sequences them): `courses/models.py`, `simulations/models.py`, `admin_ai/models.py`, `programs/models.py`, `scene_spec.py`, `quality_bar.py`, `feature_registry.py`, `permission_catalogue.py`, `billing/seed_registry.py`, `admin_ai/flags.py`, `frontend/src/App.tsx`, `navConfig.ts`, `i18n/en.json` and `ar.json`, `frontend/package.json`, `deploy/nginx-eusam.conf`, `ALL-SLICES-PLAN.md`, `PROGRESS.md`. Per-file owners are in section 5 and 8 of the three section files.
- Rule for models in `programs`: new models go in new modules (`models_cohort.py` and so on), one import line each.

## 7. Risks (top ones; full lists in the section files)

1. Constraint swaps on three live `programs` tables can duplicate or lose rows. One migration, a recorded backup id, tested only on a restored dump in a throwaway container, never on the production Postgres instance. The down migration works only before the first cohort row exists.
2. No staging host. Most W1 slices add migrations and run only in CI and on a restored dump.
3. Free-form price with the switch off has no floor, including for promo codes. Warning band and a confirm step below the old minimum; the switch is a setting, not an env flag.
4. Email looks sent but is not (finding 1). Bulk mail without warm-up, SPF, DKIM, DMARC, consent and unsubscribe can block the domain.
5. Secrets: service-account JSON and SMTP passwords. Vault pattern, `force=True` step-up, grep tests, fail closed if the box key is missing.
6. Lockout when `ADMIN_MFA_REQUIRED` is turned on before staff enrol, and refusal of every vault write if it is turned on before the `step_up_ok` stub is replaced (P26-A0-T1 to T3 in order).
7. Real-time service on a tight-memory host.
8. Building on P17, which is mostly not live.
9. Shared-file merge conflicts across five phases per wave.
10. AI spend from deck builder, judge, migration and copilot; budgets first.
11. Prompt injection through copilot reads and inbound mail; each read tool needs its own fence test.
12. P25 content volume: 47 reviewer approvals for the first 30%.

## 8. Not checked

- No test, build, migration or server was run. Open PRs and their migration numbers were not read (no network).
- Round 2: the duplicate search compared titles and done-conditions, not code. The P19 gates for slices 3 to 7, the sole-owner approval path (30-minute delay, second contact) and the three MFA task sizes are proposals written by the plan, not pack text. The statement that PR 300 is not in tag -6 comes from `git merge-base --is-ancestor`; the tag itself is not in the local clone. No test, build or server was run.
- The 276 original task rows were taken from the three section files without re-reading code. "Done when" text for P19, P20, P22 and P24 rows is written from titles and section rules because the audit gave none.
- Effort figures use the midpoints of the audit's S, M, L scale.
- Section files note their own unchecked items (`REF_01`, `REF_P13B`, `AdminUsersView` filters, the `Course` price fields, whether Redis is the cache backend, `Course.objects` catalogue queries, the phase content of each v1 simulation).
