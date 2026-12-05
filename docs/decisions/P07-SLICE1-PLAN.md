# P07 Slice 1 Plan: Admin Education Operations (content, CMS, promo, orders, checkout, analytics)

Base: main a811d9a. Branch: eusam/docs-p07-plan. Docs only: no code, tests or migrations were changed.

Method: read the pack files (01, 02, 06, 07, 08, P07) and real code. Status docs were not trusted. Nothing was run: no tests, no Postgres, no browser. P06 is not on main, so it was read from the unmerged branches `eusam/feat-p06-admin-foundation` and `eusam/feat-p06-approvals` with `git show`. P13B and P13A/C are not on main and were not read (no branch seen).

Main code read in full or in large part: `backend/api/payments/{models,views,gateways,admin_views,permissions,urls}.py`, `backend/api/bundles/{models,redemption,urls}.py`, `backend/api/courses/models.py` (Course status, CourseBundle), `backend/api/courses/urls.py` (pricing routes), `backend/api/analytics/models.py` (class list), `backend/api/marketing/{models,views,urls}.py`, `frontend/src/pages/{Checkout,AdminFinance}.tsx`. Read only by name or grep (not in depth): `AdminCourses.tsx`, `AdminPricing.tsx`, `AdminBundles.tsx`, `analytics/views.py`, `payments/billing.py`, `courses/views_pricing_admin.py`, `Landing.tsx`.

## 1. Facts that change the plan (code against pack)

| # | Pack says | Code says | Effect |
|---|---|---|---|
| 1 | Promo engine is new (`PromoCode`, `PromoRedemption`) | A working, race-tested promo flow already exists: `bundles.BundlePromotion` + `bundles.PromotionRedemption` + `bundles/redemption.py` (`quote`, `redeem_for_order`, `reverse_for_order`). It counts at payment time in `Order.mark_paid`, one atomic conditional UPDATE, unique (user, promotion), refund gives the use back. Checkout already accepts `promo_code`. Only `bundle_type == "all"` codes apply to checkout items. Percent and fixed only, EGP only. | New engine must keep this flow working and read its codes (ADR-P07-001). |
| 2 | New order reference `E-YYYY-XXXXXXXX` | `Order.save()` sets `E-PAY-%08d` from the pk. `Refund` uses `E-REF-%08d`. `reference` is indexed but not unique. | Forward-only change, old refs stay (ADR-P07-002). |
| 3 | `PAYMENTS_ENABLED` flag stays off | No setting by that name exists in `backend/` (grep, empty). The real switch is the provider: `manual` is live, `stripe/paymob/fawry/bank_of_alexandria` raise `NotImplementedError`, and checkout returns 501 (honest pending UI in `Checkout.tsx`). `PAYMENTS_DEFAULT_PROVIDER` picks the default. | Do not invent a second switch silently. ADR-P07-004 adds `PAYMENTS_ENABLED` (default false) as a guard in front of any non-manual provider. |
| 4 | Env names `MPGS_*`, `PAYMENT_GATEWAY_MODE` | No `MPGS` text anywhere in `backend/`, frontend or `.env.example`. The only bank adapter is `BankOfAlexandriaGateway` (all methods raise) with `BANK_OF_ALEXANDRIA_*` settings. | Add MPGS names empty to `.env.example`. Keep the bank adapter (never delete). |
| 5 | Two bundle systems: new bundles go in `bundles.Bundle` | `payments.Order.bundle` is an FK to `courses.CourseBundle` only. `item_type` choices are `course` and `bundle`. `grant_entitlement` enrols courses only. `bundles.Bundle` (courses + simulations + career journeys, `UserBundle`) cannot be ordered today. `bundles.Bundle.price` is a plain Decimal; checkout reads `item.price`. | Order needs an additive way to point at `bundles.Bundle` (ADR-P07-003). Simulations and journeys need P13B to be granted. |
| 6 | Approval above threshold on refunds and exports | `RefundViewSet.approve` is gated by `CanApproveRefund` only. There is no amount rule and no audit row in `payments/views.py` or `admin_views.py` (grep for audit, empty). P06 `ops.services.requires_approval` is built but fails closed and not wired; its ADR-P06-007 says thresholds are open and nothing is enforced. | Owner now gave the values (section 6). P07 wires them after P06 approvals merges (ADR-P07-005). |
| 7 | Entitlement through `entitlements.grant_package` | No `entitlements` module on main. Entitlement is `Order.grant_entitlement()` (enrol in course or every course of a bundle). | Slice 1 keeps `grant_entitlement`. Call P13B later through one seam. |
| 8 | Statuses draft, review, scheduled, published, archived | `Course.STATUS_CHOICES` is draft, published, archived. No version history model for courses (`CourseRequest` is for requests). | Studio statuses are MISSING; slice 2. |
| 9 | Raw key `landing.topics.viewAll` on the landing page | The key text is not in `frontend/src` (grep, empty). Not reproduced on code. | Mark NOT REPRODUCED. A CI parity check is still missing. |

## 2. PART A classification

| Task | Status | Evidence |
|---|---|---|
| A1 Content Studio: tree editor, dnd order, learner preview | PARTIAL | `frontend/src/pages/AdminCourses.tsx` and course admin API exist (read by name only). No drag order, no side-by-side bilingual editor was seen. Depends on P01 Lesson linkage. |
| A1 Statuses, version history, publish quality gate | MISSING | `Course.STATUS_CHOICES` has 3 values. No revision model. `QualityStandard` is in `knowledge` (P02 A5 owns the check). |
| A1 Bulk actions with approval | MISSING | No bulk publish. Pricing has `BulkPricingUpdateView` and `AdminPricingBulkView` (`courses/urls.py`), pricing only. |
| A1 Question bank, media library | MISSING | Not found. |
| A1 Course versioning for enrolled learners | MISSING | No version FK on `CourseEnrollment`. |
| A2 Landing CMS | PARTIAL | `marketing.LandingPageContent` (fixed `section` choices, `is_active`), `Testimonial` (`order`), `BrandAsset`. Public `GET /marketing/landing-content/`. No schedule, no history, no section registry, no SEO fields, no bilingual editor seen. |
| A2 Missing-key CI check, link governance | MISSING | No script found. `safeRedirect.ts` exists for redirects only. |
| A3 `PromoCode` / `PromoRedemption` in `payments` | MISSING | Not in `payments/models.py`. Equivalent exists only for bundles (fact 1). |
| A3 Atomic redemption, race safety | REAL (legacy path) | `bundles/redemption.py`, tests in `bundles/tests_promo_redemption.py`. Not general (courses, plans, categories, segments, min order, stacking, per-user limit above 1, batch codes). |
| A3 Brute-force limit on code checks | REAL (legacy path) | `bundles/throttles.py`. Check whether it covers the checkout path before reuse. |
| A3 Checkout shows original, discount, final | PARTIAL | Backend returns the discounted `amount`. `Checkout.tsx` has no promo field and no promo text (grep, empty). Promo UI exists only in `AdminBundles.tsx` and `AdminNotifications.tsx` (admin side). |
| A3 Fulfilment through P13B | MISSING | P13B not on main. Seam: `Order.grant_entitlement()`. |
| A4 `E-YYYY-XXXXXXXX` references | MISSING | See fact 2. |
| A4 Four distinct IDs displayed | PARTIAL | Fields exist: `Order.id`, `reference`, `provider_reference`, `Transaction.id`. `OrderSerializer` was not read in depth; `AdminFinance.tsx` shows three tabs (overview, transactions, refunds). |
| A4 Transaction center: search, filters, detail, timeline | PARTIAL | `FinanceTransactionsView` filters status, provider, currency, search (reference, email, provider_reference). No date, product, promo filter. No detail view, no timeline, no webhook list per order, no ledger list per order endpoint. Models carry what a timeline needs: `Transaction`, `WebhookEvent.order`, `LedgerEntry.order`, `ReconciliationRecord.order`, `Refund.status_history`. |
| A4 Funnel events | PARTIAL | `Order.grant_entitlement` emits `order.paid` and `Refund.mark_completed` emits `payment.refunded` through `EventBus`. Earlier steps (pricing viewed, checkout started) not found. |
| A4 Actions: refund, mark manual paid, resend receipt, re-run entitlement, reconcile resolve | PARTIAL | Refund request, approve (`CanApproveRefund`) and staff `confirm` exist. Resend receipt, re-run entitlement, resolve reconciliation are MISSING. No reason field and no audit row on these actions. |
| A4 Finance dashboards | PARTIAL | `FinanceOverviewView`: gross, refunds, net, by currency, by provider, ledger balances. No revenue by course, bundle, category, promo, period; no AOV. |
| A4 `sandbox_fake` gateway | MISSING | `_GATEWAYS` has manual, stripe, paymob, fawry, bank_of_alexandria. |
| A4 Mastercard adapter behind flag | MISSING | See fact 4. |
| A4 Webhook framework | REAL | `payment_webhook` in `views.py`: 64 KB cap, signature before write, event id from signed payload, `WebhookEvent` unique (provider, event_id), idempotent. Tests: `test_webhook_security.py`. Missing: replay time window, dead-letter state, redacted payload store (only `payload_hash`), `verify_signature` is declared on the base class only. |
| A4b Checkout page: legal links, states | PARTIAL | `Checkout.tsx` has legal links, an honest pending state on 501, a free state, an error state. No cancel, expired, failed, return-route, resume-by-reference. |
| A4b Pending order expiry, reminder | MISSING | No expiry job. `created`/`pending` orders never expire. |
| A4b Price lock 30 min | MISSING | No `price_locked_until`. Server recomputes price each POST (edge case 2 holds). |
| A4b Subscriptions admin and dunning | PARTIAL | `Plan`, `Subscription`, `BillingService` (start, renew, cancel, process_period_end). No admin view, no retry schedule, no pause. |
| A4b Receipts and invoices | MISSING | No receipt model or number series (grep for receipt/invoice found none in payments code except text). |
| A4b Saved cards | MISSING | Needs gateway tokenization; blocked by owner inputs. |
| A4c Metric dictionary | MISSING | `docs/analytics/` does not exist on main. |
| A5 Read models and dashboards | PARTIAL | `analytics` app: `UserActivity`, `CourseAnalytics`, `UserLearningStats`, `PlatformMetrics`; views `admin_overview`, `user_growth`, `course_performance`. No `LearningEvent` on main (P03 owns it). No freshness stamp seen. |
| A5 Segment builder | MISSING | Not found. |
| A6 Win-back segments, campaigns | MISSING | Not found. Email infra (Gmail OAuth, SES) is in `core`. |
| A7 Report builder, exports | MISSING | Not found. `financial_export` permission exists, no export endpoint seen. |

## 3. Pack versus code conflicts and the rule taken

1. **Two bundle systems.** Never delete either. `BundleAdapter` (new, read-only first) exposes one shape: id, source (`course_bundle` or `bundle`), title EN/AR, courses, extra items, price in minor units, currency, is_purchasable. Orders keep working on `CourseBundle`. New bundles are created in `bundles.Bundle`. `CourseBundle` becomes read-only only after a migration ADR that is not part of slice 1. No double discount: the adapter returns one price; `BundlePromotion.discount` applies once through the promo engine.
2. **Two promo shapes.** `bundles.PromotionRedemption` (unique user + promotion, OneToOne order) stays. The new `payments.PromoRedemption` is separate and has its own unique constraints. A code belongs to exactly one engine; the engine reads `BundlePromotion` through an adapter and writes only through `bundles/redemption.py` for those codes.
3. **Reference format.** Pack wants `E-YYYY-XXXXXXXX`; code makes `E-PAY-%08d`. New orders get the new format only when the flag `ORDER_REF_V2` is on; old rows are never rewritten.
4. **Finance permissions.** `payments.FinancePermission` stays. P06 maps it to catalogue codes with `has_catalogue_permission` (adapter, same grants). P07 swaps its views to `HasPermission.for_code(...)` only after P06 merges.
5. **Pricing ownership.** `/admin/pricing` (course prices, FX rates, USD surcharge) is not touched. P13C extends it. P07 only shows price and discount at checkout.
6. **Admin shell.** No new admin framework. New P07 pages are tabs or routes in the P06 shell.

## 4. Ordered small tasks (all additive, all behind flags where they change behaviour)

Each task is one branch, one PR, regression tests for the touched flow. "Dep" names what must be on main first.

| # | Task | Files (new unless marked) | Migration | Tests | Dep |
|---|---|---|---|---|---|
| T1 | Finance audit trail: write one audit row (user, action, order or refund id, reason) in refund request/approve, `confirm`, reconciliation view. Add `reason` required for staff actions. | edit `payments/views.py`; new `payments/audit_helpers.py` | no | audit row per action; missing reason is 400; unchanged results for users | none (uses existing `core.AdminAuditLog`); switch to P06 `record()` later |
| T2 | Order reference v2 generator + unique partial index on non-empty `reference`. Flag `ORDER_REF_V2` default off. | edit `payments/models.py` (`save`); new `payments/references.py` | yes (constraint only, no data change) | format, no repeat in 10 000, old refs unchanged, flag off = old format | none |
| T3 | Transaction center API: order detail with timeline, ledger, webhooks (redacted), reconciliation, refunds; extra filters (date, product, promo, gateway ref, transaction id). | new `payments/admin_timeline.py`; edit `admin_views.py`, `urls.py`; new `payments/tests_admin_timeline.py` | no | timeline order, permission, N+1 count, filters | none; later `HasPermission` |
| T4 | Transaction center UI: search, filters, detail page, four IDs shown apart. | edit `frontend/src/pages/AdminFinance.tsx`; new component files; `en.json`, `ar.json` | no | vitest render, RTL snapshot | T3 |
| T5 | `sandbox_fake` gateway (test only) + guard that refuses it when `DEBUG` is false or `PAYMENTS_ENV=production`. MPGS names empty in `.env.example`. | edit `gateways.py`; edit `.env.example` | no | settings guard; full webhook happy path and duplicate on the fake | none |
| T6 | `PAYMENTS_ENABLED` guard (default false): non-manual providers refuse in `get_gateway` for creating checkout. | edit `gateways.py`, settings | no | off = 501 as today; manual unaffected | T5 |
| T7 | Promo engine core: `PromoCode`, `PromoRedemption`, service `payments/promo.py` (quote, hold, redeem, release, reverse), `BundlePromotion` adapter. Flag `PROMO_ENGINE_V2` default off; off = today's `quote()` path. | new `payments/promo.py`, `payments/tests_promo.py`; edit `payments/models.py`, `payments/views.py` (one call site) | yes (two new tables; Order is not changed, it keeps the code in `metadata` as today) | two-thread race on last use, per-user limit, min order, expiry, refund gives use back, adapter keeps old codes, 100% discount order | none (P13B for plan and category scope later) |
| T8 | Promo preview endpoint with throttle, and checkout UI: promo field, original, discount, final, server re-check on order create. | edit `views.py`, `urls.py`, `Checkout.tsx`; `en.json`, `ar.json` | no | throttle, wrong code gives one generic message, UI states | T7 |
| T9 | `BundleAdapter` read and price (no order change). | new `backend/api/bundles/adapter.py`, tests | no | both systems list in one shape; price in minor units | none |
| T10 | Order can point at `bundles.Bundle` (nullable `bundle_v2` FK, item_type `bundle_v2`), grant courses only; simulations and journeys wait for P13B. | edit `payments/models.py`, `serializers.py`, `views.py` | yes (nullable FK + choice) | order, pay, enrol; old `CourseBundle` order unchanged | T9, ADR-P07-003 |
| T11 | Pending order expiry job (rq) and `price_locked_until` (30 min, re-quote). Flag `ORDER_EXPIRY_ENABLED` default off. | new `payments/jobs.py`; edit `models.py` | yes (one nullable field) | expired after N min, paid orders untouched, re-quote on expiry | none |
| T12 | Receipt numbers: `Receipt` (number `E-R-YYYY-NNNNNN`, never reused, credit note link). PDF later. | new `payments/receipts.py`; edit `models.py` | yes (new table) | sequence under concurrency, credit note on refund, no edit of history | none |
| T13 | Refund and export approval wiring: refund over 1000 EGP needs a second super-admin; PII export needs super-admin approval. Reads `api.ops.services`. | edit `payments/views.py`; new `payments/approval_rules.py` | no | amount edge (1000.00 vs 1000.01), same person cannot approve, expired request | P06 approvals merged; ADR-P07-005 |
| T14 | Checkout states: return, cancel, expired, failed, resume by reference. `/checkout/return` and `/checkout/cancel` routes. Success only after server check. | edit `Checkout.tsx`; new `CheckoutReturn.tsx`; `App.tsx`, i18n | no | each state renders; no success from query string alone | T5 |
| T15 | Metric dictionary: `docs/analytics/METRICS.md` and an admin read-only list. | new doc, small view | no | list matches doc | none |

Slice 2 and later (named, not planned in detail): Content Studio statuses and versions (needs P01 Lesson link and P02 quality check), landing section registry with schedule and history, Mastercard hosted checkout code (needs owner inputs), subscriptions admin and dunning, finance dashboards by course/promo, segments, win-back, report builder. See ADR-P07-007 for the PART B items.

ADRs (same folder): ADR-P07-001 promo engine, 002 order reference, 003 bundle adapter and order link, 004 payments guard and Mastercard sandbox, 005 refund and export approvals, 006 receipts and credit notes, 007 PART B items.

## 5. What will not change

- Orders: no existing field, status, reference or row is rewritten or deleted. `Order.mark_paid`, `grant_entitlement`, ledger posting and refund state machine keep their behaviour. Existing tests in `payments/test_*.py` and `bundles/tests_promo_redemption.py` must pass unchanged.
- Payments live flag stays off. `manual` stays the only live provider. `PAYMENTS_ENABLED` is added with default false. No real provider call is made in slice 1.
- Mastercard stays sandbox: slice 1 adds env names (empty) and a test-only fake. No MPGS call code, no host, no credential.
- `BundlePromotion`, `PromotionRedemption`, `courses.CourseBundle`, `bundles.Bundle`, `FinancePermission`, `/admin/pricing` and `/admin/course-bundles` stay.
- No deploy, no data migration of old references, no change to course prices.
- AI content stays draft. No secret values in code, docs or env files.

## 6. Owner inputs and status

| # | Input | Status |
|---|---|---|
| 1 | Refund approval: over 1000 EGP needs a second super-admin | Given in the task brief. P06 ADR-P06-007 still says "values open"; reconcile when P06 merges (ADR-P07-005). |
| 2 | PII export needs super-admin approval | Given in the task brief. |
| 3 | Mastercard: host TEST and PROD, merchant id, API password, API version, webhook secret, operation (PURCHASE or AUTHORIZE), `PAYMENT_GATEWAY_MODE` | Pack says the owner has them; they go only into server env. Nothing was read or seen here. Needed before any MPGS code. Pack file 06 lists PURCHASE; 06 text also says "do not guess". |
| 4 | Return and cancel URLs, order id length limit (our `E-YYYY-XXXXXXXX` is 15 characters), refund permission and window, tokenization, settlement report format, bank test cards | Open (pack 06 items 10, 11, 12, 13, 15, 16). |
| 5 | Refund window and refund rules (7 days, under 30% progress) | Open, needs legal (edge cases 11, 12). |
| 6 | VAT split | Open, needs accountant (edge case 21). |
| 7 | Receipt wording and legal text | Open. Legal text is a hard stop for the agent; do not write it. |
| 8 | Promo stacking cap value | Open; default "best single discount wins" (edge case 17). |
| 9 | `PAYMENTS_ENABLED` name | Needs a yes: it is new (fact 3). |

## 7. Not checked

Tests, migrations, Postgres, browser, `AdminCourses.tsx` internals, `Landing.tsx` data use, `OrderSerializer`, analytics view bodies, throttle scope in `bundles/throttles.py`, P13B (absent). Risks: T2 and T7, T10, T11, T12 add migrations; each needs an up/down/up check on Postgres before merge.
