# P24 — Admin control: add users any way (single, many, Excel, paste), mailbox pools with roles and schedules, and full manual control of promo codes and prices

Send with `01`, `07`, `09`, P13 (entitlements and pricing), P19 and P20. **Extend existing code. Never fork it.** One import service and one mailbox system serve the whole platform: general users, courses, and the programs/initiatives section.

## 0. Verified starting point (main)
- Admin users:
  - `AdminUsers.tsx`, `admin_ai/views_users.py`, `AdminUsersView`/`AdminUserDetailView`;
  - Django admin actions in `users/admin.py`.
  - There is **no bulk import** for platform users.
- Promo codes: `AdminPromoCodes.tsx` (P07) exists.
- Prices: `payments/pricing.py` enforces **fixed price points** (`DEFAULT_PRICE_POINTS = 200…450`, `approved_price_points()`).
- Mail: `core.GmailAccount` + `services/email_service.py`. P20 generalizes these into mailboxes.

## 1. PART A — EXECUTE

### A1. One Import Service (`services/people_import.py`), used everywhere
**Input methods** (same UI component, reused in Users, Courses, Programs/Cohorts, Campaigns):
1. **Single user** form.
2. **Several users**: an inline editable grid (add row, paste into grid).
3. **Excel/CSV upload** (.xlsx, .xls, .csv), with sheet selection.
4. **Paste box**: paste anything copied from Excel/Google Sheets, a table, or a plain list (names and emails on lines, WhatsApp-style lists, comma/semicolon/tab separated).

**Smart parsing and organizing:**
- Detect the delimiter and the header row.
- Auto-map columns (name, first/last, email, phone, organisation, job title, city, language, tags, custom fields). AI-assisted mapping only for messy input; the admin confirms the mapping.
- Normalize:
  - emails: lowercase, trim, validate;
  - phones: Egyptian formats (+20 / 01x) to E.164;
  - Arabic and English names: split into first/last;
  - remove duplicates within the file.
- A preview table with a status per row:
  - new;
  - existing user (match by email, then phone);
  - duplicate;
  - invalid (with reason).
  The admin can fix rows inline before confirming.

**Actions on the confirmed rows** (choose one or more):
- create accounts and send invitations (magic link);
- create accounts without inviting;
- just add as **contacts/prospects** (no account) for later invitation;
- enrol in a course, bundle, program or cohort (free, or a grant via the entitlement engine);
- assign a package or grant;
- add tags and add to a segment (P20 A1);
- add to an email sequence or campaign (P20 A3, respects send modes);
- set the language and a marketing-consent flag (only if the source provides consent).

**Safety and control:**
- Every run creates an `ImportBatch` with: who, when, source file hash, counts, an error file download, and **undo within 24 h** (removes the enrolments, grants and pending invitations from the batch; accounts that already logged in are kept).
- Invited people accept the terms, the privacy notice and the **18+ confirmation** on first login.
- The raw file is deleted after processing (retention setting). Audit log entry. Large files run as a background job with progress.

**Where it appears:**
- `/admin/users` → "Add users" (all methods);
- course page → "Enrol people";
- program/cohort → "Roster";
- campaigns → "Audience";
- the Admin AI Copilot can call it (P26), with approval.

### A2. Users list and bulk actions
- Filters and saved segments (P20 A1): status (invited / active / inactive), source (signup / import batch / org), package, enrolments, tags, last seen, language, consent.
- Bulk actions on the selection:
  - invite / re-invite;
  - enrol / unenrol;
  - grant / revoke package;
  - add / remove tags;
  - add to campaign;
  - export (CSV/XLSX, audited, approval for personal data per P06);
  - deactivate.
- The user profile shows the import batch and the source.

### A3. Mailbox pools, roles and schedules (extends P20 A2; no second email system)
- The admin adds **as many mailboxes as needed** (Google OAuth, service-account JSON, SMTP/IMAP, SES). Each mailbox has:
  - **Role(s)**:
    - transactional;
    - learning follow-up (reminders, nudges);
    - tips & tricks / newsletter;
    - programs & initiatives;
    - invitations / prospects;
    - support inbox (reading + AI replies).
  - **Audience scope**: all learners / specific courses / programs / cohorts / prospects (invited, not yet active).
  - **Active schedule**: days, hours, start/end dates, quiet hours (Africa/Cairo), daily/hourly limits, warm-up plan.
  - **Status**: on / off / paused until a date; a one-click global pause.
- **Pools**: several mailboxes share a role. The sender is chosen by rules: scope match, then remaining quota, then health, then round-robin. Consistency: a learner keeps the same sender for a thread.
- **Scheduled and recurring content**:
  - one-off scheduled sends (date/time);
  - recurring series (e.g. a weekly "Tips & Tricks" email per course, AI-drafted from the course cards + Canon, P16).
  - Every series uses the send modes and Approval Center (P20 A5). The owner can switch a series to `auto` after trust.
- **Prospects (invited, not yet active)**: invitation sequence (invite, then reminder at +3 d, then last reminder at +7 d, then stop). Honour unsubscribe. Marketing emails go only to people with a consent record (Egyptian PDPL; legal review noted in LAUNCH_STATE).
- Admin page `/admin/ops/mailboxes`:
  - cards per mailbox: role chips, scope, schedule, quota used today, health, last error;
  - pools view;
  - a calendar of scheduled sends;
  - a pause/resume switch per mailbox and globally.

### A4. Promo codes: fully optional and fully controllable (extends P07 / `AdminPromoCodes`)
- **Global switch**: show or hide the promo-code field at checkout. A per-product override (course, bundle, program, package, certificate).
- Code management:
  - create / edit / duplicate / disable / delete (soft);
  - hide or show (hidden codes work only via a link);
  - percent or fixed amount;
  - scope (products, categories, packages, programs);
  - start/end dates;
  - usage limits (total and per user);
  - first-purchase only;
  - minimum amount;
  - stacking rules;
  - partner/affiliate attribution;
  - auto-apply links (`?promo=CODE`).
- Bulk-generate unique codes (e.g. 500 single-use codes for a sponsor or partner) and export them.
- Reports: uses, revenue, discount given, by code and by partner. Everything audited.

### A5. Prices: manual, free-form control by the owner (replaces the fixed price-point rule)
- The admin sets **any price** (EGP; other currencies via the existing ExchangeRate) for every sellable item: course, bundle, program/diploma, cohort seat, certificate fee, package/plan, Exam Prep pack, materials (paid resources/templates), AI credit packs.
- `payments/pricing.py`: **change `approved_price_points()` from a hard validation into guidance.**
  - Keep the bands as *suggestions*, with a warning when a price is outside the configured band. Never block the owner.
  - The setting `pricing.enforce_price_points` defaults to **OFF**. Keep the code path for backwards compatibility.
- Per item:
  - list price;
  - sale price with a schedule;
  - free toggle;
  - "price hidden / contact us" toggle;
  - visibility (show/hide item);
  - early-bird / cohort price;
  - installment flag (Part B if the gateway supports it).
- Price history, preview of what a learner sees (EN/AR), and an audit log. An optional "second approval above X% change" setting (default OFF).
- **Approval rule:**
  - Price changes take effect for **new** orders only.
  - Paid orders and active subscriptions are never repriced.
  - Subscription price changes apply at the next renewal, with notice (P13 edge cases).

### A6. Tests and gates
- Parser fixtures: Excel, CSV, messy paste, Arabic names, Egyptian phones, duplicates.
- Undo works. Invitations respect the 18+ gate.
- Mailbox pool selection and quotas. Schedules and pause.
- Recurring series approvals. Unsubscribe and consent enforcement.
- Promo visibility toggles, auto-apply links, stacking, limits.
- Free-form prices accepted. Warnings outside the band. No repricing of paid orders.
- Audit entries.

**Gate:**
1. The owner pastes a 50-row list and imports it (invite + enrol + tag).
2. Undo works.
3. 2 mailboxes are in one pool with schedules.
4. A weekly tips series runs in approve-each mode.
5. The promo field is hidden globally and shown for one product.
6. A course is priced at a custom amount (e.g. 275 EGP) and bought in sandbox.

## 2. Libraries (verify licences)
django-import-export, openpyxl, xlrd (legacy .xls), pandas, phonenumbers (Apache-2.0), email-validator. The AI mapping helper uses the existing `ai_service` routing.

## 3. PART B
1. Google Sheets live sync for rosters (read-only connector).
2. WhatsApp channel per mailbox role (consent).
3. Installments via the gateway (if Mastercard/merchant supports it).
