# 06 — Mastercard Gateway (Hosted Checkout) — Owner Inputs & Integration Contract

Used by P07 A4/A4b. Kiro must NOT guess any value below. Until the owner provides them, keep the gateway behind a flag and build everything else (checkout UI, promo, orders, webhooks framework, reconciliation, admin center) against `manual` + test-only `sandbox_fake`.
Also reconcile with the existing repo file `BANK_OF_ALEXANDRIA_REQUIRED_INPUTS.md` (do not duplicate; update it).

## 1. What the owner must provide (from the bank / Merchant Administration portal)
| # | Input | Notes |
|---|---|---|
| 1 | Gateway host (exact base URL) for TEST and for PRODUCTION | Mastercard Gateway hosts differ by region/acquirer (e.g. `<region>-gateway.mastercard.com` or a bank-branded `*.gateway.mastercard.com`). Never assume. |
| 2 | Merchant ID — TEST and PRODUCTION | Used in URL path and in Basic auth user `merchant.<MerchantID>`. |
| 3 | API (Integration Authentication) password — TEST and PRODUCTION | From Merchant Administration → Admin → Integration Settings. Stored only in server secrets. |
| 4 | Supported API version agreed with the bank | e.g. v100; affects `INITIATE_CHECKOUT` fields. |
| 5 | Confirmation the merchant profile is enabled for **Hosted Checkout** (and whether Embedded Page or Payment Page redirect) | Required before integration. |
| 6 | Transaction mode: `PURCHASE` (auth+capture) or `AUTHORIZE` then capture | Recommend PURCHASE for digital courses unless bank requires otherwise. |
| 7 | Currency (EGP) and whether multi-currency is enabled | Final charge currency is what the bank settles; FX display stays indicative. |
| 8 | 3-D Secure (EMV 3DS) enabled on the profile | Expected for Egyptian cards. |
| 9 | Webhook notifications enabled + notification secret | Merchant Administration → Webhook Notifications; we verify the secret header on every webhook. |
| 10 | Allowed return/redirect URLs and cancel URL | e.g. `https://edu.usamif.com/checkout/return`, `/checkout/cancel`. |
| 11 | Order ID / transaction ID constraints (max length, allowed characters) | Our reference `E-YYYY-XXXXXXXX` must fit; confirm. |
| 12 | Refund/void permissions on the API user and refund policy windows | Business rule (also a legal input). |
| 13 | Tokenization (saved cards) availability | Only if bank enables it; otherwise no saved cards. |
| 14 | Merchant display name + logo for the hosted page (bank-side branding) | USAM logo appears on OUR checkout page always; hosted page branding depends on bank. |
| 15 | Settlement/reconciliation report access (format, frequency) | For daily reconciliation job. |
| 16 | Test card numbers and 3DS test scenarios from the bank | For staging tests only. |
| 17 | Bank technical contact + escalation | Runbook. |

**Status update:** the owner now has the gateway credentials. Kiro must read them ONLY from server environment variables with these names (owner fills `.env` on the server; never in chat or repo):
`MPGS_BASE_URL_TEST`, `MPGS_BASE_URL_PROD`, `MPGS_MERCHANT_ID_TEST`, `MPGS_MERCHANT_ID_PROD`, `MPGS_API_PASSWORD_TEST`, `MPGS_API_PASSWORD_PROD`, `MPGS_API_VERSION`, `MPGS_WEBHOOK_SECRET_TEST`, `MPGS_WEBHOOK_SECRET_PROD`, `MPGS_OPERATION` (PURCHASE|AUTHORIZE), `PAYMENT_GATEWAY_MODE` (test|live). Add them (empty) to `.env.example`. Start in TEST mode on staging; switch to live only after the P12 gate and owner approval.

Security: send credentials to the server owner via a secure channel (never in chat, email body, tickets or the repo). They go into server environment/secret store only.

## 2. Integration contract (what Kiro implements once inputs exist)
1. Learner clicks Pay on USAM checkout page (USAM logo, item, price, promo, discount, final EGP amount, terms acceptance).
2. Backend creates `Order` (`reference = E-YYYY-XXXXXXXX`, `platform_code=E`, idempotency key) and promo hold (atomic).
3. Backend calls `INITIATE_CHECKOUT` (server-side only, Basic auth `merchant.<id>:<password>`) with order id = our reference, amount, currency, interaction (operation, merchant name, returnUrl, cancelUrl), description. Stores returned `session.id` and success indicator.
4. Frontend loads the gateway checkout script from the configured host and calls `Checkout.configure({session:{id}})` then shows the payment page (redirect or embedded per bank setting). Card data is entered only on the gateway page.
5. On return: backend calls RETRIEVE ORDER to confirm status (never trusts the browser). Webhook also arrives: verify notification secret, idempotent processing by gateway transaction id, handle out-of-order/duplicates.
6. On verified success: mark order paid, ledger entry, redeem promo, grant entitlement, send receipt (email + in-app), show success page. On failure/cancel/expiry: release promo hold, show clear message + retry; pending → poll/retrieve + webhook.
7. Daily reconciliation job: our orders vs gateway records/settlement report; mismatches → admin notification.
8. Refunds from admin: permission + reason + approval above threshold → `REFUND` API → ledger compensating entry → entitlement policy applied.
9. Logs never contain card data or full credentials; webhook payloads stored redacted with retention limit.
10. PCI DSS: with hosted checkout, expected scope is the reduced self-assessment for fully outsourced card entry — confirm with the bank/compliance.

## 3. Tests (staging with bank test credentials)
Success, decline, 3DS challenge success/fail, cancel, timeout/expired session, duplicate webhook, webhook before return, return without webhook, network drop mid-payment (resume by reference), promo race (two tabs), refund full/partial, reconciliation mismatch.
