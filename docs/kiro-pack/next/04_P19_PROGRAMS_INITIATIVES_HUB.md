# P19 — Programs & Initiatives Hub: diplomas, initiatives and live/on-ground cohorts, run end to end from the new admin

Send with `01_GLOBAL_RULES.md`, `07_CONSISTENCY_AND_OWNERSHIP.md` and `09_DEV_QUALITY_KIT.md`. P19 **extends P10 and the live `programs` app**. It is not a new platform. Kids and minors stay out of scope: the 18+ gate is live.

## 0. Owner intent (authoritative)
> Amendment (2026-12-08): **USAM cards replace slides and PowerPoint for all lecture material** — see P21 (Live Card Decks) and P22 (Masar in programs).

1. A dedicated section of USAM for diplomas, initiatives, training courses and live (on-ground or online) cohorts.
2. Everything is created and run from the **new admin dashboard**, with AI in every step and a strict quality bar.
3. **Two audiences of material**:
   - **Instructor kit:** the whole course, split by session, with a facilitation plan.
   - **Learner material:** shown on the platform as **USAM cards in a fixed sequence**. The learner presses Next and follows the guided path (P17). Explore mode stays optional.
4. **Two ways in**:
   - a learner self-registers and pays through USAM's payment gateway;
   - the admin uploads an **Excel sheet of participants** (for an initiative or a sponsor).
5. **Full tracking**: invited, logged in or not, progress, attendance, assignments, assessments, at-risk, completed, certified.
6. **Email operations**: the admin adds one or more mailboxes (API or OAuth), per program or platform-wide. The system sends:
   - invitations and reminders ("you haven't logged in yet");
   - assignments and assessments when they are released;
   - feedback and grades.
   It can also read replies to help grade and answer questions, with human approval.
7. The admin can start, pause, stop and control everything. Nothing conflicts with existing features. Reuse open source instead of building from scratch.

## 1. Analysis of the "AI Education Operating System" proposal (keep / change / drop)
| Proposal item | Decision | Why |
|---|---|---|
| 5 layers: content, supplementary materials, operations, dashboard, business | **Keep as concepts**, mapped onto existing USAM modules | USAM already has most of the layers. Rebuilding them would duplicate and conflict |
| A separate "Education OS" platform with multi-tenancy and white-label | **Drop for now** (Part B) | One organisation (USAM) runs many programs. Cohort-scoped data and roles are enough |
| Content engine from a brief (topic, duration, sessions, level, market) | **Keep**: AI Program Builder (A3), grounded in P15/P16, rendered as P17 cards | The core of the request |
| "Engine decides price and duration" | **Change**: AI *suggests* a price band from P13A rules and market data; **the admin decides** | Pricing is an owner decision |
| Supplementary materials (assignments, tips, roadmaps, notebooks, templates) | **Keep**: material kinds in A2 | — |
| Agent emails 1000+ people, sends, corrects and answers alone | **Change**: drafts first, then approve each, then auto-send per template once trusted | Reputation, spam rules and quality |
| Up to 100 programs in parallel, isolated | **Keep** as cohorts with strict data scoping, not separate databases | — |
| Grade assignments from email replies | **Change**: primary submission on the platform (an email magic link opens the submission page). Reading the inbox is phase 2 and optional | Inbox parsing is fragile. Gmail read scopes are sensitive |
| Sponsor discovery: "search hundreds and send proposals" | **Change**: sponsor CRM plus AI proposal drafts. **The owner sends. No automated mass outreach** | Legal and reputation risk |
| "Learns daily from your sites and content to answer clients" | **Defer**: P08 agent plus the KB already cover admin Q&A | Scope control |
| Kids programs, parent reports | **Drop now** | 18+ gate live, and minors' data needs legal review |
| Accredited diplomas and masters | **Business track, not code**: certificates support an accrediting-body logo and fields once a body agrees | — |
| QR-verifiable certificates, multiple templates, sponsor logos | **Keep**: extend the existing `CertificateTemplate` and `ProgramCertificate` (verification_code already exists) | — |
| Feedback survey per session, content versioning, cost per program, at-risk nudges | **Keep** | High value, low risk |

## 2. What exists today (verified on main) — reuse, never duplicate
- `api/programs`:
  - `Program`: kind diploma|training, access free|paid, status, completion_rules, certificate_template;
  - `ProgramItem`: course|simulation, order, required, unlock_rule, is_capstone;
  - `ProgramEnrollment`, `ProgramItemProgress`;
  - `ProgramSession`: starts_at, duration, join_url, prework_links, materials;
  - `ProgramCertificate`: verification_code, revoke;
  - admin views, flags, rules, certificates;
  - frontend `Programs.tsx`, `ProgramDetail.tsx`, `AdminPrograms.tsx`;
  - flag `PROGRAMS_ENABLED` is ON.
- `courses`: `CourseModule`, `Lesson`, `Card` with experience (P17), `CertificateTemplate`, `ModuleMasteryCheck`.
- Email:
  - `core.GmailAccount` (multi-account OAuth);
  - `services/email_service.py` (scope `gmail.send` only);
  - `notifications.EmailLog`;
  - SES backend;
  - `AdminInbox.tsx`, `AdminIntegrations.tsx`.
- Payments: Mastercard Hosted Checkout, orders, promo codes (`AdminPromoCodes`), packages and entitlements (P13), approvals (`AdminApprovals`).
- AI: `ai_service` with routing, AI Control vault (P18), KB/RAG + Canon + Quality Bar (P15/P16), card grammar + parity (P17), practice graders (P14).

## 3. PART A — EXECUTE (slices in order; each slice ships behind the kill switch and is switched ON after verification, per the owner rule)

### A1. Cohorts, roles and data isolation (slice 1)
- `Program.kind` adds `initiative` and `live_course` (additive choices).
- New `Cohort` model, one run of a program:
  - program, version (A3), title/_ar, mode (onsite | online | hybrid), location/_ar, start/end dates, capacity, timezone;
  - status: draft | enrolling | running | paused | completed | archived;
  - enrolment mode: paid | free | invite_only | application;
  - default mailbox (A5), sponsors (M2M, A9), certificate template override.
- Additive FKs:
  - `ProgramEnrollment.cohort` (nullable; a legacy enrolment = the "default cohort");
  - `ProgramSession.cohort` (nullable).
- `CohortMember(cohort, user, role)` with roles:
  - `program_owner`, `coordinator`, `instructor`, `grader` (TA), `sponsor_viewer` (aggregate reports only, no personal data unless the participant consented);
  - learners are enrolments.
  - Enforced through P06 RBAC with **object-level scope**: every admin query is filtered by the cohorts the user belongs to (Super Admin sees all).
- Admin `/admin/programs/:id/cohorts/:cid` with tabs: Overview · Roster · Sessions · Materials · Assignments · Communications · Tracking · Certificates · Settings. Pause or resume a cohort stops all its automations at once.

### A2. Materials: instructor kit vs learner path
> All learner materials are authored as **USAM cards** (P17 card grammar, beats, EN/AR parity) and shown as a fixed sequence with Next. Every material and assessment has a visibility setting: `published` | `instructor_only` | `internal` | `scheduled` (P20 A6).

New `ProgramMaterial` model:
- program_version, session (nullable), `audience` (learner | instructor | both);
- `kind`:
  - card_lesson (links a `Lesson`/cards, P17);
  - instructor_session_plan;
  - lecture_deck (a P21 Live Card Deck; **replaces slides — no slides or PowerPoint anywhere**);
  - handout;
  - worksheet;
  - template;
  - cheatsheet;
  - reading;
  - notebook (link or file);
  - video_link;
- `release_rule`: on_enrol | at_session_start | after_session | date | manual;
- file/URL, title/_ar, status: draft | review | published.

**Learner view**:
- `/programs/:slug/learn` = the guided path (P01/P17): session by session, cards one after another with Next. Assignments and quizzes are placed in the sequence. The explore map is optional; "Return to path" is always visible.
- Released materials are shown per session. Unreleased ones are hidden.

**Instructor view** (`/teach/:cohort`):
- today's **lecture deck** (P21 presenter + console with speaker notes and timing), run-of-show, activities, roster, attendance, notes, materials;
- learners never see instructor materials (API-enforced plus tests).

### A3. AI Program Builder (slice 3), in admin, drafts only
1. **Brief form**: topic, target audience (adult segment), level, mode (onsite/online/hybrid), number and length of sessions, total weeks, language(s) (EN/AR), market (default Egypt), outcomes, prerequisites, constraints.
2. **Outline**: AI proposes objectives (Bloom verbs), session-by-session map, assessment plan and capstone. Grounded in the KB (P15/P16), with citations. The admin edits and approves.
3. **Generate per session**:
   - learner card lesson (Card Grammar, beats, EN/AR parity);
   - instructor session plan;
   - the **lecture card deck** (P21: cards with beats, examples, interaction cards, speaker notes, timing);
   - assignment with rubric;
   - quiz items from P14 templates;
   - tips, tricks, cheatsheet and template with worked examples;
   - pre-work and post-work.
4. **Quality Bar** (P16, 10 gates) must pass before publish. Failing items go to a fix queue with reasons.
5. **Price suggestion**: a band from P13A rules and comparable programs. **The admin sets the price.**
6. **Versioning**: `ProgramVersion` (v1, v2 …). A running cohort is pinned to a version. A new version can be offered to running cohorts **with admin approval**, with a changelog shown to learners.
7. **Costs**: every generation logs tokens and USD (`AIUsageLog`) against the program (A10).
Reuse: `ai_service` routing (P18 AI Control), `course_generator`/`enhanced_course_generator`, `quality_assurance_service`, `parity_checker`, P14 template engine, P17 scene validator.

### A4. Enrolment: paid self-signup, Excel roster import, sponsor seats (slice 1)
- **Paid/free signup**: the public program/initiative page has a "Register" button:
  - paid → existing checkout (Mastercard, promo codes, `E-` reference);
  - free → instant enrolment;
  - application → admin approval queue (existing approvals).
- **Excel/CSV import** in Roster:
  - upload → column mapping (name, email, phone, organisation, custom fields) → validation report (bad emails, duplicates, already enrolled) → preview → confirm.
  - Existing users are enrolled. New people get an **invitation** (magic link, account created on first click).
  - The **18+ confirmation and the privacy notice are accepted on first login**.
  - Every import is stored as an `ImportBatch` with a downloadable error file. Undo is available within 24 hours (unenrol the batch).
  - Use django-import-export / openpyxl. Never store the raw file longer than needed.
- **Sponsor seats**: a seat pool per cohort paid by a sponsor or organisation (links P13 org seats). Codes or an allowed email domain.
- Capacity, waitlist, transfer between cohorts, withdrawal and refund rules (existing refund flow).

### A5. Communications for programs (slice 2) — **uses P20, does not build its own**
> Amendment (2026-12-08): mailboxes, templates, automations, inbox/AI replies and the Approval Center are platform-wide in **P20**. P19 only adds program/cohort scope: a cohort's default mailbox, program-specific templates and automations, and cohort filters. The text below defines the program-specific behaviour and must be implemented on top of P20 models.

- **Mailboxes**: extend `core.GmailAccount` into a provider-agnostic `Mailbox`. The existing table stays and an adapter is added. Providers:
  - Gmail/Workspace OAuth (existing; `gmail.send`);
  - SMTP;
  - Amazon SES;
  - optional API providers via django-anymail.
  Credentials are encrypted with the P18 vault pattern, write-only and masked, with step-up MFA to change. Per-mailbox: daily send limit, warm-up, signature, reply-to, health (bounces/complaints), test send. The admin can **add a new mailbox at any time** and assign it per platform, program or cohort.
- **Templates**: EN/AR, variables (`{first_name}`, `{program}`, `{session_time}`, `{magic_link}`, …), preview with real data, versioning, categories (transactional vs engagement).
- **Automations** (per cohort, each with an on/off toggle):
  - invited not activated 48 h / 5 d;
  - session tomorrow / in 1 h (+ .ics calendar file);
  - material released;
  - assignment released;
  - deadline −24 h;
  - assignment missed;
  - absent from a session;
  - inactive 7 days ("we miss you", motivational, A6 at-risk);
  - graded + feedback;
  - certificate issued;
  - post-session survey.
- **Human Approval Center**. Each template has a send mode:
  - `draft_only`;
  - `approve_each`;
  - `approve_batch`;
  - `auto` (allowed only after N consecutive approvals with no edits, and only for transactional templates).
  Messages about money, first-time content, grades disputes and anything to sponsors are **always** approval-required.
- **Delivery rules**:
  - per-mailbox throttling and queue (django-rq);
  - quiet hours (Africa/Cairo);
  - unsubscribe link for engagement emails (transactional exempt);
  - bounce/complaint handling (SES/Gmail);
  - everything in `EmailLog` (opens/clicks only if consented);
  - per-learner timeline of every message.
- **Phase 2 (optional, behind its own flag): inbox reading.**
  - Needs Gmail read access (`gmail.modify`): a sensitive scope that Google verifies for external apps. For an internal Workspace mailbox, confirm the admin policy first.
  - Use: classify replies (question / submission / other), attach them to the learner timeline, and let AI **draft** answers or grading suggestions for approval.
  - Email attachments can be imported as a submission only after the instructor confirms.

### A6. Tracking and at-risk (slice 1, then grows) — **built on P20 A1 (Learner 360, presence, segments)**; P19 adds cohort attendance and cohort dashboards
- Per learner state: invited → activated (first login) → onboarded → attending/progressing → submitted → graded → completed → certified, plus `withdrawn`.
- Signals:
  - last login;
  - cards/beat progress (P17);
  - session attendance (onsite: rotating **QR check-in** shown by the instructor; online: join click + duration where the provider allows; manual override);
  - assignment status;
  - quiz scores;
  - survey responses.
- **At-risk score** (rules first, ML later): not activated after 3 days, missed sessions, overdue work, low scores, inactivity. It triggers A5 automations and coordinator tasks.
- Cohort dashboard:
  - funnel;
  - attendance heatmap;
  - progress distribution;
  - assignments board;
  - at-risk list with one-click actions (remind, message, call note);
  - export CSV/XLSX.
- Cross-program overview for the owner.
- Sponsor report: aggregate only, plus named data only where the learner consented.

### A7. Assignments, assessments and grading (slice 4) — **uses P20 A6** (AI-generated assessments, hidden answer keys, visibility per item, auto/manual solution sending); P19 adds session placement and cohort deadlines
- `Assignment`:
  - session, release_rule, due date, submission types (text, file, link, code via P14 runner, quiz);
  - rubric (anchored levels), max attempts, late policy.
- Submissions on the platform (the email magic link opens the page). Optional email-attachment import (A5 phase 2).
- **Grading**:
  - deterministic where possible (P14 graders, quiz keys);
  - AI rubric grading as a *suggestion* with evidence quotes;
  - the instructor/grader reviews, edits and releases;
  - feedback emailed (approval mode per A5).
  - Grade disputes go to an instructor queue.
- Pre/post assessment for learning gain. A final exam gates the certificate when the program requires it.
- Integrity: per-learner item variants (P14), submission similarity check (optional), AI-use declaration field.

### A8. Live sessions (slice 1)
- Each `ProgramSession` gets the cohort, mode, location/room, instructor(s), online link:
  - Zoom, Google Meet or Teams links pasted;
  - optional self-hosted Jitsi as a separate service, later.
- Calendar invites (.ics), materials per session, recording link, attendance (A6), instructor notes, post-session survey (1-minute, 3 questions + comment).
- Instructor checklist before each session: kit reviewed, materials released, room or link tested.

### A9. Certificates, sponsors and verification (slice 5)
- Extend the existing `CertificateTemplate`:
  - multiple templates per program/cohort;
  - sponsor and partner logos;
  - accrediting-body block (optional);
  - signatures;
  - EN/AR layouts;
  - fields (hours, grade, dates).
- Issue rules from `completion_rules`: attendance %, required items, assignments passed, final exam. Batch issue with preview and an approval step. Revoke with reason (exists).
- QR code to `/verify/<code>` (exists). Add a public verification page showing program, cohort, dates, issuer and sponsors. A LinkedIn "Add to profile" link.
- Part B: Open Badges 3.0 / W3C Verifiable Credentials export.
- `Sponsor` model (name/_ar, logo, contact, agreement status, visibility). Logos appear only when the agreement status is `signed`.

### A10. Feedback, quality loop and cost (slice 6)
- Session surveys → AI summary per session → improvement suggestions → items in the next `ProgramVersion` (A3), admin-approved.
- **Cost and revenue per program/cohort**: AI tokens (`AIUsageLog`), email volume, instructor fees (manual entry), venue (manual), payments and sponsor income → margin dashboard.

### A11. Sponsors and proposals (slice 7, last)
- Sponsor pipeline: prospect → contacted → proposal → negotiating → signed | lost. Notes, tasks, documents.
- AI **proposal draft** from program data: outcomes, audience, schedule, budget, impact metrics, sponsorship tiers, logo placement. Exported as a doc or PDF.
- **The owner reviews and sends.** No automated bulk outreach. No scraping of contact data.

### A12. Entitlements, flags, navigation (every slice)
- Feature keys (P13B), each with an explicit value in every package and edited in admin:
  - `programs.cohorts`;
  - `programs.live_sessions`;
  - `programs.roster_import`;
  - `programs.ai_builder` (consumes AI credits);
  - `programs.comms_center`;
  - `programs.inbox_reading`;
  - `programs.sponsor_crm`;
  - `programs.instructor_portal`.
- Admin nav section "Programs & Initiatives": Programs · Cohorts · Builder · Roster imports · Communications (Mailboxes, Templates, Automations, Approval Center) · Tracking · Assignments & Grading · Certificates · Sponsors · Costs.
- Learner nav: "My Programs". Instructor nav: "Teaching".
- Per the owner rule: every slice is switched ON after its post-deploy check, with URLs in the release notes.

### A13. Tests and gates
- Isolation: a coordinator or instructor of cohort A cannot see cohort B (API tests per endpoint).
- Learners never receive instructor materials, answer keys or other learners' data.
- Import: validation, dedupe, invitations, undo, 18+ on first login.
- Automations: idempotent sends, quiet hours, pause cohort stops everything, approval modes respected, unsubscribe honoured.
- Mailbox secrets: never returned or logged.
- Grading: AI suggestion never auto-releases without an approval setting.
- Certificates: rules, QR verify, revoke.
- EN/AR parity and RTL. Playwright roles: Super Admin, program owner, coordinator, instructor, grader, sponsor viewer, learner.

**Gate for slice 1+2**: a pilot cohort runs end to end:
1. Import 20 test participants from Excel.
2. Invitations go out after approval.
3. Activation is tracked.
4. 2 sessions run with QR attendance.
5. The learner guided path works.
6. Reminders fire.
7. The dashboard shows the funnel and at-risk list.

## 4. Open source to build on (verify each licence at adoption; GPL/AGPL apps are used as references or separate services, never copied into USAM code)
| Need | Use inside USAM (permissive libraries) | Reference / separate service (patterns only) |
|---|---|---|
| Excel/CSV roster import | django-import-export, openpyxl, pandas | — |
| Multi-provider email | django-anymail (SES, Mailgun, Brevo…), existing Gmail OAuth service | Listmonk (AGPL, newsletter/campaign patterns), Mautic (GPL, automation patterns) |
| Notification workflows (email + in-app + later WhatsApp) | existing notifications app + django-rq | Novu (notification infrastructure; check licence of the parts used) |
| Calendar invites | `ics` (Python) | — |
| QR attendance and certificates | `qrcode`, WeasyPrint (PDF) | — |
| Cohorts, batches, live classes, assignments | — | Frappe LMS (AGPL), Open edX cohorts + ORA (AGPL), Moodle attendance and gradebook (GPL), Canvas (AGPL) |
| Video sessions | paste Zoom/Meet/Teams links | Jitsi Meet (self-host, separate service), BigBlueButton (separate service) |
| Verifiable credentials | — | Open Badges 3.0 / W3C VC specs (1EdTech) |
| Sponsor CRM | small in-house models (A11) | Twenty CRM (AGPL), EspoCRM (AGPL) as patterns |
| Lecture material | P21 Live Card Decks (no slides/PowerPoint) | reveal.js / Slidev presenter patterns only |

## 5. PART B — THINK & EXTEND
1. WhatsApp Business API channel for reminders (cost and consent).
2. Multi-tenancy / white-label for partner institutions (only when a paying partner asks).
3. Kids and youth programs with parental consent and minimal data (after legal review; conflicts with the 18+ gate today).
4. Accreditation partnerships (universities, training bodies) and credit-bearing diplomas.
5. Instructor marketplace (external instructors run cohorts; revenue share).

## 6. Ownership and order (add to 07)
P19 owns: Cohort, CohortMember, ProgramMaterial, ProgramVersion, ImportBatch, Mailbox adapter, Templates/Automations/Approval Center, Assignment/Submission (program scope), attendance, at-risk, Sponsor, proposals.

It reuses, and never forks:
- payments/promo (P07);
- entitlements (P13);
- KB, Canon and Quality Bar (P15/P16);
- cards and guided path (P01/P17);
- practice graders (P14);
- AI routing and vault (P18);
- certificates (`courses.CertificateTemplate` + `programs.ProgramCertificate`).

Order: **P20 slices A1–A3 first or in parallel**, then slice 1 (A1, A4, A6, A8) → slice 2 (A5 on P20) → slice 3 (A3) → slice 4 (A7) → slice 5 (A9) → slice 6 (A10) → slice 7 (A11). Slices 1 and 2 can run in parallel with different agents. Respect file ownership.
