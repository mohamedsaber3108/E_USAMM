# AUDIT P19 (Programs Hub) and P22 (Masar in Programs)

Base: branch `eusam/docs-next-phases-audit`, main `dd11b52`. Method: every claim below was read in code on this worktree. Status docs were not trusted. Items marked "not verified" were not checked.

Size scale: S = up to half a day, M = 1 to 2 days, L = 3 to 5 days. Waves are from section 2 of `docs/kiro-pack/next/00_SEND_FIRST_OWNER_ORDER.md`. A wave marked "proposed" is not in the order table; I placed it where the dependencies force it.

P22 has no numbered A-items in its file. I numbered its five sections: A1 context, A2 roles, A3 behaviour rules, A4 admin control, A5 tests and gate.

---

## 0. Where the pack text and the code disagree

| # | Pack says | Code on main says | Effect |
|---|---|---|---|
| 1 | P19 s2: "flag `PROGRAMS_ENABLED` is ON" | `backend/api/programs/flags.py` reads the setting or env var `PROGRAMS_ENABLED`. Empty means off. The live value cannot be read from code. | Check live env before the pilot. |
| 2 | ADR-P10-006: flag key `programs` in `admin_ai/flags.py` MODULES | `MODULES` has no `programs` key. `core/feature_registry.py` maps programs to the env var. | There is no per-slice kill switch yet. P19-A12-T2 adds keys. |
| 3 | P19 s2: programs have price and checkout | `Program` has no price. `ProgramEnrollView` returns 402 for paid. `payments.Order.ITEM_TYPE_CHOICES` is course, bundle, bundle_v2. `grant_entitlement` has no program branch. | Paid signup (A4) needs new order and grant code. |
| 4 | P19 A5: extend `core.GmailAccount` | It stores a credentials file path, a daily limit and a counter. No provider, no encrypted secret, no cohort, no schedule. `services/email_service.py` uses scope `gmail.send` only. | The adapter work is P20/P24, not P19. |
| 5 | P22: "existing Masar roles Guide / Tutor / Coach" | `ai.masar.role` is seeded in `billing/seed_registry.py` and read nowhere in code. `masar_personalization_service.py` only writes greetings and celebrations. `CoachSession.session_type` is career, learning, assessment or general. | The roles must be built in P22. They do not exist. |
| 6 | P22: Masar reads cohort content | `services/ai_context.py` has no program data. `CoachChatView` keeps one thread per user (title `masar-chat`). | P22-A1 builds the context. |
| 7 | P19 A9: QR to `/verify/<code>` exists | Program verify API is `/api/v1/programs/certificates/verify/<code>/` and returns name, program and date only. The front-end route path was not checked. | A9 extends it. |
| 8 | `docs/decisions/ALL-SLICES-PLAN.md` marks P10-S2-T01, T06 and T15 as `N` | Capstone (`is_capstone`), `ProgramSession` and the combined certificate list are on main. | Plan status is stale. Fix when adding tasks. |
| 9 | P10-S2-T02 | `certificates.sim_verified_ok()` still returns False, so a program with `requires_sim_verified` never issues. | Open. Only matters if P19 programs use that rule. |
| 10 | Rule: "do not reintroduce Brevo" | `backend/pyproject.toml` has `django-anymail[brevo]`. `EMAIL_BACKEND` is the SES backend. | For A5, use anymail for SES only. Do not enable Brevo. |
| 11 | P19 A3 and A10: log tokens and USD per program | `core.AIUsageLog` has tokens, model, user, feature. No cost, no program or scope. | Additive fields needed (P19-A3-T6). |
| 12 | P19 A1: object-level RBAC through P06 | `core/permission_classes.HasPermission` is staff-only and "not wired to any view". The catalogue has no program, cohort or instructor codes. Program admin views use `IsAdminUser`. `setup_groups.py` has an `Instructor` group for course content. | Object scope is new code (P19-A1-T2). |

Libraries already in `backend/pyproject.toml`: `django-import-export`, `openpyxl`, `django-rq`, `qrcode`, `reportlab`, `boto3`, `django-anymail`, `cryptography`. Not present: `channels`, `ics`, WeasyPrint. `reportlab` in `certificate_service.py` draws with Helvetica, so Arabic needs a font and shaping decision (owner, see P10-S2-T03).

---

## 1. P19 audit, item by item

Ownership rule from REF_07: P19 owns Cohort, CohortMember, ProgramMaterial, ProgramVersion, Assignment, attendance, at-risk, Sponsor and proposals. P20 owns Mailbox, templates, automations, Approval Center and Learner 360. P24 owns the one People Import Service and `ImportBatch`. REF_07 and P19 s6 both list `ImportBatch` under P19, but REF_07 P24 says one Import Service. I follow P24: P19 only adds a roster adapter.

### P19-A1 Cohorts, roles, isolation (W2)

On main (reuse):
- `programs/models.py`: `Program`, `ProgramItem`, `ProgramEnrollment`, `ProgramItemProgress`, `ProgramSession`, `ProgramCertificate`.
- `programs/views_admin.py`: staff CRUD with `AdminAuditLog` rows (`api.core.audit.record`). Superuser-only publish.
- `core/permission_catalogue.py`, `permission_classes.py` (P06).
- `AdminAuditLog`, `AdminApprovals`.

Missing: `Cohort`, `CohortMember`, any cohort filter, `kind` values `initiative` and `live_course`.

Additive migrations (programs `0006`):
- `Program.kind` choices (max_length 16 fits `live_course`). Choice change only.
- New `Cohort`, `CohortMember` (unique cohort+user+role).
- `ProgramEnrollment.cohort` and `ProgramSession.cohort`, nullable FKs.
- Constraint swaps (these are NOT purely additive, see conflicts): `programs_enrollment_user_program_uniq` (user, program) blocks transfer between cohorts and a second run. `programs_session_order_uniq` (program, order) blocks per-cohort sessions. `programs_certificate_user_program_uniq` has the same problem for A9. Plan: replace with conditional constraints, one for `cohort IS NULL` (legacy) and one for (user, program, cohort). **Round 2: all three swaps (enrollment, session, certificate) go in ONE migration in P19-A1-T1, which also adds the nullable cohort FK on `ProgramEnrollment`, `ProgramSession` and `ProgramCertificate`.** Record the backup id before deploy. Test up, down, up only on a restored production dump in a throwaway container, never on the production Postgres instance (ADR-T1 rule). The down migration works only before the first cohort row exists; the Lead checks this as hard stop 1 before deploy. P19-A8-T1 adds mode, location and recording only; P19-A9-T1 adds only the template FK.

Conflicts and how to avoid them:
- `ProgramSessionsView` lists `program.sessions` for any enrolled learner. Once sessions carry a cohort, it must filter by the learner's cohort, or one cohort sees another's join links. Fix in the same PR. Round 2: P19-A8-T6 is folded into P19-A1-T4 and is no longer a separate row.
- `ProgramEnrollView` and `services.recompute` assume one enrollment per user and program. Keep a "default cohort" meaning `cohort IS NULL` so old rows and tests stay valid.
- `FlagGatedView` returns 404 when the flag is off. Keep that for every new learner route.
- Object scope must not weaken `IsAdminUser`: Super Admin sees all; anyone else sees only cohorts where a `CohortMember` row exists.

Tasks:

| Id | Task | Size | Wave | Depends on |
|---|---|---|---|---|
| P19-A1-T1 | `Cohort`, `CohortMember` models, kind choices, nullable FKs, constraint swap, migration with down path | M | W2 | main |
| P19-A1-T2 | Object-scope permission class and queryset helper; new catalogue codes `programs.cohort.*`; audit on every write | M | W2 | T1, P06 catalogue |
| P19-A1-T3 | Cohort admin API: create, edit, status moves, pause and resume (pause sets a flag that A5 automations read) | M | W2 | T1, T2 |
| P19-A1-T4 | Make `recompute`, enroll view and `MyProgramsView` cohort-aware; legacy = default cohort; regression tests | M | W2 | T1 |
| P19-A1-T5 | Admin front end: `/admin/programs/:id/cohorts/:cid` with 9 tab shells; later tasks fill tabs | M | W2 | T3 |

### P19-A2 Materials: instructor kit and learner path (W3, proposed; instructor view W4)

On main (reuse):
- `courses.Lesson`, `Card` with `experience`, `LessonProgress`.
- Front end `features/journey/` (`LessonFlow`, `ExploreMap`, `GuidedPathButton`, `ReturnToPath`), `pages/LearnPlayer.tsx`.
- `ProgramSession.materials` and `prework_links` (JSON link lists, `programs/sessions.py` validators).
- No `/teach/...` route, no `ProgramMaterial`, no `LectureDeck` (P21).

Additive migrations: `ProgramMaterial` (programs `0007`). FK to a P21 deck is added later, in a separate migration, after P21 merges. Until then `kind=lecture_deck` is rejected by the validator.

Conflicts:
- P21 owns `LectureDeck`. Do not create a stand-in model. Use a nullable FK added after P21 lands.
- `ProgramSession.materials` JSON stays for old links. New model is the source for new work. Do not migrate old data in this phase.
- Answer keys and instructor-only rows: serializers must be allow-lists, with tests that the learner payload never holds `instructor` or `internal` rows. Same rule as P02 ADR-P02-005.

Tasks:

| Id | Task | Size | Wave | Depends on |
|---|---|---|---|---|
| P19-A2-T1 | `ProgramMaterial` model, visibility (published, instructor_only, internal, scheduled), release rules, admin API | M | W3 | A1-T1 |
| P19-A2-T2 | Learner materials API with release logic and leak tests | M | W3 | T1 |
| P19-A2-T3 | Learner `/programs/:slug/learn` path on `LessonFlow` and the P17 guided path | L | W3 | T2, P17 |
| P19-A2-T4 | Instructor `/teach/:cohort` API and page (roster, today's deck, notes) | L | W4 | T1, A1-T2, P21 presenter |
| P19-A2-T5 | `lecture_deck` kind and FK after P21 merge | S | W4 | P21 A1 |

### P19-A3 AI Program Builder (W4, proposed)

On main (reuse): `services/course_generator.py`, `enhanced_course_generator.py`, `quality_assurance_service`, `parity_checker`, P14 templates (`practice`), P15/P16 knowledge app, `api/admin_ai/agent_plans.py` (draft-only plans), django-rq. The `AdminAIChatView`/AgentPlan pipeline is P26's.

Not on main: `ProgramVersion`, brief form, deck builder (P21), richness gate (P23).

Additive migrations: `ProgramVersion` (`0008`), nullable `ProgramItem.version` and `Cohort.version`; `core.AIUsageLog` fields (`scope_type`, `scope_id`, `cost_usd`), all nullable.

Conflicts:
- `views_admin._swap_items` deletes and recreates all items. It is refused when enrollments exist. Versioning must snapshot items instead, or running cohorts lose progress rows (`ProgramItemProgress` cascades from `ProgramItem`).
- `AIUsageLog` is written by P18/P08 code. Add fields only, keep `feature` unchanged. Do not rename.
- Price band: read P13A rules only. Do not write prices. Free-form pricing is P24.
- Generated content stays `draft`. Publish stays superuser-only as today.

Tasks:

| Id | Task | Size | Wave | Depends on |
|---|---|---|---|---|
| P19-A3-T1 | `ProgramVersion`, pinning, changelog, offer-to-running-cohort with approval | L | W4 | A1-T1 |
| P19-A3-T2 | Brief form and outline generation with citations (draft) | L | W4 | P15, P16, P18 routing |
| P19-A3-T3 | Per-session generation job (rq) with status endpoint: cards, instructor plan, deck, assignment, quiz, tips | L | W4 | T2, P21 A7, P23 A1 |
| P19-A3-T4 | Wire P16 Quality Bar and P23 richness gate; fix queue with reasons | M | W4 | T3, P23 A4 |
| P19-A3-T5 | Price band suggestion (read-only) | S | W4 | P13A |
| P19-A3-T6 | `AIUsageLog` scope and cost fields; log every generation per program | S | W4 | main |
| P19-A3-T7 | Builder wizard in the admin | L | W4 | T2 |

### P19-A4 Enrolment: paid, Excel roster, sponsor seats (W2)

On main (reuse): `ProgramEnrollView` (free only), `AdminApprovals`, `payments` (Order, promo engine, `references.py`), `openpyxl`, `django-import-export`, 18+ gate in auth pages.

Not on main: any program order, `grant_entitlement` branch for programs, seat pool (no org seat model in `billing/models.py`), waitlist, invitation by magic link for programs, import service (P24 W1).

Additive migrations: `SeatPool`, `Waitlist` (or a status on enrollment), `Cohort` price snapshot fields; `Order` choices change for `item_type` (state-only migration in `payments`, `max_length=10`, so `program` fits and `program_cohort` does not). Orders store the cohort id in `metadata`. Check `Order.metadata` exists (used by `bundle_v2`, yes).

Conflicts:
- Wave table lists P19 A4 in W2 but does not list the payment link (P10-S2-T05). Without it only free, application and Excel enrolment work in W2. Paid signup waits for P10-S2-T05 (needs P07 T10 and P13B-S2-T09, not verified). I add it as P19-A4-T2.
- `ImportBatch` and undo belong to P24. P19 supplies the "enrol into cohort" step and the 24 h undo hook (unenrol the batch). P24 must expose a step interface in W1 (see risks).
- Price: `payments/pricing.py` has course-only functions (`validate_course_base_price`, price points 200 to 450). Do not reuse them for programs. P24 adds free-form prices. A program or cohort price must go through the P24 rule and be snapshotted on the `Order` (the order already snapshots `amount`).
- Promo codes: reuse `payments/promo.py`. Do not copy.
- Invitations send mail. Until P20 A2/A3 and the Approval Center exist (W1/W2), invitations must be created as drafts.

Tasks:

| Id | Task | Size | Wave | Depends on |
|---|---|---|---|---|
| P19-A4-T1 | Cohort-aware signup: free instant, application to approval queue, invite-only check | M | W2 | A1-T4 |
| P19-A4-T2 | Paid cohort signup: order with `item_type=program`, grant on verified payment, refund hook, price snapshot | L | W2 | P10-S2-T05, P24 A5 |
| P19-A4-T3 | Roster adapter on the P24 Import Service: map, validate, preview, confirm, enrol, undo by batch. Cohort enrolment lives only here. Registered in the P24 adapter registry | M | W2 | P24-A1-T11, P24-A1-T5, A1-T1 |
| P19-A4-T4 | Invitation and first-login 18+ and privacy acceptance for invited users | M | W2 | T3, P20 outbox |
| P19-A4-T5 | Capacity, waitlist, withdrawal | M | W2 | A1-T4 |
| P19-A4-T6 | `SeatPool` for sponsors (codes or email domain), transfer between cohorts | L | W5 | A9-T2 (Sponsor), T5 |
| P19-A4-T7 | Public register button and Roster tab | M | W2 | T1, T3 |

### P19-A5 Communications (W3, proposed)

On main (reuse): `notifications.Notification`, `NotificationPreference` (per-user quiet hours), `EmailLog` (type, status; no template version, no cohort, no send mode), `core.GmailAccount`, `services/email_service.py`, SES backend, `admin_ai` inbox/`AdminInbox.tsx`, django-rq, `tasks/notification_tasks.py`.

Not on main: Mailbox adapter, templates, automations, Approval Center, outbox. All are P20 (W1/W2).

Additive migrations: only `Cohort.default_mailbox` (FK to the P20 Mailbox model) and cohort filter fields. No new mail tables in P19.

Conflicts:
- REF_07: P19 must not build a second email system. Every automation is a P20 definition with a cohort filter.
- `EmailLog.email_type` has no "engagement" value in this phase's wording (it has `promotional`, `reengagement`, `transactional`). P20 decides the mapping. P19 only labels templates.
- Quiet hours exist per user, not per cohort. Cohort quiet hours (Africa/Cairo) are a P20 setting that P19 selects.
- Never `auto` for money, disputes, sponsors: enforce in the template send-mode validator, with tests.
- Do not enable Brevo in anymail.

Tasks:

| Id | Task | Size | Wave | Depends on |
|---|---|---|---|---|
| P19-A5-T1 | `Cohort.default_mailbox` and program-level mailbox selection | S | W3 | P20 A2 |
| P19-A5-T2 | Program templates EN/AR with variables, registered in the P20 template registry | M | W3 | P20 A3 |
| P19-A5-T3 | 11 automations as P20 definitions with cohort filter, per-cohort toggle, stop on pause | L | W3 | P20 A3, A1-T3 |
| P19-A5-T4 | Send-mode rules: never auto for money, grade disputes, sponsors; approval center cohort filter | M | W3 | P20 A5 |
| P19-A5-T5 | `.ics` file for session emails | S | W3 | A8-T1; dependency ADR if `ics` is added |
| P19-A5-T6 | Inbox reading link (phase 2, own flag) | S | W5 | P20 A4 |

### P19-A6 Tracking and at-risk (W4; attendance data moved to W2)

On main (reuse): `ProgramItemProgress`, `ProgramEnrollment.progress_percentage`, `ai_coach.StudySession` and `UserLearningPattern` (study data), `gamification.DailyStreak`, `openpyxl`, `qrcode`, `recharts` in the front end.

Not on main: attendance, QR check-in, at-risk rules, cohort dashboard. P20 A1 (W1) owns presence and Learner 360.

Additive migrations: `Attendance` (cohort session, user, status, method, source), `AtRiskScore` (or computed, no table; decide in T4).

Conflicts:
- Proposed move: the attendance model and QR check-in go to W2 with A8 (task P19-A8-T3). The pilot gate needs "2 sessions with QR attendance" and A8 is W2. This is a change from the order table.
- `ProgramSession.join_url` is returned directly to learners. Online join tracking needs a redirect endpoint; the direct URL then stops being returned. This changes the API shape, so keep both for one release.
- `rules.ALLOWED_KEYS` rejects attendance keys on purpose. P10-S2-T14 owns relaxing it. P19-A6-T7 depends on that task. Do not add keys in two places.
- Sponsor reports: aggregate only. Use a minimum group size so one learner cannot be read from a small cohort.

Tasks:

| Id | Task | Size | Wave | Depends on |
|---|---|---|---|---|
| P19-A6-T1 | Learner state machine (invited to certified, withdrawn) as a read model over P20 Learner 360 | M | W4 | P20 A1, A1-T4 |
| P19-A6-T2 | Join-click tracking redirect for online sessions | S | W4 | A8-T1 |
| P19-A6-T3 | At-risk rules and coordinator tasks | M | W4 | T1, P20 A5 |
| P19-A6-T4 | Cohort dashboard API and page (funnel, heatmap, board, at-risk list, CSV/XLSX export) | L | W4 | T1, T3, A8-T3 |
| P19-A6-T5 | Cross-program owner overview and sponsor aggregate report | M | W5 | T4, A9-T2 |
| P19-A6-T6 | Superseded in round 2 by P10-S2-T14 (same completion-rule keys). Not counted | none | none | none |

### P19-A7 Assignments and grading (W4)

On main (reuse): `services/practice_graders.py` (P14), `ai_coach` `SubmissionEvaluationView` (see risk below), P02 grading tiers, `AIUsageLog`, P18 routing.

Not on main: Assignment, Submission, Rubric, grader queue. P20 A6 (W3) owns AI assessments and hidden keys.

Additive migrations: `Assignment`, `Submission`, `Rubric`, `Grade` (programs `0010` to `0011`), file storage settings for uploads.

Conflicts:
- `SubmissionEvaluationView` takes the rubric from the client and has no entitlement, cohort or ownership check. Do not reuse it. Build the grader on server-held rubrics.
- `ProgramSession` is the placement point. Deadlines are cohort-level, so the model needs a cohort FK, not only a session FK.
- P20 A6 owns visibility (`published`, `instructor_only`, `internal`, `scheduled`). Use the same field and enum. Do not copy.
- AI grading is a suggestion only. A human releases. Write a test that a grade cannot move to `released` without a staff action.
- Uploads: size cap, type allow-list, private storage. Not decided anywhere in the pack. Needs an owner or coordinator decision (see risks).

Tasks:

| Id | Task | Size | Wave | Depends on |
|---|---|---|---|---|
| P19-A7-T1 | `Assignment`, `Submission`, `Rubric`, `Grade` models, release and late rules | L | W4 | A1-T1, A8-T1 |
| P19-A7-T2 | Submission API (text, link, file, quiz, code via P14 runner), upload limits | M | W4 | T1 |
| P19-A7-T3 | Grader queue API and page, deterministic grading where possible | L | W4 | T1, A1-T2 |
| P19-A7-T4 | AI rubric suggestion with evidence quotes, never auto-release | M | W4 | T3, P20 A6, P18 |
| P19-A7-T5 | Pre/post assessment and final-exam gate (`completion_rules` key) | M | W4 | T1, P10-S2-T14 |
| P19-A7-T6 | Dispute queue and feedback mail through A5 | M | W4 | T3, A5-T3 |
| P19-A7-T7 | Integrity: per-learner variants, AI-use declaration; similarity check optional | S | W5 | T2 |

### P19-A8 Live sessions (W2)

On main (reuse): `ProgramSession` (title and description EN/AR, `starts_at`, `duration_minutes`, `join_url`, `prework_links`, `materials`, `is_published`), `programs/sessions.py` URL validators, `ProgramSessionAdmin` in Django admin only (`admin_sessions.py`), front end `components/ProgramSessions.tsx`. No staff API for sessions.

Additive migrations: `ProgramSession` gets cohort (A1), mode, `location`/`location_ar`, `recording_url`; instructors through `CohortMember`. `Attendance`, `SessionSurvey`, `SessionSurveyResponse`.

Conflicts:
- Session order constraint (see A1).
- Listing leak in `ProgramSessionsView` (see A1).
- Calendar `.ics` is sent by A5. A8 only exposes a download link.
- Zoom/Meet/Teams links stay pasted links (ADR-P10-005). No video server.

Tasks:

| Id | Task | Size | Wave | Depends on |
|---|---|---|---|---|
| P19-A8-T1 | Session fields: mode, location, recording only (round 2: the cohort FK and constraint swap are in A1-T1) | S | W2 | A1-T1 |
| P19-A8-T2 | Staff session API with cohort scope and audit, plus the Sessions tab | M | W2 | T1, A1-T2 |
| P19-A8-T3 | `Attendance` model, manual override, rotating signed QR check-in, rate limit | M | W2 | T1 |
| P19-A8-T4 | Post-session survey (3 questions and comment) | M | W2 | T1 |
| P19-A8-T5 | Instructor pre-session checklist | S | W2 | T2 |
| P19-A8-T6 | Superseded in round 2 by P19-A1-T4 (cohort filter in the learner sessions view). Not counted | none | none | none |

### P19-A9 Certificates, sponsors, verification (W5)

On main (reuse): `courses.CertificateTemplate`, `ProgramCertificate` (verification code, revoke), `programs/certificates.py` (`issue_if_earned`, idempotent), `CertificateVerifyView`, `Certificates.tsx`, `CertificateVerify.tsx`, `services/certificate_service.py` (reportlab, `qrcode`, Helvetica only).

Not on main: sponsor model, multiple templates per cohort, batch issue with approval, Arabic PDF for programs.

Additive migrations: `Sponsor`, `CohortSponsor`, nullable `ProgramCertificate.cohort` and `template`; unique constraint swap (see A1). `Program.certificate_template` stays as default.

Conflicts:
- `ProgramCertificate.program` is `PROTECT`. Keep. A cohort archive must not delete a program.
- A second certificate per user and program (new cohort) is blocked by today's constraint.
- PDF with Arabic needs an owner font decision and a shaping library (P10-S2-T03). Do not start T4 before that decision.
- The `sim_verified_ok` stub still denies. If any pilot program sets `requires_sim_verified`, no certificate issues.

Tasks:

| Id | Task | Size | Wave | Depends on |
|---|---|---|---|---|
| P19-A9-T1 | Template FK on `ProgramCertificate` (round 2: cohort FK and constraint swap are in A1-T1) | S | W5 | A1-T1 |
| P19-A9-T2 | `Sponsor` model, agreement status, logo only when `signed` | M | W5 | main |
| P19-A9-T3 | Issue rules (attendance, assignments, final exam), batch preview and approval, revoke with reason | L | W5 | A6-T6, A7-T5, P20 A5 |
| P19-A9-T4 | Arabic certificate PDF with sponsor logos | L | W5 | owner font decision, P10-S2-T03 |
| P19-A9-T5 | Public verify page: cohort, dates, issuer, sponsors; LinkedIn link | M | W5 | T1, T2 |

### P19-A10 Feedback loop and cost (W5)

On main: `AIUsageLog` (tokens only), `payments.Order`, `LedgerEntry`, `ai_coach.AIInsight`.

Additive migrations: `ProgramCostEntry` (manual instructor fee and venue), report tables or computed views.

Conflicts: cost fields on `AIUsageLog` are created in P19-A3-T6 (W4). A10 only reads them. Revenue and margin read `Order` and `LedgerEntry` with no writes.

Tasks:

| Id | Task | Size | Wave | Depends on |
|---|---|---|---|---|
| P19-A10-T1 | Survey summary by AI and suggestions into a draft `ProgramVersion` | M | W5 | A8-T4, A3-T1 |
| P19-A10-T2 | Manual cost entries and margin dashboard (AI, email volume, fees, venue, payments, sponsor income) | L | W5 | A3-T6, A9-T2 |

### P19-A11 Sponsors and proposals (W5)

On main: nothing. No CRM model. `AdminInbox` and `AdminApprovals` exist.

Additive migrations: `SponsorPipelineEvent`, `SponsorNote`, `SponsorTask`, `SponsorDocument`. Stage field on `Sponsor` (A9-T2).

Conflicts: no outbound send. Proposal export is a download only; the owner sends it. No scraping. Use the same `Sponsor` model as A9, so only one sponsor table exists.

Tasks:

| Id | Task | Size | Wave | Depends on |
|---|---|---|---|---|
| P19-A11-T1 | Pipeline stages, notes, tasks, documents | M | W5 | A9-T2 |
| P19-A11-T2 | AI proposal draft from program data (draft only) | M | W5 | T1, A10-T2 |
| P19-A11-T3 | Proposal export (document or PDF), owner downloads | S | W5 | T2 |

### P19-A12 Entitlements, flags, navigation (every slice)

On main: `billing/seed_registry.py` has `programs.diploma_discount` and `programs.training_access`. `admin_ai/flags.py` MODULES is the list of switchable modules ("a key not listed cannot be set"). `core/feature_registry.py` and `core/management/commands/audit_feature_wiring.py` check wiring. `admin/design/navConfig.ts` has one `programs` entry. `Navbar` and `useProgramsEnabled.ts` hide Programs when the API returns 404.

Conflicts:
- `seed_registry.py` and `MODULES` are edited by P19, P20, P21, P22, P24. Highest merge-conflict risk in this audit. Rule: each phase adds one commented block and the coordinator merges them in wave order.
- `audit_feature_wiring` has tests (`tests_audit_feature_wiring.py`). New keys that have no wired route fail it unless marked `optional`. Add each key in the same PR as its route.
- The eight P19 keys (`programs.cohorts`, `.live_sessions`, `.roster_import`, `.ai_builder`, `.comms_center`, `.inbox_reading`, `.sponsor_crm`, `.instructor_portal`) need an explicit value in every package (pack rule).

Tasks:

| Id | Task | Size | Wave | Depends on |
|---|---|---|---|---|
| P19-A12-T1 | Eight feature keys, package values, per-wave additions | S | W2, W3, W4, W5 | P13B |
| P19-A12-T2 | One kill-switch key per slice in `MODULES`, default off, switched on after the post-deploy check | S | W2 | main |
| P19-A12-T3 | Admin nav group, "My Programs", "Teaching" (nav tests exist: `navConfig.test.tsx`, `AdminNav.test.tsx`) | M | W2, W4 | A1-T5 |
| P19-A12-T4 | Release note per slice with "WHAT THE OWNER WILL SEE NOW" | S | each slice | slice merged |

### P19-A13 Tests and gates

On main: test files per module in `backend/api/programs/` (`tests_api.py`, `tests_views_admin.py`, `tests_sessions.py`, certificate tests). Playwright setup from P09. `rtl-guard.test.ts`, `i18n/parity.test.ts`.

Tasks:

| Id | Task | Size | Wave | Depends on |
|---|---|---|---|---|
| P19-A13-T1 | Isolation fixtures (two cohorts, every role) and a test per endpoint, written first | M | W2 | A1-T1 |
| P19-A13-T2 | Pilot gate script: 20-row import, invitations after approval, 2 QR sessions, guided path, reminders, dashboard | L | after W3 | A4, A5, A6, A8 |
| P19-A13-T3 | Playwright for seven roles | L | W4 | A1 to A8 |

Note on the slice 1+2 gate: "reminders fire" needs A5 (W3). The gate cannot pass at the end of W2.

---

## 2. P22 audit, item by item

On main: `api/ai_coach` (`CoachChatView` with one stored thread per user, `TutorHelpView`, `SubmissionEvaluationView`, `MasarSuggestionsView`), `ai_coach/nudge_generator.py` and `SmartNudge` (in-app), `services/masar_personalization_service.py` (greeting text only), `services/entitlements.py` (`enforce`, `consume`, `refund_usage`), seeded keys `ai.masar.messages_per_day` and `ai.masar.role`, `ai_workspace` (answer-key stripping from chat and hint prompts), front end `MasarCompanion`, `pages/AICoach.tsx`, `AdminInbox.tsx`.

Facts found in the code that affect P22:
- `CoachChatView` already does the right things to copy: server-held history, one entitlement call with refund on failure, per-user daily AI cap (`ai_budget.for_user`), course suggestions only (no auto enrol).
- `TutorHelpView` uses `card_content` and `context` sent by the client. A learner could paste anything. Do not use it for programs.
- `ai.masar.role` is an enum feature with default `guide`, read nowhere.
- No per-day Masar message cap per cohort exists. Only the global entitlement and the AI budget.
- The AdminInbox backend model was not verified. The "I don't know" inbox item (A3) needs that check.

### P22-A1 Context Masar may read (W4)

Additive migrations: none. Context is read-only.

Conflicts:
- Context needs P19 materials (A2), P21 released decks, P19 assignments (A7, rubric only) and the P20 timeline of sent messages. None exists at W4 start except as listed in the dependencies, so the builder must degrade: a missing source returns an empty block.
- One voice: do not add a second thread model. Keep `masar-chat`. Program context is injected on each call, not stored.
- Answer-key rule: the builder is an allow-list of fields. It never reads `answer`, `solution`, `model_answer` or instructor-only rows. Add a test that scans the context text for seeded canary strings.

| Id | Task | Size | Wave | Depends on |
|---|---|---|---|---|
| P22-A1-T1 | `program_context.py`: cohort-scoped, allow-list builder (schedule, released materials, due items, rubric, attendance, at-risk, sent automations) | M | W4 | A1-T4, A2-T2, A6, P20 timeline |
| P22-A1-T2 | Inject into `CoachChatView` only for an active enrollment and when `masar.programs` is on | M | W4 | T1 |

### P22-A2 Roles in programs (W4)

Conflicts:
- Roles do not exist (table 0, row 5). Build one router on the server that reads `ai.masar.role` and the cohort role settings. Do not let the client choose the role.
- Tutor "never gives the solution before release": a prompt alone is not enough. Add a deterministic output check against release state, plus canary tests.
- Coach does not send mail. It proposes into the P20 Approval Center or lets a P20 automation send. Reuse P20's outbox idempotency key so the same nudge is never sent twice.
- Staff assistant must be limited to people with a `CohortMember` row in that cohort, and drafts only. Put it in a staff-only view in `ai_coach` or `admin_ai`; do not widen `AdminAIChatView` (P26 owns it).

| Id | Task | Size | Wave | Depends on |
|---|---|---|---|---|
| P22-A2-T1 | Server role router (Guide, Tutor, Coach) using `ai.masar.role` and cohort settings | M | W4 | A1-T2 |
| P22-A2-T2 | Tutor hints: hint levels, release-state output check, replacement of client-supplied card text | L | W4 | T1, A7-T1 |
| P22-A2-T3 | Coach: study plan, absence recovery, messages to the Approval Center | M | W4 | T1, P20 A5 |
| P22-A2-T4 | Staff assistant: lecture results, at-risk list with reasons, follow-up drafts, next-lecture review cards | L | W4 | T1, A6-T3, P21 results |

### P22-A3 Behaviour rules (W4)

Conflicts: the KB retrieval from P15 must cite sources and never copy text (P15 rule). Escalation categories (payments, disputes, complaints, legal and privacy, crisis) are policy words. Needs a coordinator or owner list. Crisis handling text is first-time sensitive copy; default is to show a fixed message and notify staff, with the wording left to the owner.

| Id | Task | Size | Wave | Depends on |
|---|---|---|---|---|
| P22-A3-T1 | Grounded answers with citations; "I don't know" creates a staff inbox item | M | W4 | P15, AdminInbox backend check |
| P22-A3-T2 | Escalation classifier and fixed responses | M | W4 | owner wording |
| P22-A3-T3 | Log every Masar message to the learner timeline and `AIUsageLog` with cohort scope | S | W4 | P20 A1, A3-T6 |

### P22-A4 Admin control (W4)

Additive migration: `MasarProgramSettings` (one row per cohort, with program default): enabled, roles, strictness, proactive nudges, daily cap, staff assistant. Keys `masar.programs`, `masar.staff_assistant` go in `seed_registry.py` and `MODULES`.

Conflicts: `seed_registry.py` and `MODULES` are shared (A12). The cap uses `entitlements.consume` with the existing idempotency pattern. Do not add a second counter.

| Id | Task | Size | Wave | Depends on |
|---|---|---|---|---|
| P22-A4-T1 | `MasarProgramSettings` model and API with audit | M | W4 | A1-T1 |
| P22-A4-T2 | Enforce settings and daily cap in chat and staff views | M | W4 | T1, A2-T1 |
| P22-A4-T3 | Feature keys `masar.programs`, `masar.staff_assistant`, kill switch | S | W4 | P19-A12-T1 |
| P22-A4-T4 | Masar controls in the cohort Settings tab | M | W4 | A1-T5, T1 |

### P22-A5 Tests and gate (W4)

| Id | Task | Size | Wave | Depends on |
|---|---|---|---|---|
| P22-A5-T1 | Answer-key leak tests with canary strings in context, rubric, hints | M | W4 | A2-T2 |
| P22-A5-T2 | Golden set of 20 real-style questions with expected citations; needs the owner or coordinator to supply or approve the questions | M | W4 | A3-T1 |
| P22-A5-T3 | No-duplicate-nudge test with P20 automations | M | W4 | A2-T3 |
| P22-A5-T4 | Escalation and EN/AR tests | S | W4 | A3-T2 |
| P22-A5-T5 | Pilot gate run: 20 answered with citations and zero leaks, 5 follow-ups approved in the Approval Center | M | W4 | all above |

---

## 3. Migration numbering (coordinator assigns the final numbers)

| App | Latest on main | Planned additions |
|---|---|---|
| `programs` | `0005_programsession` | 0006 cohorts and constraint swaps (A1, A8), 0007 materials, 0008 versions, 0009 attendance and surveys, 0010 assignments, 0011 sponsors, certificate FKs, 0012 cost and pipeline, 0013 Masar settings |
| `core` | `0006_ai_kill_switches` | `AIUsageLog` scope and cost fields (P19-A3-T6). P20/P24 also add to `core` or `notifications`. |
| `payments` | `0014_payment_funnel_event` | state-only migration for `item_type` choices (A4-T2) |
| `notifications` | `0002_notification_arabic_fields` | P20 owns changes |
| `admin_ai` | `0013_coursehealthreport` | none for P19/P22 |
| `billing` | seed only | registry rows are seeded by command, not schema |

Every migration needs an up, down, up test. The three constraint swaps in `programs` are the only non-additive changes. Back up before deploy.

---

## 4. Risks

1. Constraint swaps on `ProgramEnrollment`, `ProgramSession` and `ProgramCertificate` touch live tables. Wrong swap can duplicate or lose rows. Run on a copy of production data first.
2. `ProgramSessionsView` and `ProgramEnrollView` leak across cohorts if they are not changed in the same PR as the cohort FK.
3. Paid signup (A4-T2) depends on P10-S2-T05 and P13B-S2-T09. Their state on main was not verified. If they slip, W2 ships free, application and Excel only.
4. P24 Import Service must expose a step interface in W1 (validate, preview, apply, undo). If it ships as a Users-only screen, A4-T3 slips to W3.
5. Pack text on feature state is wrong in places (table 0). Re-check `PROGRAMS_ENABLED` on the live server before the pilot.
6. Shared hot files (section 5) will conflict across five phases in one wave. Use one commented block per task and merge in wave order.
7. File uploads for submissions have no stated limits or storage rule. Needs a decision before A7-T2.
8. Arabic certificate PDF needs an owner font decision. A9-T4 is blocked until then.
9. `TutorHelpView` and `SubmissionEvaluationView` trust client input. If P22 or P19 reuse them, answer keys or grading can be spoofed.
10. Crisis and legal wording for Masar is first-time sensitive copy and needs the owner.
11. Order table puts A5/A6 later than the pilot gate needs. The slice 1+2 gate cannot pass at the end of W2.
12. `django-anymail[brevo]` is installed. Keep Brevo unused.
13. The `ALL-SLICES-PLAN.md` P10 rows are stale (T01, T06, T15 are on main). Fix when the new tasks are added.
14. Per-cohort daily Masar caps and the AI budget are separate counters today. Keep one source (`entitlements.consume`) to avoid double counting.

---

## 5. File ownership (one owner per task; others do not edit)

Rule for models: put new models in new modules under `backend/api/programs/` (for example `models_cohort.py`) and add one import line at the bottom of `models.py`. The owner of the import line is the task that adds the module. This keeps each merge to one line.

| File or area | Owner task | Others |
|---|---|---|
| `programs/models.py` (existing classes, constraint swaps) | P19-A1-T1 (cohort FKs, enrollment and session constraints), P19-A9-T1 (certificate constraint) | All others add only import lines |
| `programs/models_cohort.py` | P19-A1-T1 | |
| `programs/models_material.py` | P19-A2-T1 | |
| `programs/models_version.py` | P19-A3-T1 | |
| `programs/models_attendance.py`, session survey | P19-A8-T3, P19-A8-T4 | |
| `programs/models_assignment.py` | P19-A7-T1 | |
| `programs/models_sponsor.py` | P19-A9-T2, extended by P19-A11-T1 | |
| `programs/models_cost.py` | P19-A10-T2 | |
| `programs/models_masar.py` | P22-A4-T1 | |
| `programs/urls.py` | P19-A1-T3 (includes per-module urlconfs). Fixed-prefix routes go before `<slug:slug>/`. | Each later task adds one include line |
| `programs/views.py` (learner views) | P19-A1-T4, P19-A8-T6 | A2, A4 add new view modules, not edits |
| `programs/views_admin.py` | P19-A1-T3 (do not grow; new files `views_admin_*.py` per task) | |
| `programs/services.py` (`recompute`) | P19-A1-T4 | A6/A7/A9 add rules through `rules.py` hooks |
| `programs/rules.py` (`ALLOWED_KEYS`) | P10-S2-T14 first (it now covers the P19-A6-T6 keys), then P19-A7-T5 | |
| `programs/certificates.py` | P19-A9-T3 (and P10-S2-T02 for the sim stub) | |
| `programs/flags.py` | none; leave unchanged | |
| `programs/serializers.py` | P19-A1-T4 | new serializers go in new modules |
| `core/permission_catalogue.py`, `permission_classes.py` | P06 owner; P19-A1-T2 adds codes and the scope class in one PR | |
| `core/models.py` (`AIUsageLog` fields) | P19-A3-T6 | P20 and P18 read only |
| `billing/seed_registry.py` | P19-A12-T1 (P19 block), P22-A4-T3 (Masar block) | P20, P21, P24 add their own blocks |
| `admin_ai/flags.py` MODULES | P19-A12-T2 | P22-A4-T3 adds its keys in its own commit |
| `payments/models.py` (`ITEM_TYPE_CHOICES`, `grant_entitlement`) | P10-S2-T05 and P19-A4-T2 together in one PR | no other edits |
| `payments/promo.py`, `pricing.py` | none (reuse only). Free-form price work is P24. | |
| `notifications/*`, `core.GmailAccount`, `services/email_service.py` | P20 and P24 | P19 and P22 read only |
| `ai_coach/views.py` (`CoachChatView`) | P22-A1-T2 | |
| `ai_coach` role router and settings checks | P22-A2-T1, P22-A4-T2 | |
| `services/ai_context.py` | P22-A1-T1 adds a separate function only | |
| `frontend/src/App.tsx` routes | P19-A1-T5 (admin cohort), P19-A2-T3 (learn), P19-A2-T4 (teach), each adds its own lazy route line | |
| `frontend/src/admin/design/navConfig.ts` | P19-A12-T3 | |
| `frontend/src/api/index.ts` (`programsApi`) | one new file per task, one export line each | |
| `frontend/src/i18n/en.json`, `ar.json`, `usedKeys.baseline.json` | each task, under its own namespace (`programs.cohort.*`, `programs.material.*`, `masar.programs.*`). Coordinator regenerates the baseline once per wave. | |
| `docs/decisions/ALL-SLICES-PLAN.md` | coordinator | |
