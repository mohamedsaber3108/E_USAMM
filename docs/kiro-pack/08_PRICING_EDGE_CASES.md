# 08 — Pricing, Payments & Entitlements: Edge Cases (each needs a rule + a test)

Default rules below are proposals; items marked 🔒 need owner/accountant/legal confirmation and go to OWNER DECISIONS in the phase report.

| # | Case | Default rule |
|---|---|---|
| 1 | Price changes while a learner is in checkout | Order locks price for 30 min (`price_locked_until`); after expiry re-quote. |
| 2 | Client sends a different price | Ignored; server recomputes from price book + promo. |
| 3 | Buying a course already owned | Blocked with message; link to course. |
| 4 | Bundle contains an owned course | Bundle price reduced by owned courses' share (floor at bundle rule minimum) or blocked — show breakdown. |
| 5 | Course purchased, later Plus subscribed | Course stays lifetime; offer "upgrade credit" (last course price within 30 days credited to annual plan). |
| 6 | Plus subscriber cancels | Access until period end; then Free; progress kept; paid lessons back to preview. |
| 7 | Upgrade Plus → Pro mid-period | 🔒 Default: immediate, charge prorated difference (days remaining) if gateway supports; else new period starts now with credit for unused days. |
| 8 | Downgrade Pro → Plus | Applies at renewal. |
| 9 | Renewal without stored card (no tokenization) | Reminder 3 days before + one-click checkout; grace (`Plan.grace_days`) then Free. |
| 10 | Failed renewal with tokenization | Retry schedule (day 1, 3, 5), notify, grace, downgrade. |
| 11 | Refund of a course after heavy use | 🔒 Egyptian consumer law + policy: default refund window 7 days and < 30% progress; certificate revoked on refund. |
| 12 | Refund of subscription | 🔒 Default: within 7 days of first charge only, full; later no refund, cancel at period end. |
| 13 | Refund when AI credits partly used | Refund unused credits value only. |
| 14 | Chargeback | Revoke entitlements, flag account, finance notification. |
| 15 | Duplicate webhook / webhook before redirect | Idempotent by gateway transaction id; entitlement granted once. |
| 16 | Payment success but entitlement job failed | Reconciliation job retries; admin alert; learner sees "processing" not failure. |
| 17 | Promo stacking (student + promo + bundle) | Default: best single discount wins, except auto-bundle may stack with student up to max cap (configurable). |
| 18 | Promo race (two tabs) | Atomic redemption; second gets clear error. |
| 19 | Promo brute force | Rate limit per user/IP; lockout; security alert. |
| 20 | 100% discount order | Allowed (free order) with no gateway call; still an Order + ledger. |
| 21 | Price rounding / VAT | 🔒 Displayed prices VAT-inclusive by default; store net + VAT split once accountant confirms; integers in minor units. |
| 22 | Display currency ≠ EGP | Charge in EGP; show indicative FX with source/time (existing FX engine). |
| 23 | Daily quota reset time | Midnight Africa/Cairo; shown in UI. |
| 24 | AI call fails after consuming quota | `refund_usage(idempotency_key)`. |
| 25 | Multiple free accounts to farm AI | Verified email required for AI; device/IP heuristics; optional phone verification flag. |
| 26 | Org seat removed | Seat user falls back to personal entitlements; progress kept. |
| 27 | Package version edited while users subscribed | Grandfather until renewal unless admin migrates with notice. |
| 28 | Feature removed from a package | Cannot remove from active version; create new version. |
| 29 | Student discount abuse | Verification + annual re-verification; documents deleted after decision. |
| 30 | Referral fraud | Reward only after referee's verified paid order not refunded within refund window. |
| 31 | Gift purchases | Out of scope v1 (propose later). |
| 32 | Installments | Only if bank supports; else no installments. |
| 33 | Simulation-verified certificate fee then fail | Fee includes 3 attempts across scenarios; extra attempts priced separately (admin). |
| 34 | Certificate after refund | Revoked; verification page shows revoked. |
| 35 | Timezone of subscription periods | Store UTC, display Cairo; period end at exact timestamp. |
| 36 | Legacy prices (450 max) vs new (500) | Existing courses unchanged; validators accept the new admin-managed point list. |
| 37 | Two bundle systems | Unified ordering via adapter; no double discounts; new bundles only in unified flow. |
| 38 | Price A/B tests | Only new visitors, never mid-checkout; disabled by default; 🔒 legal review. |
| 39 | Invoices/receipts numbering | Sequential `E-` series per year, never reused; credit notes for corrections. |
| 40 | Gateway down | Checkout shows maintenance message; orders not created as paid; status page/notification. |
