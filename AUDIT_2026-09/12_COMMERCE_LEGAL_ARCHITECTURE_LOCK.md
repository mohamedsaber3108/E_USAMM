# USAM Commerce + Legal/Privacy/Consent — Architecture Lock

> **Status:** Architecture-lock gate. Grounded in the ACTUAL codebase + both master specs
> (`USAM_MASTER_PLATFORM_COMMERCE_IMPLEMENTATION.md`, `USAM_LEGAL_PRIVACY_CONSENT_IMPLEMENTATION.md`).
> No implementation has started. Everything below maps to real repo apps/models/services.
> Anything unresolvable without owner/legal/provider input is marked
> `REQUIRES CONFIGURATION` / `REQUIRES LEGAL REVIEW` / `REQUIRES PAYMENT PROVIDER CONFIRMATION`.

---

## 0. Scope reconciliation (both specs vs reality)

The Commerce spec is a **platform-wide** directive (audience workspaces, Arabic engine, simulation
upgrade, content enrichment, practice, UI libraries, AND commerce). Much of it is **already done or
in-progress** in this repo from prior sessions (audience `/solutions` pages, Masar redesign, Practice,
card visual elements, bilingual engine, Explore page). This Architecture Lock focuses on the parts
that are the actual intent of THIS directive and are **missing/incomplete**:

**Commerce core:** currency/Money layer, refunds, ledger, reconciliation, subscriptions, financial
RBAC, admin finance center, provider adapter hardening (Bank of Alexandria-ready), idempotency,
webhook replay protection, platform transaction references.

**Legal/Privacy/Consent:** everything (policies, versioning, acceptance, consent, cookie CMS,
privacy center, privacy requests, retention, processor inventory, audit log, admin legal center).

Out of scope for this lock (already addressed or separate directives): audience workspace identity
re-architecture (large, and the current `User` + enrollment model works), simulation engine rebuild,
content-generation pipeline. These are noted in §34 as deferred with rationale.

---

## 1. Verified current-state architecture

**Backend (Django 5.2 / DRF):** apps under `backend/api/*`. Relevant to this work:
- `api.payments` — `Order`, `Transaction`, provider-agnostic `gateways.py` (`get_gateway`,
  `available_providers`; ManualGateway live, Stripe/Paymob/Fawry stubs), `views.py` (checkout,
  webhook, orders, staff confirm), serializers, migration 0001.
- `api.core.engines.event_bus.EventBus` — already emits `order.paid`. **Reuse as the event spine.**
- `api.notifications` — notification infra. **Reuse for payment/refund/legal notices.**
- `api.analytics` — activity/metrics. **Reuse for commerce analytics.**
- `api.users` — `User` (email login), `UserProfile` (prefs incl. language). **Extend for consent/marketing prefs.**
- `api.admin_ai` + `django-unfold` admin — admin shell. **Reuse for finance + legal admin.**
- Settings: `config/settings/{base,dev,production}.py`; secrets via env + `boto3` already present.

**Frontend (React/Vite/TS):** routes in `App.tsx`; `ProtectedRoute`/`AdminRoute`; i18n EN/AR
(`i18n/{en,ar}.json`) with RTL; shadcn/Radix UI; `SEO`, `Footer`, `Navbar`; `safeRedirect` (new).
No legal/consent/cookie/privacy UI exists.

**Money handling today:** `Order.amount`/`Transaction.amount` are `DecimalField` (decimal-safe — good),
`currency` CharField default `EGP`, `CURRENCY_CHOICES=[EGP,USD]`. No Money type, no minor units, no
base/display/settlement distinction, no FX.

---

## 2–12. Combined gap analysis + disposition

| # | Area | Classification | Disposition |
|---|---|---|---|
| 1 | `Order` model | EXISTS, WORKS | **PRESERVE + EXTEND** (add platform ref, idempotency key, richer status enum) |
| 2 | `Transaction` model | EXISTS, WORKS | **PRESERVE** (becomes a `PaymentAttempt`-equivalent; keep) |
| 3 | Gateway abstraction | EXISTS, WORKS | **PRESERVE + EXTEND** (add refund/status/void methods to the base interface) |
| 4 | Provider stubs | EXISTS (stubs) | **EXTEND** (keep stubs; add BankOfAlexandria adapter slot — config-driven, no hardcoding) |
| 5 | Server-side price resolution | EXISTS, WORKS | **PRESERVE + EXTEND** (add currency + coupon + tax verification server-side) |
| 6 | `mark_paid` idempotency | EXISTS, WORKS | **PRESERVE** (extend to post ledger entries) |
| 7 | EventBus | EXISTS, WORKS | **PRESERVE + EXTEND** (standardize `payment.*`, `refund.*`, `subscription.*`, `consent.*` events) |
| 8 | Checkout idempotency key | MISSING | **BUILD** (idempotency store keyed by client key + order) |
| 9 | Webhook replay protection | MISSING | **BUILD** (`WebhookEvent` dedup table + signature + timestamp window) |
| 10 | Currency/Money layer | INCOMPLETE | **BUILD** (central `money.py` — minor units, EGP base, multi-currency-ready) |
| 11 | Refund lifecycle | MISSING | **BUILD** (`Refund` model + state machine + provider call + ledger + notify) |
| 12 | Ledger | MISSING | **BUILD** (lightweight in-DB double-entry; see §19 — not Blnk/Formance) |
| 13 | Reconciliation | MISSING | **BUILD** (`ReconciliationRecord` + admin review; manual import first) |
| 14 | Subscriptions/billing | MISSING | **BUILD minimal** (Plan/Subscription; NOT Kill Bill; see §21) |
| 15 | Financial RBAC | MISSING | **BUILD** (permission flags: payment.view/refund, refund.approve, pricing.edit, …) |
| 16 | Payment analytics | MISSING | **BUILD** (aggregate views reusing `api.analytics` patterns) |
| 17 | Admin finance center | MISSING | **BUILD** (frontend + endpoints; reuse unfold/admin API pattern) |
| 18 | Legal: policies/versioning | MISSING | **BUILD** (`api.legal`: Policy/PolicyVersion/Acceptance) |
| 19 | Consent records | MISSING | **BUILD** (`ConsentRecord`, purposes) |
| 20 | Cookie CMS | MISSING | **BUILD** (categories + definitions + consent; frontend gating) |
| 21 | Privacy center + requests | MISSING | **BUILD** (`PrivacyRequest` + workflow; settings UI) |
| 22 | Legal/finance audit log | PARTIAL (ad-hoc) | **BUILD unified** `FinancialAuditLog` + `LegalAuditLog` (or one `AuditLog` with domain) |
| 23 | Marketing/comm prefs | MISSING | **EXTEND `UserProfile`** (granular email prefs) |

**Duplication risk resolved:** do **not** create a second payments app, a second event system, a
second notification system, or a second admin shell. New legal work goes in **one new app `api.legal`**
(no equivalent exists — justified). Commerce extensions go **inside `api.payments`** (+ a small
`api.commerce` only if ledger/subscription warrant separation — decided: keep in `api.payments` with
submodules to avoid app sprawl).

---

## 13. Database architecture (new/changed)

**`api.payments` (extend):**
- `Order` += `platform_code` (default from `PLATFORM_CODE` setting), `reference` (human `C-PAY-…`),
  `idempotency_key` (unique, nullable), expanded `status` choices (created/pending/authorized/
  requires_action/processing/paid/failed/cancelled/expired/partially_refunded/refunded/disputed),
  `amount_minor` (int) + `currency` kept; `base_amount_minor`/`base_currency` for reporting.
- `Refund` (NEW): FK order, amount_minor, currency, reason, status
  (requested/approved/rejected/processing/completed/failed), provider_refund_id, requested_by,
  approved_by, notes, status history (JSON), timestamps.
- `WebhookEvent` (NEW): provider, event_id (unique), signature_valid, received_at, payload_hash,
  processed flag — replay protection + idempotency.
- `LedgerEntry` (NEW): double-entry postings (account, debit_minor, credit_minor, currency,
  reference, platform_code, order/refund FK, immutable, created_at). Balances are DERIVED, never edited.
- `ReconciliationRecord` (NEW): provider_ref, internal_ref, status (matched/unmatched/discrepancy),
  amounts, notes, resolved_by.
- `Plan` + `Subscription` (NEW, minimal): plan (interval/price/currency), subscription (user, plan,
  status active/trialing/past_due/cancelled/expired, current_period_end, cancel_at_period_end).

**`api.legal` (NEW app):**
- `Policy` (type, slug), `PolicyVersion` (policy, language, jurisdiction, audience, version,
  effective_date, status draft/current/retired, material_change, requires_reacceptance, body/url),
  `UserPolicyAcceptance` (user, policy_version, accepted_at, method, jurisdiction).
- `ConsentPurpose` + `ConsentRecord` (user, purpose, status granted/withdrawn, version, timestamps).
- `CookieCategory` (necessary/preferences/analytics/marketing), `CookieDefinition`, `CookieConsent`
  (user-or-anon-id, category choices, version, timestamp).
- `PrivacyRequest` (user, type access/correction/deletion/export/withdrawal/complaint, status,
  assignee, due_date, notes) + `PrivacyRequestEvent`.
- `Processor` (subprocessor inventory), `DataRetentionRule` (reference/config, not auto-enforced).
- `LegalAuditLog` (actor, action, target, before/after, reason, ts).

**`api.users` (extend):** `UserProfile` += `marketing_opt_in` (bool, default False),
`comm_prefs` (JSON granular), optionally `country`/`jurisdiction` (for policy routing).

---

## 14. Migration sequence (dependency-ordered)

1. `payments`: Money/currency fields + platform_code/reference/idempotency + status enum (data-safe,
   additive; backfill `amount_minor` from `amount`).
2. `payments`: `WebhookEvent`.
3. `payments`: `LedgerEntry` + post historical `paid` orders as opening entries (idempotent backfill).
4. `payments`: `Refund`.
5. `payments`: `ReconciliationRecord`.
6. `payments`: `Plan` + `Subscription`.
7. `legal` 0001: Policy/PolicyVersion/UserPolicyAcceptance/ConsentPurpose/ConsentRecord/
   CookieCategory/CookieDefinition/CookieConsent/PrivacyRequest(+Event)/Processor/
   DataRetentionRule/LegalAuditLog.
8. `legal` 0002 (data): seed CookieCategory rows + ConsentPurpose rows + draft Policy placeholders
   (marked `REQUIRES LEGAL REVIEW`).
9. `users`: UserProfile marketing/comm/jurisdiction fields.

Each migration verified with `migrate --run-syncdb` on a throwaway DB + `makemigrations --check`.

---

## 15. API architecture

**Payments (extend `api.payments.urls`):**
- `POST /checkout/` (extend: accept `Idempotency-Key`, verify currency/coupon server-side)
- `POST /refunds/` (user request) · `GET /refunds/` · admin `POST /refunds/<id>/approve|reject`
- `POST /webhook/<provider>/` (extend: `WebhookEvent` dedup + replay window)
- `GET /orders/`, `/orders/<id>/` (keep) · `GET /orders/<id>/receipt/`
- `GET /subscriptions/`, `POST /subscriptions/<id>/cancel/`
- Admin: `GET /admin/finance/overview/`, `/transactions/`, `/reconciliation/`, `/ledger/`

**Legal (`api.legal.urls`, mounted `/api/v1/legal/`):**
- `GET /policies/current/?audience=&lang=&jurisdiction=` · `GET /policies/<slug>/<version>/`
- `POST /policies/accept/` (auth) · `GET /me/acceptances/`
- `GET/PUT /consent/` · `GET/PUT /cookie-preferences/` (works anon via cookie id + on login merges)
- `GET/PUT /me/communication-preferences/`
- `POST /privacy-requests/`, `GET /privacy-requests/`, `GET /<id>/`
- Admin: policy CRUD/versioning, consent stats, privacy-request queue, processor inventory.

All enforce auth/authorization, server-side validation, pagination, audit logging; no secrets leaked.

---

## 16. Payment architecture
Browser → (hosted/tokenized provider component) → provider → **signed webhook** → `WebhookEvent`
dedup → `Order.mark_paid()` → `LedgerEntry` postings → entitlement (existing `CourseEnrollment`) →
`EventBus` `payment.succeeded` → notifications + analytics. Frontend sends **intent only**; backend
computes payable amount, currency, coupon, tax. Idempotency key prevents double-charge on refresh.

## 17. Refund architecture
`Refund.requested` → eligibility check (policy + provider capability) → admin approve/reject (RBAC
`refund.approve`) → provider refund call via adapter → provider result → `Refund.completed|failed` →
`LedgerEntry` reversing postings → `Order.status` → entitlement decision (configurable) → notify user
→ audit log → analytics. Supports full + partial + multiple attempts. Statuses are a **state machine**,
not booleans.

## 18. Currency / Money architecture
Central `backend/api/payments/money.py`:
- `Money(amount_minor:int, currency:str)` — integer minor units, **never float**.
- **EGP is base** (`PLATFORM_BASE_CURRENCY=EGP`). Distinguish base/display/transaction/settlement/
  refund currency + `exchange_rate` + `rate_timestamp`/`rate_source` fields where conversion occurs.
- No silent conversion; conversion only through an explicit FX service (not built now — scaffolded).
- Formatting: EN `EGP 1,499`, AR `١٬٤٩٩ ج.م` via a locale-aware formatter (frontend `formatMoney`
  util + backend serializer). No hardcoded symbols in components.

## 19. Ledger decision — **BUILD lightweight in-DB double-entry. REJECT Blnk & Formance (for now).**
Rationale: Blnk (Apache-2.0) and Formance (Apache/EE) are excellent but are **separate services**
(extra deployment, ops, infra) that exceed current need (single-platform, modest volume, no
multi-currency settlement yet). A `LedgerEntry` table with enforced double-entry (sum(debits)=sum(credits)
per transaction, immutable rows, reversing entries for corrections, derived balances) satisfies the
spec's ledger principles with zero new infra. **Decision is reversible:** `LedgerEntry` is written
through a `LedgerService` facade, so a future migration to Formance/Blnk swaps the facade, not callers.
Documented rejected alternatives per spec §28.

## 20. Reconciliation architecture
`ReconciliationService`: import provider/bank records (manual CSV/API later) → normalize → match to
`Order`+`LedgerEntry` → auto-match deterministic → flag discrepancies (missing/mismatch/duplicate/
refund/settlement) → admin review queue → resolution via **compensating ledger entry** (never silent
mutation) → audit. Admin UI surfaces unmatched/discrepancies.

## 21. Subscription/billing — **BUILD minimal. REJECT Kill Bill.**
Rationale: current product is predominantly one-time course/bundle purchases; subscription need is
simple (plan + interval + renew + cancel + grace). Kill Bill is a heavy external service unjustified
at this complexity. Minimal `Plan`/`Subscription` models + a renewal job (django-rq, already present)
cover it. Reversible behind a `BillingService` facade. Coupons/proration deferred until a real plan exists.

## 22. Legal/privacy/consent architecture
Config-driven policies (DB, not hardcoded in React), jurisdiction/audience/language-aware, versioned,
with separated acceptance (Terms = mandatory checkbox; Privacy = acknowledgement; Marketing =
optional unchecked; Cookies = separate CMS). Cookie preferences actually gate optional tracker init
on the frontend. Privacy requests are an authenticated workflow (no email-only deletion). All legal
text ships as **`REQUIRES LEGAL REVIEW` placeholders** with professional EN + native AR drafts — never
fabricated entity/jurisdiction facts.

## 23–24. User / business implications
Current `User` + enrollment stays the source of entitlement. Consent/marketing/jurisdiction attach to
`UserProfile`. **Business/Government workspace identity re-architecture is NOT done in this program**
(it's a large separate effort; the audience *marketing* pages already exist). Audience-specific legal
terms are modeled via `PolicyVersion.audience` so they can be added without schema change. Flagged in §34.

## 25. Admin Control Center architecture
Frontend: new `/admin/finance` (overview, transactions, refunds, reconciliation, ledger, providers,
pricing) and `/admin/legal` (policies/versions, consent reports, cookie categories, privacy-request
queue, processors) — reusing existing `AdminRoute`, admin API client pattern, unfold Django admin for
raw records. No fake analytics — every number backed by real aggregates.

## 26. RBAC / financial permissions
Add permission checks (Django perms or a `FinanceRole`/flags on profile): `payment.view`,
`payment.refund`, `refund.approve`, `pricing.edit`, `currency.manage`, `subscription.manage`,
`financial.export`, `reconciliation.manage`, plus legal: `legal.publish`, `privacy.handle`. Enforced
**server-side** (the real boundary); frontend hides controls as convenience only.

## 27–28. Analytics / events + Notifications
Standardize events on existing `EventBus`: `payment.created/succeeded/failed/refunded`,
`subscription.*`, `consent.granted/withdrawn`, `policy.published`, `privacy_request.*`. Consumers:
`api.analytics` (persisted metrics) + `api.notifications` (receipts, refund status, renewal reminders,
privacy-request updates, policy re-acceptance). No duplicate event/notify logic.

## 29. Security architecture
TLS (already), secure cookies, CSRF where relevant, server-side amount/currency/product verification,
tokenized/hosted payment (no raw PAN/CVV stored or logged), signed + replay-protected webhooks,
idempotency keys, rate limiting (`django-ratelimit` present), payload filtering in logs, safe error
messages, full audit trail. **No PCI "compliant" claims** — architecture minimizes PCI scope;
`REQUIRES SECURITY REVIEW` on the final integration.

## 30. Secrets management — **AWS Secrets Manager. REJECT Vault.**
Platform already runs on AWS with `boto3`. Secrets Manager fits with least operational burden; Vault's
multi-cloud/self-host benefits aren't justified. Dev/staging/prod separation via env; gateway secrets
never in Git/frontend/DB columns/logs. Credential rotation documented. (Current `.env` usage continues
for non-secret config; bank secrets go to Secrets Manager when supplied.)

## 31. Arabic / English requirements
All new legal/finance UI bilingual via i18n, RTL-correct, native professional Arabic (MSA for legal),
money/number localization, bilingual parity checks on prices/terms/consent wording. Legal AR wording
carries `REQUIRES LEGAL REVIEW` until counsel confirms.

## 32. Production/live considerations
Same deploy chain (git → build → migrate → collectstatic → restart → rsync frontend to `/var/www/eusam`).
Watch: env vars, deployed version, migrations applied, provider callback URLs, secrets present, queue
workers running for renewal/reconciliation jobs.

## 33. Testing strategy
Per phase: unit (money math, state machines, ledger balance invariant), integration (checkout→webhook→
ledger→entitlement; refund→ledger→notify), API contract, idempotency/duplicate-callback/invalid-signature/
wrong-amount, bilingual/RTL, admin permission boundaries. Then the full production chain. Distinguish
**build-checked** vs **browser/live-tested** in every report.

---

## 34. Implementation phases (locked, dependency-ordered)

- **Phase 0 — Foundation (no behavior change):** Money layer (`money.py`), `PLATFORM_CODE`/base-currency
  settings, unified `AuditLog`, event-name constants. *Unblocks everything.*
- **Phase 1 — Legal/Consent backend:** `api.legal` models + migrations + API + admin + seed
  (placeholders). *Independent of payments; high compliance value.*
- **Phase 2 — Legal/Consent frontend:** Legal Center, Cookie banner+preferences (real gating),
  Privacy Center, separated signup consent, footer/login/checkout legal links, bilingual copy.
- **Phase 3 — Payments hardening:** idempotency key, `WebhookEvent` replay protection, status enum,
  platform reference, server-side currency/coupon verification, `LedgerService` + postings on paid.
- **Phase 4 — Refunds:** `Refund` model + state machine + API + admin approve/reject + ledger reversing
  + notify + analytics.
- **Phase 5 — Reconciliation + minimal Subscriptions.**
- **Phase 6 — Financial RBAC + Admin Finance Center (frontend) + payment analytics.**
- **Phase 7 — Bank of Alexandria adapter** (config-driven; built when credentials/docs supplied).
- **Phase 8 — Full production verification** of each live chain.

Deferred (documented, not silently dropped): audience workspace identity re-architecture; simulation
engine rebuild; content-generation pipeline; FX conversion service; coupons/proration; wallet/credits
(`REQUIRES LEGAL/REGULATORY REVIEW` if real monetary value).

---

## 35. Inputs required from owner (blockers — provide when ready; non-blocking for Phases 0–6 placeholders)

| Input | Needed for | Marker |
|---|---|---|
| Legal entity name, registration, address | Terms/Privacy footer | REQUIRES LEGAL REVIEW |
| DPO / privacy contact | Privacy Policy, privacy requests | REQUIRES CONFIGURATION |
| Governing law / jurisdiction wording | Terms | REQUIRES LEGAL REVIEW |
| Refund windows & eligibility rules | Refund Policy + eligibility engine | REQUIRES BUSINESS/LEGAL CONFIGURATION |
| VAT/tax treatment & rate | Checkout/invoice tax | REQUIRES LEGAL REVIEW |
| Bank of Alexandria: merchant id, API creds, webhook secret, endpoints, supported currencies, refund/settlement APIs, test+prod creds | Provider adapter | REQUIRES PAYMENT PROVIDER CONFIRMATION / AWAITING PROVIDER DOCUMENTATION |
| Platform code letter for this product (spec example `C`=Career) | Transaction references | REQUIRES CONFIGURATION (default `E` for E-USAM until confirmed) |
| Approved AR legal translations | Binding Arabic policies | REQUIRES LEGAL REVIEW |
| Analytics provider decision (if any beyond in-house) | Cookie categories | REQUIRES CONFIGURATION |

---

## Open-source decision summary (per spec §28)
- **Ledger:** in-DB double-entry via `LedgerService`. **Reject** Blnk, Formance (infra overhead > need; reversible).
- **Billing:** minimal in-DB `Plan`/`Subscription`. **Reject** Kill Bill (complexity > need).
- **Secrets:** **AWS Secrets Manager.** **Reject** Vault (no multi-cloud need).
- **Admin UX:** extend existing shadcn/unfold admin. **Reference only** Saleor Dashboard (no wholesale copy).

**Architecture is locked. Implementation begins at Phase 0 → 1 and proceeds systematically:
IMPLEMENT → MIGRATE → TEST → INTEGRATE → REGRESSION → VERIFY → REPORT → CONTINUE.**
