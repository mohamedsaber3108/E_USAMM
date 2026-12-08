# AUDIT: P20 Learner Ops and Email, P24 Admin Control, ADR Education OS

Base: main `dd11b52`, branch `eusam/docs-next-phases-audit`. Docs only. No test was run. Every claim below comes from reading code with read_file or `git grep` on this worktree, not from status docs.

Inputs read in full: `00_SEND_FIRST_OWNER_ORDER.md`, `01_ADR_EDUCATION_OS_INTO_USAM.md`, `02_P20_...md`, `03_P24_...md`, `REF_07_CONSISTENCY_AND_OWNERSHIP.md`, `docs/decisions/ALL-SLICES-PLAN.md` (header, section 1, P06/P07/P12 rows). `REF_01_GLOBAL_RULES.md` and `REF_P13B_ENTITLEMENT_ENGINE.md` were not opened for this file (see "Not checked").

Size: S under half a day, M about one day, L several days. Waves are from section 2 of the order (W1 to W5). Task ids: `P24-A1-T1` style; `ADR-T1` for the ADR.

---

## 0. Findings that change the plan (read first)

1. **No mail is sent through `GmailAccount` today.** `core.GmailAccount` (`backend/api/core/models.py:18`) is used only by its Django admin (`core/admin.py`) and the `test_email` command. `GmailEmailService` (`backend/services/email_service.py`) reads one sender from env (`GMAIL_SENDER_EMAIL`) and one token file on disk. It never reads a `GmailAccount` row.
2. **The notification email path is broken in code.** `NotificationService.send_email_with_retry` (`services/notification_service.py:44-49`) calls `email_service.send_email(..., html=html_content)`. `GmailEmailService.send_email` (`email_service.py:165`) has the argument `html_body`, not `html`. Each call raises TypeError, is caught, sleeps 1 s and 2 s, and returns False. All callers in `tasks/notification_tasks.py` (digest, streak, re-engagement, completion) and `NotificationService` use it. Production `EMAIL_BACKEND` is `services.ses_email_backend.SESEmailBackend` (`config/settings/production.py:123`), which only `django.core.mail` callers (for example `api/core/tasks.py:send_email_in_background`) use. So there are **two unrelated send paths** today (Gmail singleton, Django mail to SES). P20 must end with one. First step: fix or bypass the broken kwarg (P20-A2-T1).
3. **`GmailAccount` holds no secret.** It has `credentials_file` (a path) and a daily counter. Mailbox secrets (OAuth token, service-account JSON, SMTP/IMAP password) need a new encrypted store. `services/secret_box.py` (`encrypt`, `decrypt`, `fingerprint`, MultiFernet) already exists and is the right tool. Use it.
4. **Step-up MFA is a no-op while `ADMIN_MFA_REQUIRED` is false** (`users/staff_mfa.py:221`, `views_ai_control.py:36-42`). It has a `force=True` option. Every mailbox-credential endpoint must pass `force=True`, not rely on the flag, or the order's "Super Admin + step-up MFA" rule is not met while the flag is off.
5. **Two overlapping ownership statements in REF_07.** The P19 addendum says P19 owns `ImportBatch`, the Mailbox adapter, Templates/Automations/Approval Center. The P20 and P24 addenda say P20/P24 own them and P19 only consumes. The order (hard rule 1) says one import service, one email system. **Ruling used here: P20/P24 own them; P19 consumes.** The coordinator should state this once in the W1 kickoff so the P19 agent does not build a second copy in W2.
6. **Approvals exist twice already.** `api/ops` has `ApprovalRequest` (kinds: export, refund, role_escalation, other, pricing; page `AdminApprovals.tsx`; pricing kind used by `api/billing/publish.py`). `admin_ai` has `AgentPlan`/`AgentToolCall` (P08, flag-gated). P20 "Approval Center" must extend `ops.ApprovalRequest` with new kinds (`email_send`, `email_batch`, `mailbox_credential`, `import_batch`), not add a third table. Limits found: `kind` is `max_length=20`; `payload` is capped at 16 KB; `ApprovalPolicy.required_approvals > 1` is refused; thresholds are not read anywhere.
7. **Price floor is enforced in more places than `approved_price_points()`.** See P24-A5 below. Promo math also floors at the lowest price point (`apply_discount`), so a free-form 275 EGP course with a 50% code would still sell at 200 EGP. That breaks "full manual control" unless the same switch governs it.
8. **No staging exists** (`P12-SLICE1-PLAN.md` item 8 and owner input O1; `ALL-SLICES-PLAN.md` row P12-S2-T01, "owner host decision", status N). The ADR says "create staging". Rule from P12: do not invent a host. See ADR-T1.
9. **Migration heads on main** (for numbering): core 0006, notifications 0002, analytics 0002, users 0014, payments 0014, admin_ai 0013, ops 0002, programs 0005. Open PRs may already hold the next numbers. The coordinator numbers them; workers must not guess.

---

## 1. What already exists (reuse list)

| Need | Exists on main | Path |
|---|---|---|
| Encrypt secrets at rest | MultiFernet box | `backend/services/secret_box.py` |
| Step-up MFA | `requires_step_up(minutes)`, `StepUpRequired`, `force` | `backend/api/users/staff_mfa.py` |
| AI key vault pattern (write-only, masked, rotate) | `views_ai_control.py` (`CredentialListCreateView`, `CredentialRotateView`, `step_up_ok`) | `backend/api/admin_ai/` |
| Approvals | `ApprovalRequest`, `ApprovalPolicy`, services, list/decide views | `backend/api/ops/` |
| Admin audit | `AdminAuditLog` (P06 columns) | `backend/api/core/` |
| Admin bell / inbox | `AdminNotification`, `AdminInboxView` | `admin_ai/admin_notifications.py`, `views.py` |
| User admin API | list, detail PATCH, stats, timeline, notes, grants, access | `admin_ai/views.py:911-1010`, `views_users.py`, `urls.py:52-60` |
| Learner timeline source | `LearningEvent` (400 d retention, append-only, ids only) | `api/analytics/models.py:66`, `services/learning_events.py` |
| Other activity data | `UserActivity`, `UserLearningStats` (streak, heatmap, preferred hours), `learning.ConceptMastery.last_seen` | `api/analytics/models.py`, `api/learning/models.py` |
| Email log, prefs, quiet hours | `EmailLog`, `NotificationPreference` (quiet hours, `email_promotions` default False) | `api/notifications/models.py` |
| Frequency cap, quiet hours policy | `can_send()` (1 per day, 3 per week from `EmailLog`) | `services/reminder_policy.py` |
| Scheduled email jobs | streak, weekly digest, re-engagement scan | `backend/tasks/notification_tasks.py`, `CRONJOBS` in `config/settings/base.py:581` |
| Background jobs | django-rq (`default` queue), `@job` | `api/core/tasks.py`, `RQ_QUEUES` base.py:919 |
| SES send | Django backend | `services/ses_email_backend.py` |
| Anymail | declared dep (`django-anymail[brevo]`) | `backend/pyproject.toml` |
| Promo engine v2 | `PromoCode`, `PromoRedemption`, quote/hold/redeem/reverse, flag `PROMO_ENGINE_V2` | `api/payments/models.py:779`, `promo.py` |
| Promo batch tools | `generate_batch`, `impact_preview`, staff API, flag `PROMO_BATCH_TOOLS_ENABLED` | `payments/promo_batch.py`, `admin_views_promo.py` |
| Promo UI | `AdminPromoCodes.tsx`, route `/admin/promo-codes` | `frontend/src/pages/` |
| Pricing rules | `pricing.py` (price points, discount floor, FX quotes) | `backend/api/payments/pricing.py` |
| Pricing admin | `AdminPricing.tsx`, `courses/views_pricing_admin.py`, `pricing_ops.py` | |
| Pricing approval | `billing/publish.py` uses `ApprovalRequest(kind="pricing")` | `backend/api/billing/` |
| Entitlements and grants | `entitlements.has/consume/can_access_course`; `FeatureGrant` | `services/entitlements.py`, `admin_ai/models.py:129` |
| Admin shell | `AdminLayout`, `navConfig.ts`, routes in `App.tsx:230-257`, `AdminUserInsights.tsx` | `frontend/src/` |
| Excel read helper | `openpyxl` used under try/except, `django-import-export` declared | `courses/admin.py:1230`, `pyproject.toml` |
| 18+ gate | `UserProfile.age_confirmed_at` | `api/users/models.py:138` |
| Deploy guard | `deploy.sh` needs `DEPLOY_EXPECTED_HOST` equal to `hostname` | `deploy/deploy.sh:226` |

**Not on main (verified by grep):** any heartbeat or presence code; `ImportBatch`; `people_import`; bulk user create; user invite flow; marketing-consent field or model; List-Unsubscribe or unsubscribe link in any send path; outbox table; email template or automation or campaign models; IMAP code; `phonenumbers`, `email-validator`, `imapclient`, `email-reply-parser`, `ics`, `xlrd` as declared dependencies. `openpyxl` is used but is **not declared** in `pyproject.toml` (it may arrive through tablib extras; do not rely on that, declare it).

---

## 2. P24: Admin control

### P24-A1. One Import Service (`services/people_import.py`) — W1

**On main:** nothing for platform users. `AdminUsersView` is GET only (`views.py:911-950`); detail is PATCH only. Parsing helpers: none. Grants: `FeatureGrant` and `entitlements`. Enrol: course enrolment code in `courses` (existing enrol view; call the service function, not the HTTP view).

**Additive migrations:** new app `api/people` (or inside `core`; recommend a new app so migrations do not collide with core). Models: `ImportBatch` (actor, created_at, source_hash, source_kind, counts JSON, status, undo_deadline, error_file ref), `ImportRow` (batch, row_no, raw JSON capped, normalized JSON, status, user FK null, contact FK null), `Contact` (prospect without account: email, name, phone E.164, consent fields, source batch). Consent: `ConsentRecord` (contact or user, purpose, source, timestamp, evidence text). No change to `User`.

**Conflicts and how to avoid:**
- P19 W2 task "roster on the Import Service" must call `people_import.parse/commit(target=...)`, not parse files itself. Put a `target` adapter registry in the service (`users`, `course`, `cohort`, `campaign`) so P19 only registers an adapter.
- Do not create accounts by calling signup serializers (they send verification mail and run age gate). Write one `create_invited_user()` that sets an unusable password, no `age_confirmed_at`, and issues a magic link. The 18+ prompt must show on first login (existing `AgeConfirmPrompt.tsx`; check it triggers for invited users, else add the trigger).
- Undo: must not remove users who logged in. `User.last_login` exists; use it.
- Raw file deletion after processing: store only the hash and parsed rows (capped), delete the upload.
- Large files: use django-rq (`default` queue). Progress in `ImportBatch.counts`.
- Dependencies to add (check publish date is older than 7 days, per repo rule): `openpyxl`, `phonenumbers`, `email-validator`. Drop `.xls` (xlrd) from W1; accept .xlsx and .csv and paste. Add `.xls` later only if the owner needs it (xlrd is old).
- AI column mapping: only through existing `services/ai_service` routing, behind the AI kill switch (`PlatformSettings.ai_enabled`). Mapping suggestions are not required for W1.

| Task | What | Size | Wave |
|---|---|---|---|
| P24-A1-T1 | Models `ImportBatch`, `ImportRow`, `Contact`, `ConsentRecord` + migration + admin read-only + tests | M | W1 |
| P24-A1-T2 | Parser: delimiter and header detection, paste text, CSV, XLSX with sheet pick; column auto-map (rule based) | M | W1 |
| P24-A1-T3 | Normalizers: email, Egyptian phone to E.164, Arabic and English name split, in-file duplicates; fixtures from the spec | M | W1 |
| P24-A1-T4 | Preview API: row status new / existing (email then phone) / duplicate / invalid with reason; inline fix endpoint | M | W1 |
| P24-A1-T5 | Commit API actions 1: create accounts + invite (magic link), create without invite, add as contact | L | W1 |
| P24-A1-T6 | Commit actions 2: enrol (course, bundle), grant package via entitlements, tags, segment. Program and cohort enrolment is P19-A4-T3 only (round 2) | M | W1 |
| P24-A1-T7 | Undo within 24 h, audit entry, error file download, raw-file deletion, background job + progress | M | W1 |
| P24-A1-T8 | Frontend: shared `PeopleImport` component (single form, grid, upload, paste, preview table with inline fix, action picker); mounted in `AdminUsers.tsx` | L | W1 |
| P24-A1-T9 | Mount in course page ("Enrol people") and campaigns ("Audience"). The cohort Roster tab mount is P19-A4-T7 (round 2: one row per piece of work) | M | W3 |
| P24-A1-T10 | Superseded in round 2 by P26-A1-T9 (copilot import tool). Not counted | none | none |
| P24-A1-T11 | Adapter registry and step contract (validate, preview, apply, undo); in P24-A1 PR2; P19-A4-T3 depends on it. Added in round 2 | M | W1 |

**W1 first-PR scope (P24-A1 PR 1):** T1 + T2 + T3 only. Backend only, flag `PEOPLE_IMPORT_ENABLED` (default off), no endpoints beyond a staff-only `POST /api/v1/admin/import/preview/` that parses and returns the normalized rows without writing any user. Tests: parser fixtures (Excel, CSV, messy paste, Arabic names, Egyptian phones, duplicates). No frontend. This lets the 5 parallel W1 agents merge without touching `AdminUsers.tsx` yet. PR 2 = T4 + T5 + T7. PR 3 = T6. PR 4 = T8.

### P24-A2. Users list and bulk actions — W1

**On main:** list with filters in `AdminUsersView.get` (check which filters exist before adding; not read in full), detail PATCH, notes, grants, timeline, access. `users/admin.py` has Django admin actions and `export_as_csv` (`api/core/export.py`). Export approval kind `export` exists in `ops`.

**Additive migrations:** `UserTag` and `UserTagLink` (or a JSON field; prefer tables so segments can query). Source link: `ImportBatch` FK on a new `UserSource` row, not a column on `User`. Segment storage belongs to P20-A1 (see conflict note).

**Conflicts:** saved segments are defined in P20-A1; P24-A2 filters must call the same segment query builder. Build the query builder once in `services/segments.py` (P20-A1-T3) and let A2 import it. If A2 ships first in W1, it ships plain filters and adopts segments afterwards. Bulk export of personal data must create `ApprovalRequest(kind="export")` (kind exists).

| Task | What | Size | Wave |
|---|---|---|---|
| P24-A2-T1 | Tags model + API + tag filter + bulk add/remove | M | W1 |
| P24-A2-T2 | Bulk invite / re-invite, deactivate, enrol/unenrol, grant/revoke (each audited; approval above a threshold via `ops`) | L | W1 |
| P24-A2-T3 | Bulk export CSV/XLSX through approval + audit | M | W1 |
| P24-A2-T4 | Filters: status invited/active/inactive, source, package, tags, last seen, language, consent | M | W1 (after P20-A1-T1 for last seen; else W2) |
| P24-A2-T5 | UI in `AdminUsers.tsx`: selection, bulk bar, profile shows source batch | M | W1 |

### P24-A3. Mailbox pools, roles, schedules — W1 (with P20-A2)

**On main:** `GmailAccount` has `is_active`, `is_primary`, `daily_send_limit`, `sent_today`, `last_used`, `get_available_account()` (round robin by least recently used). No role, scope, schedule, hourly limit, quiet hours or health fields. Nobody calls `get_available_account()`.

**Rule:** P24-A3 adds fields and selection logic on the same model as P20-A2. **One agent builds both** (they are listed together in W1). Split into two agents and the migration will collide.

**Additive migration (core, on `GmailAccount`; keep table and class name):** `kind` (gmail_oauth / gmail_sa / smtp_imap / ses, default gmail_oauth), `capabilities` JSON (send, read, ai_reply), `secret_ciphertext` text blank, `secret_fingerprint` char, `display_name`, `signature_en`, `signature_ar`, `reply_to`, `hourly_send_limit`, `roles` JSON list, `scope` JSON, `schedule` JSON (days, hours, start/end date, quiet hours, tz Africa/Cairo), `warmup` JSON, `paused_until`, `health` JSON, `last_error`, `pool` char blank. All nullable or defaulted. Do not rename the model or table. New table `MailboxThread` (thread key to mailbox, for sticky sender).

**Conflict to avoid:** `email` is `unique=True`. A pool of several sender identities is fine. Two rows for one address (OAuth and SES) is not. Keep unique.

| Task | What | Size | Wave |
|---|---|---|---|
| P24-A3-T1 | Pool selector `services/mailbox_pool.py`: scope match, quota left, health, round robin, sticky thread; pure function + tests | M | W1 |
| P24-A3-T2 | Schedule evaluator (days, hours, dates, quiet hours Africa/Cairo, paused_until, global pause) + tests | M | W1 |
| P24-A3-T3 | Admin page `/admin/ops/mailboxes`: cards, role chips, quota, health, pause/resume, global pause | L | W1 |
| P24-A3-T4 | Scheduled one-off send and recurring series (`ScheduledSend`, `Series` models); drafts to Approval Center | L | W2 (needs outbox P20-A3) |
| P24-A3-T5 | Prospect invitation sequence (+3 d, +7 d, stop), unsubscribe and consent enforcement | M | W2 |
| P24-A3-T6 | Calendar view of scheduled sends | M | W3 |

### P24-A4. Promo codes: switches and control — W1

**On main (more than the order assumes):** bulk generate (`promo_batch.generate_batch`), impact preview, staff API and UI page already exist, behind `PROMO_BATCH_TOOLS_ENABLED` (default off). `PromoCode` has percent/fixed, min amount, total and per-user limits, start/end, `is_active`. The checkout reads `promo_enabled` from `settings.PROMO_ENGINE_V2` in `payment_providers` (`payments/views.py:580-586`).

**Missing:** hide/show per code, scope (product, category, package), first-purchase-only, stacking rules, partner attribution, auto-apply link, soft delete, duplicate, per-product visibility override, reports by code and partner, global switch that is editable in admin (today it is an env flag).

**Additive migration (payments):** `PricingSettings` (already a singleton, `PricingSettings.load()`): add `promo_field_visible` (default True), `enforce_price_points` (default False, see A5). On `PromoCode`: `is_hidden` bool default False, `deleted_at` null, `first_purchase_only` bool, `scope` JSON default `{}`, `stackable` bool default False, `partner` char blank, `is_listed`. New table `PromoVisibilityOverride` (item_type, item_id, visible). All additive.

**Conflicts:**
- `PROMO_ENGINE_V2` is the engine switch; `promo_field_visible` is the display switch. Checkout shows the field only when both are true. Keep both. Do not replace the env flag.
- Legacy `bundles.BundlePromotion` codes: `promo.quote` falls back to them. Hidden/scope rules apply to v2 only; say so in the UI.
- Stacking: engine says "one code per order" (`promo.py` docstring). A stacking rule changes order metadata (`promo_code_id` single). Treat stacking as **W3 or later, owner decision**; W1 ships the field with value "no stacking" only.
- Do not delete codes: `PromoRedemption.promo` is PROTECT. Use `deleted_at`.

| Task | What | Size | Wave |
|---|---|---|---|
| P24-A4-T1 | `promo_field_visible` setting + per-item override + `payment_providers` returns it + checkout hides the field + admin toggle | M | W1 |
| P24-A4-T2 | Hidden codes, soft delete, duplicate, disable (model + admin API + UI) | M | W1 |
| P24-A4-T3 | Scope, first-purchase-only, min amount in `promo.quote` + tests | M | W1 |
| P24-A4-T4 | Auto-apply link `?promo=CODE` (frontend reads it, server still validates) | S | W1 |
| P24-A4-T5 | Partner attribution field + report by code and partner | M | W2 |
| P24-A4-T6 | Stacking rules | M | W3, owner decision first |

**W1 first-PR scope (P24-A4/A5 PR 1):** the switch work only: `PricingSettings.promo_field_visible`, `payment_providers` change, Checkout hide, admin toggle, tests. It touches `payments/views.py`, `payments/models.py` (one migration), `Checkout.tsx`, `AdminPromoCodes.tsx` or `AdminPricing.tsx`. Keep the gate item "hidden globally, shown for one product" for PR 2 (override).

### P24-A5. Free-form prices — W1

**On main, exact enforcement points (all must be handled):**
1. `pricing.validate_course_base_price` (hard error for below min, above max, not in ladder).
2. `pricing.evaluate_course_pricing` → used by `Course.clean` (`courses/models.py:426`), `pricing_ops.py`, `pricing_tiers.py`, `views_pricing_admin.py`. So Django-admin saves and the admin pricing API reject 275.
3. `courses/serializers_pricing.py:147,222` (admin write serializer).
4. `apply_discount` (`pricing.py:211`) floors at `min_course_price()`; used by `promo._discounted` and `bundles/redemption.py`.
5. Checkout (`payments/views.py:237`) already only **logs a warning**, it does not block.
6. Management commands `apply_course_price_tiers`, `sync_exchange_rates` iterate `approved_price_points()` (fine; guidance).
7. Other price fields outside courses: `bundles.Bundle` (minor units), `payments.Plan`, and P13B `billing` packages. Pricing for these is not under `approved_price_points()`.
8. Frontend: `AdminPricing.tsx`, `CoursesTab.tsx`, `lib/pricing.ts` ladder UI.

**Approach (minimum change):** add `PricingSettings.enforce_price_points` default **False**. In `pricing.py` make `validate_course_base_price` call a new `price_band_warning(price)` when the switch is off and still reject non-integers, negatives and missing price (`normalize_whole_price` stays). `evaluate_course_pricing` returns warnings with `severity="warning"` when off. `apply_discount` floors only when the switch is on. Callers that read `issues` as "bad" must distinguish `severity`.

**Conflicts / risks:**
- Existing tests assert hard errors (`payments/test_pricing.py:36-75`, `courses/test_pricing_admin.py`, `courses/test_price_tiers.py`). They must run with the switch ON (`override`), and new tests cover OFF. Do not delete them.
- Decimal rule: "whole EGP only" stays (`fractional_price`). Spec examples (275) are whole. Do not change it without owner ask.
- `Course.clean` is also called by Django-admin and generation flows; a warning must not become an exception.
- Never reprice paid orders: orders already snapshot price (`Order.metadata`, `price_locked_until`, migration 0013). Add a test that changing `Course.price` does not change an existing `Order`.
- "Second approval above X%": reuse `billing/publish.py` + `ApprovalRequest(kind="pricing")`; default OFF.
- Price history: nothing exists for course price. Add `PriceChange` (item_type, item_id, old, new, actor, reason, at). Courses only in W1. Bundles, plans, packages, programs, certificate fee, AI credit packs belong to P13C/P19 W2+ (P13C already owns package price UI; REF_07 says P13C owns "all package/feature/price management"). **Do not build a second price UI for packages in P24.**
- Sale price with schedule, free toggle, "price hidden / contact us", early-bird: new fields on `Course`. Check `Course` first (not read in full here) so existing `pricing_type` values (`free`, `one_time`, `subscription`, `both`) cover "free toggle". Treat the others as W2.

| Task | What | Size | Wave |
|---|---|---|---|
| P24-A5-T1 | `enforce_price_points` setting (default off); `pricing.py` returns warnings; `apply_discount` floor behind switch; keep all old tests under switch ON; add OFF tests incl. 275 EGP | M | W1 |
| P24-A5-T2 | Admin pricing API and `serializers_pricing` accept any whole price when off; response carries `warnings` | M | W1 |
| P24-A5-T3 | Admin UI: outside-band warning, ladder as suggestion, switch in `AdminPricing.tsx` | M | W1 |
| P24-A5-T4 | `PriceChange` history + audit + learner preview EN/AR | M | W1 |
| P24-A5-T5 | Sandbox buy at 275 EGP (test + runbook); payments stay off (`PAYMENTS_ENABLED`) | S | W1 |
| P24-A5-T6 | Sale price schedule, hide-price toggle, early-bird for courses | M | W2 |
| P24-A5-T7 | Same controls for bundles, programs, cohort seat, certificate fee, credit packs (coordinate with P13C and P19) | L | W2 to W4 |
| P24-A5-T8 | Optional second approval above X% | S | W3 |

**W1 first-PR scope (P24-A5 PR 1):** T1 + T2 only. Files: `payments/pricing.py`, `payments/models.py` + one migration (setting; same migration as A4-T1 if the coordinator batches them), `courses/serializers_pricing.py`, `courses/models.py` (clean), tests listed above. Gate proof: unit test that `validate`/`evaluate` accept 275 when off and reject when on.

### P24-A6. Tests and gate — all waves
Parser fixtures, undo, 18+ on invite, pool selection, schedules, promo switches, free-form prices, audit rows. P24 gate item 3 and 4 (mailbox pool, weekly series) need P20 outbox from W2; gate items 1, 2, 5 and 6 are reachable in W1 and W2. Gate item 6 (275 EGP bought in sandbox) needs Mastercard sandbox inputs (P07-S2-T12, owner input). If the adapter is not ready, run the buy through the existing test provider and say so in the report.

---

## 3. P20: Learner Ops and Email Automation

### P20-A1. Learner 360 and live tracking — W1

**On main:** `AdminUserTimelineView` (`views_users.py:59`) and `AdminUserInsights.tsx`; `UserLearningStats`; `LearningEvent` (verbs only attempted/answered/completed/mastered/reviewed/hinted/asked_ai/started_sim/decided; no "page view", no "login"); `UserActivity` (has `login`, `course_view`, `card_complete`, `coach_chat`). No heartbeat, no Redis presence, no `/admin/users/:id` route (only `/admin/users`). `django_rq` implies Redis is available; the cache backend setting was not checked.

**Additive migrations:** `LearnerDailyPresence` (user, date, minutes, first_seen, last_seen, sessions) in `analytics`; `Segment` (name, definition JSON, owner, is_system) and `UserTag` links shared with P24-A2; `LearnerRisk` (user, score, reasons JSON, computed_at) optional W2. No change to `LearningEvent` (do not add verbs; it is append-only, ids-only and has a privacy contract).

**Conflicts:**
- Do not write presence into `LearningEvent` (volume, contract). Use Redis TTL key + daily summary row.
- Heartbeat endpoint must be authenticated, throttled (default throttle gap is open finding F-02; add a scoped throttle), accept no body, and respect the privacy statement (learning activity on USAM only). Update the privacy page text (`PrivacyCenter.tsx`, `LegalCenter.tsx`) in the same PR; legal text is a first-time legal-text hard stop, so it needs the owner. Default taken, owner may change: state the existing 400-day rule only.
- `/admin/users/:id` route: extend `AdminUsers.tsx` or add a new page; reuse `AdminUserInsights.tsx`. P24-A2 touches `AdminUsers.tsx` in the same wave: **assign the 360 page to a new file `AdminLearner360.tsx`** and only add a link from `AdminUsers.tsx`.
- Segments query builder: single module `services/segments.py`, used by P24-A2, P20-A3 automations and campaigns. Build it once here.
- Segments such as "stuck on same card more than N days" need card-level progress data. Check `courses` progress model before promising. Items with no data source go to the owner as "not available yet".
- Time zone: store UTC, display Africa/Cairo.

| Task | What | Size | Wave |
|---|---|---|---|
| P20-A1-T1 | Heartbeat endpoint + Redis TTL (about 120 s) + daily summary job + feature key `ops.live_tracking` + flag | M | W1 |
| P20-A1-T2 | Frontend heartbeat hook (visible tab, 60 s, stops on logout) | S | W1 |
| P20-A1-T3 | `services/segments.py` + `Segment` model + 8 system segments with data (never activated, inactive 3/7/14/30, near completion, completed no certificate, by course/package/language) | L | W1 |
| P20-A1-T4 | Admin "Live now" API + page (online count, list, filter) | M | W1 |
| P20-A1-T5 | Learner 360 API: profile, package, purchases, enrolments with progress, streak, mastery, timeline (reuse `AdminUserTimelineView` source), notes, grants | L | W1 |
| P20-A1-T6 | Learner 360 page `/admin/users/:id` (`AdminLearner360.tsx`), route + nav | L | W1 |
| P20-A1-T7 | Remaining segments (stuck, payment failed, abandoned checkout via `payments/funnel.py`, low quiz, missed sessions via programs) | L | W2 |
| P20-A1-T8 | Funnels and hour/day heatmap | M | W2 |
| P20-A1-T9 | Communication timeline entries (needs outbox and inbox data) | M | W2 (outbound), W5 (inbound) |
| P20-A1-T10 | At-risk score | M | W3 |
| P20-A1-T11 | Privacy page text + retention statement | S | W1, owner reviews text |

**W1 first-PR scope (P20-A1 PR 1):** T1 + T2 + T4 backend half: heartbeat endpoint, Redis presence, daily summary model + migration, "online now" API, hook, tests (TTL accuracy with a fake clock, auth required, throttle). Flag `OPS_LIVE_TRACKING_ENABLED` default off. No page yet. PR 2 = T3. PR 3 = T5 + T6.

### P20-A2. Mailboxes (provider-agnostic) — W1 (same agent as P24-A3)

**On main:** see finding 1 to 3. OAuth flow code: `GmailEmailService._authenticate` uses `InstalledAppFlow.run_local_server`, which cannot run on a server. A web OAuth flow (redirect URI, state, callback) is **not** present. Google libraries are declared (`google-auth`, `google-auth-oauthlib`, `google-api-python-client`).

**Additive migration:** same fields as P24-A3 on `GmailAccount`. New `MailboxEvent` (mailbox, kind, detail, at) for health history. Secrets only in `secret_ciphertext` (via `secret_box`).

**Conflicts / rules:**
- Adapters (one interface `send(message) / fetch(since) / health()`): `GmailOAuthAdapter`, `GmailServiceAccountAdapter` (domain-wide delegation, scope `gmail.send` only in W1), `SmtpAdapter`, `SesAdapter`. IMAP read is W5. Existing `GmailEmailService` stays as the OAuth adapter body, **refactored to take credentials from the row**, not the file. The file-token path stays as a fallback while any `GmailAccount` row has `credentials_file` and no ciphertext.
- Credentials never returned or logged: copy the AI vault view pattern (`CredentialListCreateView`) and its leak tests (`tests_leak_sweep.py`, `tests_vault_admin.py`). Add a grep test over serializers and logs.
- Credential change = Super Admin + `requires_step_up(force=True)` + reason + `AdminAuditLog` + alert email (to owner, through the SES path, not through the mailbox being changed).
- Service-account JSON upload: validate it is a service-account file, store ciphertext, show the fingerprint only. Show the Workspace admin checklist. Needs the owner's Workspace admin; mark as owner input.
- DNS check (SPF/DKIM/DMARC): read-only, use `dnspython` (check it is installed; not in `pyproject.toml`; else `socket` cannot do TXT). New dependency, small.
- Retire the duplicate: `NotificationService.send_email_with_retry` must route through the pool/adapter. This is P20-A3-T1 (outbox) in W2; in W1 only fix the kwarg bug so existing tasks stop failing silently.

| Task | What | Size | Wave |
|---|---|---|---|
| P20-A2-T1 | Fix `html=` vs `html_body` bug and add a test that `send_email_with_retry` reaches `send_email`; log a clear failure | S | W1 (do first, own tiny PR) |
| P20-A2-T2 | Model fields + migration + secret handling (encrypt, fingerprint, never returned) + step-up/audit on writes | L | W1 |
| P20-A2-T3 | Adapter interface + Gmail OAuth (web flow with state) + SMTP + SES adapters + "Send test" | L | W1 |
| P20-A2-T4 | Service-account JSON upload + delegation adapter + checklist text | M | W1 |
| P20-A2-T5 | Add-mailbox UI (4 methods), capability toggles, signature EN/AR, limits, disable, rotate | L | W1 |
| P20-A2-T6 | Health: bounces/complaints (SES SNS or anymail webhook), auth errors; DNS checker page | M | W2 |
| P20-A2-T7 | Feature key `ops.mailboxes_max` via P13B | S | W2 |

**W1 first-PR scope (P20-A2 PR 1):** T1 only (bug fix + test). It is independent, safe, and unblocks real sending of existing notification tasks. Check that `EMAIL_BACKEND`/Gmail singleton path really is what production uses before turning email tasks on (`email_automation_enabled` is read in `notification_tasks.py:206,243,276`); report the finding to the owner. **Round 2 merge rule:** the T1 PR merges only with `PlatformSettings.email_automation_enabled` confirmed OFF on live, recorded in the PR body, because the fix makes the existing notification jobs send. Gmail sending also needs the token file on the server. Streak, digest and re-engagement mails have no unsubscribe, consent or send mode until W2 (P20-A3-T3, P20-A5-T1), so they stay off until then. PR 2 = T2 (model, secrets, tests). PR 3 = T3. PR 4 = T4 + T5.

### P20-A3. Templates, campaigns, automations, outbox — W2

**On main:** `EmailLog` (user, type, subject, recipient, status, provider_id, timestamps); email types do not include category or mailbox or template version; `NotificationPreference`; `reminder_policy.can_send`; Python-level templates (Django templates for emails under `templates/`, not read). django-rq worker unit exists (`deploy/systemd/eusam-rq-worker.service`). No unsubscribe, no outbox, no idempotency.

**Additive migrations:** `EmailTemplate` + `EmailTemplateVersion` (key, category, language JSON, variables), `Automation` (trigger, conditions JSON, wait, template, mode, enabled, freq_cap), `AutomationRun` (idempotency key unique), `Campaign`, `Outbox` (idempotency_key unique, status, mailbox FK null, template version, to, payload, attempts, next_attempt_at, error), `Unsubscribe` (email, category, at, token). `EmailLog` additive columns: `outbox` FK null, `mailbox` FK null, `category`, `direction`. Do not rewrite old rows.

**Conflicts:**
- `reminder_policy.can_send` caps at 1/day, 3/week from `EmailLog`: reuse it as the per-learner cap, extended with per-automation cap. Do not write a second counter.
- `NotificationPreference.email_promotions` default False: treat as consent proxy for marketing only until `ConsentRecord` (P24-A1-T1) exists; then require the record.
- Existing `scheduled_*` jobs in `notification_tasks.py` send without outbox. Move them onto the outbox one by one behind a flag; **do not delete them** (order rule: extend, never delete). Keep the old function names as thin callers.
- Outbox workers must not double send: unique idempotency key plus `select_for_update(skip_locked=True)`; test retry path.
- List-Unsubscribe header (and one-click POST) needs a public endpoint with a signed token. Public endpoint = abuse surface: throttle and signed token only. Transactional is exempt.
- Template rendering: Django template engine in sandbox mode (restricted variables only); admin-authored HTML must not execute arbitrary template tags. Use `string.Template`-style variables or a restricted renderer; escape by default. RTL: `dir="rtl"` wrapper per language.
- AI "draft this template": through `ai_service` and the AI switch; output is a draft only (order rule 6).

| Task | What | Size | Wave |
|---|---|---|---|
| P20-A3-T1 | `Outbox` + worker + retry/back-off + idempotency + per-mailbox throttle + quiet hours; `send_via_outbox()` single entry point; make `NotificationService` and `send_email_in_background` call it | L | W2 |
| P20-A3-T2 | Templates + versions + EN/AR + preview + restricted renderer | L | W2 |
| P20-A3-T3 | Unsubscribe endpoint + List-Unsubscribe headers + `Unsubscribe` honoured by outbox | M | W2 |
| P20-A3-T4 | Automation engine (trigger, conditions, wait, action, frequency cap) + 6 seeds: welcome, not activated 48 h / 5 d, inactive 3/7/14 | L | W2 |
| P20-A3-T5 | Remaining seed automations (stuck, streak, near completion, completion, deadline, graded, session reminders + .ics, payment failed, abandoned checkout, weekly digest); several depend on P19 | L | W3 |
| P20-A3-T6 | Manual campaigns: segment → template → mailbox → schedule → approval → report | L | W2 |
| P20-A3-T7 | AI template drafting | M | W3 |
| P20-A3-T8 | Bounce/complaint processing into `EmailLog` and `Unsubscribe` | M | W2 |

### P20-A4. Inbox reading and AI replies — W5

**On main:** `AdminInbox.tsx` and `AdminInboxView` are the **admin notification inbox** (`AdminNotification`), not a mail inbox. Extending the same page with mail is a naming collision. **Recommendation:** new route `/admin/ops/inbox` (mail), keep `/admin/inbox` as is, and add a link between them. KB retrieval exists (`services/kb_retrieval.py`), `ai_service`, quality gates (`quality_bar.py`).

**Additive migrations:** `InboundMessage` (mailbox, message id unique, thread, learner FK null, category, body stripped, received_at, status), `ReplyDraft` (message, text, confidence, sources JSON, status, approved_by, edit_diff), `FaqEntry`.

**Conflicts / rules:**
- Untrusted content: inbound mail is untrusted input. The AI draft step must use the existing untrusted fence (`services/agent_tools/untrusted.py`, `tests_untrusted_fence.py`) and must have **no tools**. Order rule 7: untrusted content cannot trigger tools.
- Forbidden auto categories (payments, refunds, grade disputes, complaints, legal, deletion, self-harm, sponsors) enforced in code, not in the prompt: the send path refuses `mode=auto` for these categories, with a test.
- Needs `gmail.modify` scope (a wider OAuth scope than W1). Owner re-consent. Mark owner input. IMAP via `imapclient` (new dependency).
- Email attachments as submissions: needs P19 submission model; stay offline-cohort only, W5+.

| Task | What | Size | Wave |
|---|---|---|---|
| P20-A4-T1 | Fetch (Gmail API and IMAP), dedupe, quote stripping (`email-reply-parser`), link to learner by address | L | W5 |
| P20-A4-T2 | Classifier (AI, with rule overrides for forbidden categories) | M | W5 |
| P20-A4-T3 | Grounded draft with sources and confidence; FAQ library | L | W5 |
| P20-A4-T4 | Inbox UI: unified list, draft approve/edit/reject, assign, SLA | L | W5 |
| P20-A4-T5 | Edit-diff feedback into FAQ | M | W5 |

### P20-A5. Send modes and Approval Center — W2

**On main:** `ops.ApprovalRequest` + `AdminApprovals.tsx` (see finding 6). `AdminNotification` for the owner digest.

**Additive migration:** `ops.ApprovalRequest.kind` choices (state-only migration; DB column is varchar, but `max_length=20` limits names to 20 chars: use `email_send`, `email_batch`, `mailbox_cred`, `import_batch`); a `SendMode` setting per template/automation/category (`off`, `draft_only`, `approve_each`, `approve_batch`, `auto`); `MailPause` singleton (global) plus the mailbox `paused_until`.

**Conflicts:** payload 16 KB cap means a batch approval stores a reference to the `Campaign`/`Outbox` ids, not recipients. Self-approval: the order forbids; `ops` has self-approval tests (`ApprovalApiTests`), reuse. `approved batch` execution must run through the outbox with the same idempotency keys (approval does not send; it releases).

| Task | What | Size | Wave |
|---|---|---|---|
| P20-A5-T1 | New approval kinds + `SendMode` resolver (hard-coded deny list for money, disputes, complaints, legal, sponsors) + tests | M | W2 |
| P20-A5-T2 | Approval Center UI: pending drafts, batch approve, history ("last 50 approved without edit") | L | W2 |
| P20-A5-T3 | Global and per-mailbox pause; daily owner digest | M | W2 |

### P20-A6. AI assessments with hidden keys — W3

**On main:** `services/assessment_generator.py`, `services/card_grading.py`, `practice_graders.py`, answer-key protections from P02 (hint leak noted in P03 plan). Program-scoped assignment and submission models belong to P19 (not on main: `programs/models.py` has no Assignment/Submission; confirm before building).

**Conflicts:** do not create a second assessment model; extend P02/P14 item records with a `visibility` and `release` field (additive) and let P19 add its own program assignment that points to the same item. Answer keys: server-only, tests that every learner serializer omits `answer_key`, `model_solution`, `rubric` (reuse P02 leak-sweep style tests). Grade rows need source, model, approver (use `AIUsageLog` for model).

| Task | What | Size | Wave |
|---|---|---|---|
| P20-A6-T1 | Visibility and release fields on assessment items (additive) + serializer enforcement + leak tests | L | W3 |
| P20-A6-T2 | Generator from objectives with key, solution, rubric (through P16 quality gate) | L | W3 |
| P20-A6-T3 | AI rubric grading with evidence quotes, mode `ai_suggest_then_human` | L | W3 |
| P20-A6-T4 | Feedback send via outbox (`after_grading`, `after_deadline`, `manual`) | M | W3 (needs W2 outbox) |
| P20-A6-T5 | Admin "Assessments (cross-content)" page | M | W3 |

### P20-A7. Admin control and nav — W1 skeleton, grows each wave
Add a "Learner Ops" group in `frontend/src/admin/design/navConfig.ts` (test `navConfig.test.tsx` exists, update it). Each page gets i18n EN and AR keys (parity test `i18n/parity.test.ts` and `usedKeys.test.ts` will fail otherwise) and respects the RTL guard (`test/rtl-guard.test.ts`). Feature keys `ops.*`, `assess.*` registered via P13B (`billing` app) as admin capabilities; use `admin_ai.FeatureFlag` kill switches for rollout. **Task P20-A7-T1 (S, W1):** nav group + route placeholders gated by flags so each agent adds only its own line. Merge conflict risk is highest here (navConfig.ts, App.tsx): the coordinator should land this skeleton first.

### P20-A8. Tests and gates — each wave
Presence TTL, segments, automation idempotency, secret leak grep, service-account file encrypted, forbidden-category refusal, answer-key leak, EN/AR RTL render, outbox retry. P20 gate item 1 (two mailboxes) needs owner action (OAuth sign-in, Workspace admin for JSON).

---

## 4. ADR Education OS

The ADR is a decision record, not code. Its code consequences:

| Item | On main | Task | Size | Wave |
|---|---|---|---|---|
| Staging environment | None. `deploy.sh` is host-guarded by `DEPLOY_EXPECTED_HOST`; `docker-compose.yml` and `backend/Dockerfile` exist; ADRs P09-002/004 and P12 wait for it; plan row `P12-S2-T01` already exists (owner host decision) | ADR-T1 | M (docs + config), L if the host is provisioned | W1 |
| Licence scanning + SBOM in CI | `.github/workflows/ci.yml` exists | ADR-T2 | M | W5 |
| Outbox pattern | none | = P20-A3-T1 | | W2 |
| Optional Langfuse | none; `AIUsageLog` exists | ADR-T3 | M | after W5, optional |
| Valkey evaluation | Redis in use | ADR-T4 | S | at next Redis upgrade |
| Encrypted backups + restore test | `deploy/backup_restore_drill.sh`, `docs/ops/BACKUP_RESTORE_DRILL.md` exist | none new (P12) | | |

**ADR-T1 rule added in round 2:** a staging migration is never run on the production Postgres instance. Until a staging host exists, constraint swaps and other non-additive migrations are tested only on a restored dump in a throwaway container. This is also a done-condition of P19-A1-T1.

**ADR-T1 (staging), W1 scope:** this is the one place where the order and an earlier rule disagree. The order says "create staging". `P12-SLICE1-PLAN.md` item 60 says "do not invent one" and open input O1 asks the owner for a host. Creating a server spends money outside approved accounts (hard stop 5 of the standing approval). **Recommendation, default taken, owner may change:** W1 delivers everything that needs no new server: (a) `docs/runbooks/staging.md` and `deploy/staging.env.example` with names only; (b) a staging mode in `deploy.sh` that refuses to run with production names (reuses `DEPLOY_EXPECTED_HOST`); (c) a separate database name and flags-off defaults; (d) a smoke script reuse of `scripts/post_deploy_verify.sh`. Provisioning the host waits for the owner (P12-S2-T01 stays N). Without a staging host, W1 slices that add migrations (almost all of them) run only on CI and a copy of the production dump, which is a risk (see section 5).

**ADR conflicts with the packs:** the decision table says P19 consumes P20; REF_07 P19 addendum says otherwise (finding 5). The ADR says `Moodle`, `Keycloak`, `LiteLLM`, `BullMQ`, `Temporal` are rejected; no code on main uses them (not grepped for each name; no dependency in `pyproject.toml`). No code change.

---

## 5. W1 summary: who starts what, and exact first PRs

| Agent | Package | First PR (merge order) | Main files | Migration? |
|---|---|---|---|---|
| W1-a | P24 A1 + A2 | PR1 parser + normalizers + preview endpoint, flag off (P24-A1-T1..T3) | new `services/people_import.py`, new `api/people/` | yes (`people`, new app) |
| W1-b | P24 A4 + A5 | PR1 `enforce_price_points` OFF + free-form price in `pricing.py`, serializers, `Course.clean` (P24-A5-T1, T2); PR2 promo field switch (A4-T1) | `payments/pricing.py`, `payments/models.py`, `courses/serializers_pricing.py`, `courses/models.py`, `payments/views.py` | yes (payments, `PricingSettings`) |
| W1-c | P20 A1 | PR1 heartbeat + Redis presence + daily summary + online-now API, flag off (P20-A1-T1, T2, T4 backend) | new `api/analytics` views, `services/presence.py`, frontend hook | yes (analytics) |
| W1-d | P20 A2 + P24 A3 | PR1 bug fix only (P20-A2-T1); then PR2 model + secrets (A2-T2) | `services/notification_service.py`, `services/email_service.py`, `api/core/models.py` | yes (core) from PR2 |
| W1-e | ADR staging | PR1 docs + `deploy/staging.env.example` + staging guard in `deploy.sh` (ADR-T1) | `docs/runbooks/`, `deploy/` | no |
| Coordinator | skeleton | P20-A7-T1 nav group + routes, before W1-a/c/d frontend work | `navConfig.ts`, `App.tsx` | no |

**Merge/order rules for W1:**
- Coordinator numbers migrations: core, payments, analytics, people. Only W1-b (payments), W1-c (analytics), W1-d (core), W1-a (new app) add migrations, in different apps, so order matters little. If two PRs touch the same app, the later one merges main in first (no rebase).
- W1-d PR1 (bug fix) can merge immediately; it is also the evidence for the "one email system" claim.
- Hard-stop checks: ADR-T1 host is a spend decision. Legal text in P20-A1-T11 needs owner review. Service-account JSON and `gmail.modify` need owner Workspace admin.

---

## 6. Risks

1. **Price rule loosening can sell below the intended floor.** With the switch OFF there is no floor, even for promo codes. A mistyped price of 20 EGP sells at 20 EGP. Mitigation: warning band in the UI and a confirm step for prices below the old minimum; `enforce_price_points` can be turned ON without a deploy (setting, not env).
2. **Silent email outage today.** Finding 2: existing notification emails fail in code. Turning on `email_automation_enabled` or the W2 automations before the W1 fix and a real test send gives false "sent" in logs. Check live `EmailLog` status counts (read-only) before claiming anything works.
3. **Sending reputation.** New mailboxes sending bulk mail without warm-up, SPF/DKIM/DMARC, unsubscribe and consent can get the domain blocked. Marketing sends are held until `ConsentRecord` and unsubscribe exist (W2 T3). Egyptian PDPL legal review is still open (LAUNCH_STATE).
4. **Secrets.** Service-account JSON and SMTP passwords are high-value. Vault pattern, step-up with `force=True`, grep tests, no secret in audit text, no value in logs. The key for `secret_box` must be set in the environment (name only here); if it is missing, the endpoints must fail closed, not store plaintext.
5. **Presence privacy and load.** A 60 s heartbeat from every tab is write traffic; Redis TTL keeps it off Postgres. The default throttle gap (F-02) means the endpoint needs its own limit. Legal text must be approved.
6. **Import abuse and PII.** Spreadsheets hold personal data; undo leaves logged-in users; invitations send real emails. Rate limit invitations, require approval above a size, delete the raw file, cap rows per batch (suggest 2000 for W1; default taken, owner may change).
7. **Migrations without staging.** Most W1 slices add migrations; there is no staging host. Each needs an up, down, up check on Postgres in CI and a dry run on a restored dump (ADR-P03-001 and P18 plan already ask for this).
8. **Merge conflicts on shared files:** `navConfig.ts`, `App.tsx`, `AdminUsers.tsx`, `pricing.py`, `payments/models.py`, `api/core/models.py`, `en.json`/`ar.json`. Assign per the ownership list below.
9. **Memory on the build host** is tight (repo rules): one heavy test run at a time per agent.
10. **Approval table limits** (`kind` max 20 chars, 16 KB payload, single approver) shape the Approval Center; changing them is a migration on a live table.
11. **Stacking promo codes** conflicts with the engine's one-code-per-order design; left for the owner.
12. **Sandbox buy at 275 EGP** depends on Mastercard sandbox inputs (`PAYMENTS_ENABLED` stays off, hard stop); the gate may need to be run with the test provider.

---

## 7. File ownership (one owner per file in W1; others consume)

| Owner | Files / areas |
|---|---|
| P24-A1/A2 (W1-a) | `backend/services/people_import.py`; new `backend/api/people/`; `frontend/src/pages/AdminUsers.tsx`; new `frontend/src/components/admin/PeopleImport*.tsx`; `admin_ai/views.py` `AdminUsersView` list filters (only the filter block) |
| P24-A4/A5 (W1-b) | `backend/api/payments/pricing.py`, `payments/promo.py`, `payments/models.py` (PricingSettings, PromoCode fields), `payments/admin_views_promo.py`, `payments/views.py` (`payment_providers`), `courses/serializers_pricing.py`, `courses/pricing_ops.py`, `courses/pricing_tiers.py`, `frontend/src/pages/AdminPromoCodes.tsx`, `AdminPricing.tsx`, `components/admin-pricing/*`, `Checkout.tsx`, `lib/pricing.ts`. `bundles/redemption.py` only to adjust the discount floor call |
| P20-A1 (W1-c) | new `backend/services/presence.py`, `services/segments.py`; `backend/api/analytics/` (new models, views); `admin_ai/views_users.py` (timeline reuse, read only); new `frontend/src/pages/AdminLearner360.tsx`, `AdminLiveNow.tsx`, `hooks/useHeartbeat.ts` |
| P20-A2 + P24-A3 (W1-d) | `backend/api/core/models.py` (`GmailAccount`), `core/admin.py`, new `backend/services/mailbox/`, `services/email_service.py`, `services/notification_service.py`, `services/ses_email_backend.py`, `services/mailbox_pool.py`, new `admin_ai` or `core` views for mailboxes, `frontend/src/pages/AdminMailboxes.tsx`, `AdminIntegrations.tsx` (link only) |
| ADR-T1 (W1-e) | `deploy/`, `docker-compose.yml` (staging override only, new file), `docs/runbooks/staging.md` |
| Coordinator | `frontend/src/admin/design/navConfig.ts`, `frontend/src/App.tsx` routes, `i18n/en.json` and `ar.json` conflict resolution, migration numbering, `ALL-SLICES-PLAN.md`, `PROGRESS.md`, `ops.ApprovalRequest` kind list (single edit in W2) |
| W2 P20-A3/A5 | new `backend/api/mailops/` (templates, automations, outbox, campaigns, unsubscribe), `ops/models.py` kinds, `tasks/notification_tasks.py` (thin wrappers only), `reminder_policy.py` |
| P19 (consumer) | calls `people_import` adapters and the outbox; **must not** create its own `ImportBatch`, mailbox adapter, templates or approval table |
| P26 (consumer) | wraps `people_import`, outbox send, price and promo services as tools; never a parallel pipeline |

---

## 8. Not checked

- `REF_01_GLOBAL_RULES.md` and `REF_P13B_ENTITLEMENT_ENGINE.md` were not read for this file; P13B feature-key registration (`ops.*`, `assess.*`) is described from REF_07 and the `billing` app listing only, not from the registry code.
- `AdminUsersView.get` filters, `AdminUsers.tsx`, `AdminPromoCodes.tsx`, `Checkout.tsx`, `AdminInbox.tsx` bodies, the `Course` model price fields, `bundles.Bundle` price fields and the course progress models (needed for "stuck" segments) were not read in full.
- Whether Redis is the Django cache backend (needed for presence TTL) was not checked.
- No test, migration or build was run. Open PRs and their migration numbers were not read (no network).
- `dnspython`, `tablib[xlsx]` and `email-validator` availability in the lockfile was not checked beyond `pyproject.toml`.
- Licences of the optional libraries were not verified (the order says verify at adoption).
