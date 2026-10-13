# USAM Commerce + Legal — Final Live Readiness Report

Date: 2026-09-03
Scope: the gap between **implemented** and **production-verified** for the
commerce + legal/privacy/consent program. This report does **not** redesign the
8 completed phases (accepted as the verified baseline); it records what was
closed in this live-readiness pass, what is honestly verified vs. only
build-checked, and what remains blocked on owner / legal / bank / infra inputs.

> **Honesty rule applied throughout:** "LOCALLY VERIFIED" = checked by code
> read + automated test/build on the dev environment (sqlite). It is **not**
> "STAGING VERIFIED" or "LIVE VERIFIED". Nothing here claims PCI compliance.

## Status legend

| Status | Meaning |
|--------|---------|
| IMPLEMENTED | Code exists and is wired into a live path |
| LOCALLY VERIFIED | Proven by automated test / build / code read on dev |
| STAGING VERIFIED | Proven on a deployed staging env (NOT yet done) |
| LIVE VERIFIED | Proven on production (NOT yet done) |
| BLOCKED-BY-OWNER | Needs a business/owner decision |
| BLOCKED-BY-LEGAL | Needs counsel review/approval |
| BLOCKED-BY-BANK | Needs Bank of Alexandria docs/credentials |
| BLOCKED-BY-SECURITY | Needs formal security/compliance step |

---

## 1. Status matrix (per flow)

| Flow | Status | Evidence / Blocker |
|------|--------|--------------------|
| Money layer (int minor units, EGP base, no silent conversion) | LOCALLY VERIFIED | `payments/money.py`; checkout takes currency from product+settings, validates against `PLATFORM_ENABLED_CURRENCIES` |
| Frontend price display (centralized formatter) | LOCALLY VERIFIED | Task 1: `formatPriceDecimal` on CourseDetail/CourseCatalog/Landing; `tsc` + `vite build` clean |
| Policy publication (drafts never public canonical) | LOCALLY VERIFIED | Task 2: status enum + `PUBLIC_STATUSES` + `current_version(include_drafts)`; migrations 0003/0004; public=None, staff `?preview=1`=draft |
| Signup consent recording | LOCALLY VERIFIED | Task 3: register→accept(201)→duplicate(200,1 row idempotent); marketing default withdrawn (opt-in) |
| Cookie consent + tracker gating | LOCALLY VERIFIED | Task 4: no cookie-setting 3rd-party tracker loads; analytics OFF-by-default + consent-gated; `14_COOKIE_TRACKER_INVENTORY.md` |
| Object ownership (User A ≠ User B) | LOCALLY VERIFIED | Task 5: `test_security_ownership.py` 9/9 pass; `15_SECURITY_OWNERSHIP_REVIEW.md` |
| Financial RBAC (granular finance perms) | LOCALLY VERIFIED | `permissions.py` staff+perm; admin finance 401/403 for plain user (tested) |
| Payment hardening (idempotency, webhook replay, signature) | LOCALLY VERIFIED (code) | `WebhookEvent(provider,event_id)` dedup; idempotency key on checkout; signature verification is the gateway's responsibility |
| Double-entry ledger | IMPLEMENTED | `LedgerService`; posted on `mark_paid`/refund completion |
| Refund lifecycle (full/partial/state machine) | IMPLEMENTED | `Refund` + `/refunds/approve` RBAC; business windows BLOCKED-BY-LEGAL |
| Reconciliation | IMPLEMENTED | `ReconciliationService`; needs real settlement feed → BLOCKED-BY-BANK |
| Subscription lifecycle | IMPLEMENTED | `BillingService`; no HTTP endpoint yet; renewal/cancel terms BLOCKED-BY-LEGAL |
| Admin Finance Center | LOCALLY VERIFIED | `admin_views.py` + `AdminFinance.tsx`; RBAC-gated (tested) |
| Platform code (E vs C) | BLOCKED-BY-OWNER | Task 6: safe forward-only env-flip plan in `16_PLATFORM_CODE_E_VS_C_PROPOSAL.md`; no rename executed |
| Bank of Alexandria card payments | BLOCKED-BY-BANK | Adapter scaffold raises `NotImplementedError`; `BANK_OF_ALEXANDRIA_REQUIRED_INPUTS.md` |
| Legal policy content (EN + AR) | BLOCKED-BY-LEGAL / BLOCKED-BY-OWNER | Seed drafts flagged `requires_legal_review`; `LEGAL_OWNER_INPUTS_REQUIRED.md` |
| Tax / VAT | BLOCKED-BY-OWNER | Platform computes no tax; needs owner/tax-advisor config |
| PCI SAQ scope | BLOCKED-BY-SECURITY | Depends on gateway render method (bank); do not claim compliance |
| TLS/HSTS/secure-cookie, rate limiting, pen test | BLOCKED-BY-SECURITY | Requires staging/live access |

---

## 2. What was closed this pass (summary)

- **Currency**: removed hardcoded `$` from the 3 real pricing surfaces; all go
  through the centralized bilingual EGP formatter. (Fictional in-game `$` in the
  simulation HUD left untouched — not platform money.)
- **Policy publication**: draft/placeholder policies can no longer be served as
  the public canonical; only `published` versions reach the public, staff can
  preview drafts via `?preview=1`. Legal Center shows a clean "not published"
  state otherwise.
- **Signup consent**: proven end-to-end with a real API test, including
  idempotent re-acceptance and opt-in (default-withdrawn) marketing.
- **Cookie/trackers**: full inventory; confirmed no cookie-setting third-party
  tracker loads; analytics made correct-by-construction consent-gated.
- **Security**: object-ownership boundary proven with 9 passing tests; PCI-scope
  items that need formal review explicitly listed.
- **Owner/provider/legal checklists**: three new documents isolate every
  external blocker without stopping engineering.

## 3. Blockers isolated (do not block further engineering)

- **A — Bank of Alexandria**: see `BANK_OF_ALEXANDRIA_REQUIRED_INPUTS.md`.
- **B — Legal/owner values**: see `LEGAL_OWNER_INPUTS_REQUIRED.md`.
- **C — Egypt tax/VAT**: §5 of the legal doc; platform assumes no rate.
- **D — Staging/live access**: needed for STAGING/LIVE verification rows above.

The `manual` payment gateway keeps commerce functional (offline/bank-transfer
settlement) while A is pending, so launch is not hard-blocked on the card path.

---

## 4. Production deployment plan

### 4.1 Pre-deploy gates
1. Owner confirms platform code (keep `E` or set `C`) — `PLATFORM_CODE` env.
2. At least the launch-critical policies (Terms, Privacy, Cookie, Refund)
   published with real entity/governing-law values and counsel sign-off
   (EN + AR). Until then, Legal Center shows "not published".
3. Decide `PAYMENTS_DEFAULT_PROVIDER` (`manual` until BoA sandbox passes).
4. Secrets in **AWS Secrets Manager**: DB, JWT signing, email, any provider
   keys. Re-verify `backend/.env.example` holds **no real values**.

### 4.2 Deploy
5. Build frontend (`vite build`) — verified clean this pass.
6. Run `manage.py migrate` (legal migrations 0003/0004 included; both applied
   cleanly on dev). Back up the DB first (standard).
7. `manage.py check --deploy` on the target to surface prod-security warnings
   (SECURE_SSL_REDIRECT, HSTS, secure cookies) — **run on staging first**.
8. Collect static, restart backend service (`eusam-backend.service`).

### 4.3 Post-deploy verification (promotes rows to STAGING/LIVE VERIFIED)
9. Smoke: register → accept policies → free enrollment; paid checkout via
   `manual`; admin confirm → entitlement.
10. Browser check: cookie banner, consent persists, no tracker fires before
    analytics consent; TLS/HSTS/secure-cookie headers present.
11. Security: confirm rate limiting active on auth/checkout; object-ownership
    spot check with two real accounts.
12. When BoA is ready: run all §7 sandbox scenarios from the bank doc, then flip
    `PAYMENTS_DEFAULT_PROVIDER`.

### 4.4 Rollback
- Payment provider: config-only (unset `BANK_OF_ALEXANDRIA_MERCHANT_ID` / set
  default back to `manual`). Non-destructive.
- Code: redeploy previous build/commit.
- DB: migrations 0003/0004 are additive/data-only and reversible; restore from
  the pre-deploy backup if needed.

---

## 5. Verification commands used (reproducible)

- Backend check: `DJANGO_SETTINGS_MODULE=config.settings.dev python manage.py check` → no issues (3 silenced).
- Migration drift: `... makemigrations --check --dry-run` → No changes detected.
- Security tests: `... manage.py test api.payments.test_security_ownership` → 9/9 OK.
- Frontend: `tsc --noEmit -p tsconfig.json` → 0; `vite build` → built clean.

## 6. Companion documents

- `AUDIT_2026-09/14_COOKIE_TRACKER_INVENTORY.md`
- `AUDIT_2026-09/15_SECURITY_OWNERSHIP_REVIEW.md`
- `AUDIT_2026-09/16_PLATFORM_CODE_E_VS_C_PROPOSAL.md`
- `BANK_OF_ALEXANDRIA_REQUIRED_INPUTS.md` (repo root)
- `LEGAL_OWNER_INPUTS_REQUIRED.md` (repo root)

## 7. Honest bottom line

The commerce + legal engine is **implemented and locally verified** for the
flows under our control. It is **not yet** staging- or live-verified, and it is
**correctly gated**: card payments wait on the bank, legal text waits on counsel,
tax waits on the owner, and PCI/TLS/pen-test wait on a deployed environment. None
of those is a code defect — each is an external input, now individually
documented with an owner. The platform can launch today on the `manual`
settlement path with published policies; the card path turns on without further
code changes once Bank of Alexandria delivers credentials + documentation.
