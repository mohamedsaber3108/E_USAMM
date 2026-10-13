# Bank of Alexandria — Required Inputs for Payment Integration

Status: **AWAITING PROVIDER DOCUMENTATION & CREDENTIALS.** This is the single
source of truth for everything the Bank of Alexandria (BoA) must supply (and
everything the owner must decide) before the live card-payment path can be
switched on. Nothing here is invented — unknown values are marked
`AWAITING PROVIDER DOCUMENTATION`.

> **Secrets rule:** Do **not** paste any real credential into this file or into
> any file committed to git. Real values go into the production secret store
> (AWS Secrets Manager) only. This document names *what* is needed and *where*
> it belongs, never the value itself.

Last updated: 2026-09-03
Owner / integrator action required.

---

## 0. Where the integration plugs in (already built)

The platform already has a provider-agnostic payment layer. BoA is a single
adapter (`BankOfAlexandriaGateway` in `backend/api/payments/gateways.py`) with
three methods to implement and four settings to populate. **No other platform
code changes** — once an order is marked `paid`, entitlement, ledger, and refund
flows already work.

- Adapter: `backend/api/payments/gateways.py` → `BankOfAlexandriaGateway`
- Methods to implement: `create_checkout`, `handle_webhook`, `refund`
- Activation gate: `available_providers()` enables `bank_of_alexandria` **only
  when** `BANK_OF_ALEXANDRIA_MERCHANT_ID` is set.

---

## 1. Credentials & identifiers (from BoA)

| # | Item | Env var | Stored in | Status |
|---|------|---------|-----------|--------|
| 1 | Merchant / account identifier | `BANK_OF_ALEXANDRIA_MERCHANT_ID` | Secrets Manager (prod) | AWAITING PROVIDER DOCUMENTATION |
| 2 | API key / client credential (secret) | `BANK_OF_ALEXANDRIA_API_KEY` | Secrets Manager (prod) | AWAITING PROVIDER DOCUMENTATION |
| 3 | Webhook signing secret / HMAC key | `BANK_OF_ALEXANDRIA_WEBHOOK_SECRET` | Secrets Manager (prod) | AWAITING PROVIDER DOCUMENTATION |
| 4 | API base URL (per environment) | `BANK_OF_ALEXANDRIA_BASE_URL` | Env config | AWAITING PROVIDER DOCUMENTATION |
| 5 | Any additional client secret / terminal ID / profile ID BoA's scheme requires | TBD once docs arrive | Secrets Manager | AWAITING PROVIDER DOCUMENTATION |
| 6 | OAuth token endpoint + grant type (if the API is token-based) | TBD | Env + Secrets Manager | AWAITING PROVIDER DOCUMENTATION |

> If BoA's API needs more than the four pre-wired vars, add them to the adapter
> and record them here. Keep the four canonical names above as the primary set.

---

## 2. Environment / endpoint matrix

| Environment | Base URL | Credentials set | Status |
|-------------|----------|-----------------|--------|
| Sandbox / test | `BANK_OF_ALEXANDRIA_BASE_URL` (test) | sandbox merchant id + key | AWAITING PROVIDER DOCUMENTATION |
| Production | `BANK_OF_ALEXANDRIA_BASE_URL` (prod) | prod merchant id + key | AWAITING PROVIDER DOCUMENTATION |

- [ ] Confirm BoA provides a **sandbox/test environment** separate from prod.
- [ ] Confirm whether sandbox and prod use different base URLs **and** different
      credentials (they almost always do).

---

## 3. API behaviour & documentation needed (from BoA)

These determine how the three adapter methods are written. All
`AWAITING PROVIDER DOCUMENTATION`:

- [ ] **Checkout model**: hosted payment page (redirect), iframe, or
      server-to-server with card fields on our page?
      → **Directly determines PCI SAQ scope** (hosted/iframe = SAQ-A;
      card fields on our page = SAQ-A-EP). See `15_SECURITY_OWNERSHIP_REVIEW.md`.
- [ ] **Create-payment request/response**: endpoint, required fields, how to
      pass amount (minor units? decimal?), currency code format (EGP / `818`?),
      and where our `order.reference` goes (merchant reference / order id).
- [ ] **Supported currency**: confirm EGP is supported (platform base currency).
      No currency conversion is done by the platform.
- [ ] **3-D Secure / SCA flow**: how the customer authenticates, and how the
      result returns to us.
- [ ] **Webhook / callback**: URL registration process, HTTP method, payload
      format, which field carries our merchant reference, and the **signature
      scheme** (algorithm + which bytes are signed + header name) so
      `handle_webhook` can verify with `BANK_OF_ALEXANDRIA_WEBHOOK_SECRET`.
- [ ] **Idempotency**: does BoA send a stable event/transaction id we can dedup
      on? (The platform already dedups on `(provider, event_id)` in
      `WebhookEvent`.)
- [ ] **Refund API**: endpoint, whether **partial refunds** are supported,
      sync vs async confirmation, and the refund status webhook.
- [ ] **Settlement / reconciliation feed**: format + cadence of the settlement
      report (used by `ReconciliationService`).
- [ ] **Error / status codes**: the full list, especially decline vs retryable.
- [ ] **Rate limits** on the BoA API.

---

## 4. Our webhook endpoint (give this to BoA)

- Path (already live): `POST /api/v1/payments/webhook/bank_of_alexandria/`
- Full URL to register with BoA: `https://edu.usamif.com/api/v1/payments/webhook/bank_of_alexandria/`
- [ ] Confirm BoA can call this URL server-to-server.
- [ ] Provide BoA any IP allowlist / mutual-TLS requirement they impose.

---

## 5. Network / infrastructure

- [ ] **Outbound**: does BoA restrict API calls to allowlisted source IPs? If
      so, provide our production egress IP(s). `AWAITING PROVIDER DOCUMENTATION`.
- [ ] **Inbound**: does BoA call our webhook from fixed IPs we should allowlist?
      `AWAITING PROVIDER DOCUMENTATION`.
- [ ] **TLS**: confirm minimum TLS version BoA requires; confirm our edge
      (`edu.usamif.com`) meets it.
- [ ] **Mutual TLS / client certs**: required? If so, where the cert is stored
      (Secrets Manager) and renewal process.

---

## 6. Secrets management (how we store the above)

- Production secrets live in **AWS Secrets Manager**, injected as env vars at
  runtime. They must **never** appear in git, `.env.example`, logs, or the
  frontend bundle.
- [ ] Create Secrets Manager entries for items #1–#6 (§1) once provisioned.
- [ ] Confirm `backend/.env.example` lists the `BANK_OF_ALEXANDRIA_*` **keys
      with empty values only** (names, not secrets). Re-verify no real value
      ever lands there (this repo has a documented past leak incident).
- [ ] Confirm the deploy pipeline reads these from Secrets Manager, not a
      committed file.

---

## 7. Test scenarios (run in sandbox before go-live)

Each must pass in the BoA sandbox before enabling prod:

- [ ] Successful card payment → order transitions to `paid`, entitlement granted
      exactly once, ledger entries posted.
- [ ] Declined / failed payment → order `failed`, no entitlement.
- [ ] 3-D Secure challenge path completes and settles.
- [ ] Webhook signature **valid** → processed; **invalid** → rejected.
- [ ] Duplicate webhook (replay) → ignored (idempotent, `WebhookEvent` dedup).
- [ ] Full refund → order `refunded`, reversing ledger entries posted.
- [ ] Partial refund (if BoA supports it) → order `partially_refunded`, correct
      remaining balance.
- [ ] Reconciliation: a settlement record matches the order
      (`ReconciliationService`), and a deliberate mismatch is flagged.
- [ ] Currency: payment in EGP settles correctly; non-EGP is rejected (no silent
      conversion).

---

## 8. Go-live checklist

- [ ] All §7 sandbox scenarios pass.
- [ ] Prod `BANK_OF_ALEXANDRIA_*` secrets in Secrets Manager (not git).
- [ ] Prod webhook URL registered with BoA + signature verification confirmed.
- [ ] PCI SAQ scope confirmed with BoA / assessor (do **not** claim "PCI
      compliant" until confirmed — see security review).
- [ ] `PAYMENTS_DEFAULT_PROVIDER` decision: keep `manual` as fallback; set BoA
      as default only after sandbox sign-off.
- [ ] Monitoring/alerting on webhook failures (`WebhookEvent.processed=False`)
      and unmatched reconciliation records.
- [ ] Owner sign-off recorded with date.

---

## 9. Rollback plan

The platform is designed so BoA can be disabled instantly without data loss:

- **Disable BoA**: unset `BANK_OF_ALEXANDRIA_MERCHANT_ID` (or change
  `PAYMENTS_DEFAULT_PROVIDER` back to `manual`) and restart. `available_providers()`
  stops offering BoA; the `manual` gateway continues to work for offline/bank-
  transfer settlement. Existing orders/refunds are untouched.
- **In-flight orders**: orders created against BoA remain valid records; settle
  or cancel them via the admin `confirm` action if needed.
- **No destructive step** is required to roll back — it is a config flip.

---

## 10. Open questions log (fill as BoA responds)

| Question | Asked | Answer | Status |
|----------|-------|--------|--------|
| Sandbox available + separate creds? | | | OPEN |
| Checkout model (hosted/iframe/S2S)? → PCI scope | | | OPEN |
| Webhook signature scheme? | | | OPEN |
| Partial refunds supported? | | | OPEN |
| Settlement feed format/cadence? | | | OPEN |
| IP allowlist (in/out)? | | | OPEN |
| Mutual TLS required? | | | OPEN |
