# P20 — Learner Ops & Email Automation (platform-wide): live tracking of every learner, mailboxes the owner plugs in, AI replies, automated and manual sends — all controlled from the admin

Send with `01`, `07`, `09` and `ADR_EDUCATION_OS_INTO_USAM.md`. **P20 serves ALL learners** (courses, practice, simulations, programs, initiatives). P19 consumes it. Extend the existing models and services. Do not fork them.

## 0. Existing code to extend (verified on main)
- `core.GmailAccount` (multi-account OAuth) and `services/email_service.py` (Gmail API, scope `gmail.send` only).
- `ses_email_backend.py`, `notifications` app (`EmailLog`, notifications), `email_automation_enabled` in `PlatformSettings`.
- `AdminInbox.tsx`, `AdminIntegrations.tsx`, `AdminNotifications.tsx`.
- Learning events / progress (P02/P03), retention 400 days (owner-approved), AI Control vault + routing (P18), KB/RAG (P15/P16), the 18+ gate.

## 1. PART A — EXECUTE

### A1. Learner 360 and live tracking (every learner)
- **Presence ("who is live now"):**
  - the frontend sends a heartbeat every 60 s while a tab is visible;
  - the server stores `last_seen` in Redis with a TTL of about 120 s and persists a daily summary.
  - No websockets needed.
  - Admin shows:
    - "online now" (count + list, filter by course, program, cohort);
    - "active today / this week";
    - "never activated".
- **Learner 360 page** (`/admin/users/:id`):
  - profile, package, purchases;
  - enrolments (courses, programs, cohorts) with progress;
  - last seen, sessions, streak, mastery, practice Elo, simulation results;
  - assignments and grades, certificates;
  - a **full communication timeline** (every email in or out, every automation, every note);
  - at-risk score, tags, and manual actions (send email, enrol, grant, note).
- **Segments** (saved filters, usable by automations and manual campaigns):
  - never activated;
  - inactive 3/7/14/30 days;
  - stuck on the same card or lesson for more than N days;
  - near completion (≥ 80%);
  - completed, no certificate yet;
  - payment failed or abandoned checkout;
  - low quiz scores;
  - missed sessions;
  - by course, program, cohort, package, language.
- **Funnels and heatmaps**: signup → activation → first card → first lesson → course complete. Activity by hour and day (Africa/Cairo).
- Privacy:
  - tracking is limited to learning activity on USAM;
  - the privacy policy states it;
  - retention 400 days for events;
  - no third-party trackers added by this phase.

### A2. Mailboxes the owner plugs in (multiple, any time)
- Generalize `GmailAccount` into a provider-agnostic `Mailbox` (keep the table; add an adapter layer). Connection methods in admin **"Add mailbox"**:
  1. **Google Workspace / Gmail OAuth** (existing flow): the owner signs in once, and tokens are stored.
  2. **Google service-account JSON with domain-wide delegation** (the "upload JSON" option): the owner uploads the service-account key file and enters the mailbox address(es) it may act as.
     - Requires the Workspace admin to authorize the client ID for only the scopes enabled in USAM (`gmail.send`, and `gmail.modify` if reading is enabled).
     - Show a checklist for this. The file is encrypted at rest (P18 vault pattern), write-only, never shown again.
  3. **SMTP + IMAP** (any provider), host/port/user/app-password.
  4. **Amazon SES** (already on AWS) for high-volume transactional mail.
- Per mailbox:
  - **capabilities** toggles: send, read, AI reply;
  - display name, signature (EN/AR), reply-to;
  - daily and hourly limits, warm-up schedule, quiet hours;
  - assigned use: platform-wide / specific courses / programs / cohorts / categories;
  - health: bounces, complaints, auth errors, DKIM/SPF/DMARC check result;
  - "Send test", "Disable", "Rotate credentials".
- All credential changes require Super Admin + step-up MFA + reason + audit + alert email (same as P18 §3.4).
- Deliverability checklist page: SPF, DKIM, DMARC records for the sending domain, with a live DNS check (read-only).

### A3. Templates, campaigns and automations
- **Templates**:
  - EN/AR with variables;
  - categories: transactional (account, payment, enrolment, grades, certificate) | learning (reminders, assignments, nudges) | marketing;
  - preview with real data, versioning;
  - AI "draft this template" grounded in course or program content.
- **Automations** (trigger → conditions → wait → action), each with ON/OFF, send mode (A5), and a per-learner frequency cap. Seed set:
  - welcome;
  - not activated 48 h / 5 d;
  - inactive 3 / 7 / 14 d ("we miss you", motivational, with the next card link);
  - stuck on a card;
  - streak at risk;
  - near completion;
  - course completed → certificate;
  - assignment released;
  - deadline −24 h;
  - missed deadline;
  - graded;
  - session tomorrow / in 1 h (+ .ics);
  - missed session;
  - payment failed;
  - abandoned checkout;
  - weekly progress digest.
- **Manual campaigns**: choose a segment → template → mailbox → schedule or send now → approval (A5) → report.
- **Delivery engine**:
  - an outbox table with idempotency keys;
  - django-rq workers with retries and back-off;
  - per-mailbox throttling;
  - quiet hours;
  - one-click unsubscribe (List-Unsubscribe) for learning/marketing categories (transactional exempt);
  - bounce/complaint processing;
  - everything logged in `EmailLog` and the learner timeline.

### A4. Inbox reading and AI replies (optional per mailbox)
- When a mailbox has **read** enabled:
  - new messages are fetched (Gmail API with `gmail.modify`, or IMAP);
  - quoted text is stripped (e.g. `email-reply-parser`);
  - each message is linked to the learner by address;
  - it is classified by AI: question about content | technical/account | payment/refund | assignment submission | complaint | other.
- **AI reply** (when **AI reply** is enabled for the mailbox and the category):
  - The answer is grounded in the learner's course/program content + KB (P15/P16) + approved reply templates (FAQ library).
  - Confidence score + sources are attached.
  - Sent according to the send mode (A5). The reply footer says it was prepared by the USAM assistant.
- **Never automatic** (always human): payments/refunds, grade disputes, complaints, legal/privacy requests, account deletion, anything mentioning self-harm or crisis (escalate per policy), messages from sponsors or partners.
- Submissions by email: the attachment is offered to the instructor as a submission. It is never auto-accepted without confirmation unless the cohort setting allows it.
- Admin **Inbox** (extends `AdminInbox.tsx`):
  - unified view across mailboxes, filters by category and status;
  - AI draft beside each message: Approve / Edit / Reject;
  - assign to a staff member; SLA timers;
  - every decision is stored so drafts improve (approved-edit diffs feed the FAQ library).

### A5. Send modes and the Approval Center (shared by P19 and all automations)
- Modes per template, automation or category:
  - `off`;
  - `draft_only`;
  - `approve_each`;
  - `approve_batch`;
  - `auto`.
- `auto` may be enabled by the owner at any time for learning/transactional categories. The system shows the approval history (e.g. "last 50 drafts approved with no edits") to help that decision.
- Money, disputes, complaints, legal and sponsors can never be `auto`.
- Global and per-mailbox **pause** buttons. A daily digest to the owner: sent, pending approval, failed, replies awaiting.

### A6. AI-generated assessments with internal answer keys and visibility control (all content types)
Applies to courses, programs and initiatives:
- The AI creates assignments, quizzes and projects **from the objectives and content it generated**, with:
  - an answer key, a model solution and a rubric (anchored levels);
  - item variants (P14);
  - all stored **server-only** (the P02 answer-leak protections apply).
- **Visibility per item**:
  - `published` (learners see it);
  - `instructor_only`;
  - `internal` (hidden: used for grading, analytics or later release);
  - `scheduled` (release rule).
  Also per supporting asset (tips, templates, solutions):
  - `show_now`;
  - `after_submission`;
  - `after_deadline`;
  - `never`.
- **Delivery**: on the platform, and/or by email (a magic link to the submission page). Email attachments only for offline cohorts.
- **Grading**:
  - deterministic first (P14);
  - AI rubric grading with evidence quotes;
  - mode per assessment: `ai_suggest_then_human` (default) | `ai_auto_release` (owner opt-in, low-stakes only).
  - **Solution and feedback sending**: auto or manual, per assessment (`after_grading` | `after_deadline` | `manual`).
- Every grade records source, time, attempt, model and approver (audit).

### A7. Admin control (full control from one place)
- Admin nav **"Learner Ops"**:
  - Live now · Learners (360) · Segments · Funnels;
  - Mailboxes · Templates · Automations · Campaigns · Inbox · Approval Center;
  - Assessments (cross-content) · Reports.
- Everything has show/hide, on/off, auto/manual and pause controls. Every change is audited.
- Feature keys (P13B):
  - `ops.live_tracking`;
  - `ops.automations`;
  - `ops.campaigns`;
  - `ops.inbox_ai`;
  - `ops.mailboxes_max`;
  - `assess.ai_generation`;
  - `assess.ai_grading`.
  These are admin/org capabilities; learner packages are unaffected.

### A8. Tests and gates
- Presence accuracy (TTL).
- Segments are correct.
- Automations are idempotent and respect frequency caps, quiet hours and unsubscribe.
- Mailbox secrets are never returned or logged (grep tests).
- The service-account file is encrypted.
- AI replies are never sent in forbidden categories.
- Answer keys are never in learner payloads.
- Visibility rules are enforced in the API.
- EN/AR templates render RTL correctly.
- Outbox retry does not double-send.

**Gate:**
1. The owner connects 2 mailboxes (OAuth + JSON or SMTP).
2. "Not activated 48 h" and "inactive 7 d" automations run in approve_each mode for real learners.
3. The Inbox shows AI drafts for incoming questions.
4. "Live now" works.
5. One AI-generated assessment with a hidden key is graded and its feedback is sent.

## 2. Open source / libraries (verify licences at adoption)
- **In the code:**
  - google-api-python-client + google-auth (service account / OAuth);
  - django-anymail (SES, SMTP providers);
  - `email-reply-parser` (quoted-text stripping);
  - `imapclient` (IMAP);
  - `ics`;
  - django-import-export / openpyxl.
- **Optional separate service:** Langfuse (AI tracing and evals).
- **Patterns only:** Listmonk (campaigns), Chatwoot (shared inbox with AI-assist patterns), Mautic (automation builder).

## 3. PART B — THINK & EXTEND
1. WhatsApp Business channel (same templates, consent).
2. Predictive dropout model after 3 months of data.
3. A learner-facing "assistant" that answers on-platform with the same grounding as email replies.
