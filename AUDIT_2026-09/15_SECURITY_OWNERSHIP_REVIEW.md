# Security Review — Horizontal Privilege, Object Ownership & PCI Scope

Status: **LOCALLY VERIFIED** (code-audited + automated APIClient tests passing on
the dev DB). NOT penetration-tested; NOT verified against the live site.
Date: 2026-09-03
Scope: payments (orders, refunds, admin finance), legal/privacy (privacy
requests, consent, policy acceptances, cookie preferences), subscriptions.

## 1. Horizontal privilege / object ownership — VERIFIED

The security boundary is enforced server-side in each view's `get_queryset()`
and in explicit ownership checks. The frontend is never trusted to scope data.

### Automated evidence
`backend/api/payments/test_security_ownership.py` — **9 tests, all passing.**
Two users (Alice, Bob) are created; Alice owns an order, a refund, and a privacy
request. Bob is authenticated and attempts to reach Alice's records:

| Test | Surface | Expected | Result |
|------|---------|----------|--------|
| `test_bob_cannot_list_alice_orders` | `GET /payments/orders/` | Alice's order absent; Bob's list empty | PASS |
| `test_bob_cannot_retrieve_alice_order` | `GET /payments/orders/{id}/` | 404 (scoped queryset) | PASS |
| `test_bob_cannot_list_alice_refunds` | `GET /payments/refunds/` | empty | PASS |
| `test_bob_cannot_retrieve_alice_refund` | `GET /payments/refunds/{id}/` | 404 | PASS |
| `test_bob_cannot_refund_alice_order` | `POST /payments/refunds/` | 403, no refund created | PASS |
| `test_bob_cannot_list_alice_privacy_requests` | `GET /legal/privacy-requests/` | empty | PASS |
| `test_bob_cannot_retrieve_alice_privacy_request` | `GET /legal/privacy-requests/{id}/` | 404 | PASS |
| `test_plain_user_denied_admin_finance` | 4× `GET /payments/admin/finance/*` | 401/403 | PASS |
| `test_order_confirm_is_staff_only` | `POST /payments/orders/{id}/confirm/` | 403/404, no settle | PASS |

Run command:
`DJANGO_SETTINGS_MODULE=config.settings.dev python manage.py test api.payments.test_security_ownership`
→ `Ran 9 tests ... OK`. (Redis connection warnings in output are an unrelated
background auto-translation task; they do not affect assertions.)

### Code-level confirmation
- `OrderViewSet.get_queryset` → non-staff: `Order.objects.filter(user=user)`.
- `RefundViewSet.get_queryset` → non-staff: `Refund.objects.filter(order__user=user)`.
- `RefundViewSet.create` → explicit `order.user_id != request.user.id` → **403**.
- `RefundViewSet.approve` / `reject` → `permission_classes=[CanApproveRefund]`
  (staff + `payments.refund_approve`).
- `OrderViewSet.confirm` → `permission_classes=[IsAdminUser]`.
- Legal: `MyAcceptancesView`, `ConsentView`, `PrivacyRequestListCreateView`,
  `PrivacyRequestDetailView` all filter by `request.user`.
- Admin finance (`admin_views.py`) → `CanViewPayments` / `CanManageReconciliation`
  (staff + specific `payments.*` perm; superuser bypass only).

## 2. Financial RBAC — VERIFIED (code)

`backend/api/payments/permissions.py`: `_FinancePerm` requires
`is_authenticated AND is_staff AND user.has_perm("payments.<codename>")`.
Granular perms: `payment_view`, `payment_refund`, `refund_approve`,
`pricing_edit`, `currency_manage`, `subscription_manage`, `financial_export`,
`reconciliation_manage`. A staff member without the specific perm is still
denied. This is a real boundary, not a UI gate.

## 3. Subscriptions

No HTTP endpoint currently exposes per-user `Subscription` records (subscriptions
are created/managed by the in-DB `BillingService` only). There is therefore no
cross-user subscription read surface today. **Action when subscription endpoints
are added:** apply the same `get_queryset().filter(user=request.user)` pattern +
a `CanManageSubscriptions`-gated admin surface, and add equivalent ownership
tests. Flagged for whoever wires the subscription API.

## 4. Known minor exposures (documented, low risk)

- **Cookie preferences by `consent_id` (anonymous).** `CookiePreferencesView.get`
  lets an anonymous caller read a cookie-consent record by `consent_id`. The id
  is an unguessable client-generated token and the record contains only three
  booleans (preferences/analytics/marketing) + policy version — **no PII**.
  Risk: negligible. Note it in the threat model; no change required for launch.
- **`AcceptPolicyView` accepts any `policy_version_id`.** This is a self-scoped
  write (`user=request.user`), idempotent via `get_or_create`. A user can only
  record *their own* acceptance of a real published version. Not a cross-user
  issue.

## 5. PCI scope — ITEMS REQUIRING FORMAL REVIEW (not self-certifiable here)

The platform is designed to **minimize PCI scope** by never touching raw card
data: card entry is delegated to the external provider (Bank of Alexandria /
future gateway), and the backend stores only order/transaction references.

Code-verified facts supporting a reduced-scope (SAQ-A-style) posture:
- **No PAN / CVV / expiry fields** exist in any payments model
  (`grep` for `card_number|cvv|cvc|pan|exp_month|...` → none). `LedgerEntry.memo`
  is explicitly commented "never secrets/PAN".
- **No card data in logs** — webhook/refund logging records references and
  statuses, not card fields.
- **No hardcoded payment secrets** in backend source (`grep` for
  `sk_live_|sk_test_|AKIA...` → only `.venv` library PEM public keys, benign).
- **Webhook integrity**: signature verification is the trust anchor
  (`payment_webhook` is `AllowAny` by design; the gateway must verify the sig),
  plus replay protection + idempotency via `WebhookEvent(provider, event_id)`.
- **Refund authorization** is server-side RBAC (`CanApproveRefund`).

The following **CANNOT be self-certified by code audit** and are explicitly
flagged `REQUIRES SECURITY/COMPLIANCE REVIEW` before go-live:

1. **Formal PCI SAQ determination.** Which SAQ (A vs A-EP) applies depends on how
   the final gateway renders the card form (fully hosted redirect/iframe = SAQ-A;
   fields served from our page = SAQ-A-EP). Confirm once Bank of Alexandria
   integration method is documented (see `BANK_OF_ALEXANDRIA_REQUIRED_INPUTS.md`).
   Do **not** claim "PCI compliant" anywhere until an assessor/QSA or the bank
   confirms scope.
2. **TLS / HSTS / secure-cookie posture on the live edge** — must be verified on
   `edu.usamif.com` (cert, TLS version, HSTS header, `Secure`/`HttpOnly`/
   `SameSite` on auth cookies). Not verifiable from code; staging/live check.
3. **Webhook signature secret provisioning** — the signature-verification path is
   coded, but the actual signing secret and algorithm come from the provider and
   must live in AWS Secrets Manager, never in git/env-in-repo. Verify at go-live.
4. **Secrets management** — confirm production secrets (DB, JWT signing, provider
   keys) are sourced from AWS Secrets Manager and that `.env.example` carries
   **no real values** (this repo has a documented past leak incident; re-verify
   before closing deployment).
5. **Rate limiting / brute-force protection** on auth + checkout endpoints —
   confirm throttling is configured at the app or edge layer (not audited here).
6. **Penetration test** — the automated tests prove the ownership boundary for
   the known surfaces; they are not a substitute for an independent pen test of
   the live deployment.

## 6. Verification summary (honest)

- Ownership boundary: **automated tests PASS** on dev DB (sqlite). LOCALLY VERIFIED.
- No card data / no source secrets: **grep-verified**. LOCALLY VERIFIED.
- RBAC + webhook replay/idempotency: **code-verified** + (replay) covered by prior
  payments tests. LOCALLY VERIFIED.
- TLS, live cookie flags, SAQ scope, secrets-in-Secrets-Manager, rate limiting,
  pen test: **NOT verified here** → BLOCKED BY SECURITY / staging-live access.
