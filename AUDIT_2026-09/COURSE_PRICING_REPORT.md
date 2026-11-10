# Course Pricing System Update (EGP tiers) - Report

Branch: `feat/course-pricing-egp-tiers` (off `origin/main` 33ae035). Not deployed. Production untouched.

## Rules implemented
- Base currency EGP; whole-integer prices; approved points 200/250/300/350/400/450
  (`COURSE_PRICE_POINTS` setting, default those six).
- Single service: `backend/api/payments/pricing.py`. Other currencies are derived
  server-side from the EGP integer x admin-configured `ExchangeRate`, one ROUND_HALF_UP.
  EGP is never altered by conversion. Display only; checkout always charges EGP.
- Validation on backend (model validator, `clean()`, service, API) and frontend (`lib/pricing.ts`).
- Discounts: `apply_discount()` floors at the minimum price (no discount path exists in checkout today).

## Data (honest numbers)
The local DB holds 1 test course (free). The real ~55-course catalog exists only on production,
so "total audited / updated / distribution" must come from running on prod:
`audit_course_prices` then `apply_course_price_tiers` (dry-run, then `--apply`).
Tier assignment = complexity score (difficulty, duration, card count, category weight), spread
over the ladder with shares 15/20/20/20/15/10%. Equal scores share a price.

## Decisions needing owner awareness
1. Free courses stay free (Landing advertises "16 free courses"). Use `--include-free` to price them.
2. No exchange rates seeded. Owner must set them in `/admin/pricing` (REQUIRES FX PROVIDER
   CONFIGURATION). Until then only EGP is shown.
3. Bundles (`CourseBundle`) are not on the ladder; admin-set prices kept.
4. `Course.price` stays Decimal(10,2); whole-number rule is enforced in code, no data migration.

## Security finding (pre-existing, urgent)
Legacy `PATCH /api/v1/pricing/courses|bundles/<id>/update_pricing/` was effectively unauthenticated
(`@action(permission_classes)` is ignored under manual `as_view({...})` mapping). Fixed with
`get_permissions()`; regression test added. Likely live on production until this is deployed.

## Files
Backend new: payments/pricing.py, payments/signals.py, courses/pricing_ops.py, pricing_tiers.py,
views_pricing_admin.py, migration 0110, commands `audit_course_prices` / `apply_course_price_tiers`,
tests (test_pricing, test_price_tiers, test_pricing_admin).
Backend changed: settings/base.py, payments/{apps,fx,views}.py, courses/{models,serializers,serializers_pricing,views,views_pricing,urls,admin}.py.
Frontend new: lib/pricing.ts(+test), components/CoursePrice.tsx, pages/AdminPricing.tsx, components/admin-pricing/*.
Frontend changed: money.ts, api/{index,admin}.ts, App.tsx, AdminDashboard, CourseCatalog, CourseDetail, Landing, Pricing, Checkout, SEO, i18n en/ar.
Tables: only `courses_course` field metadata (migration 0110, AlterField, no SQL data change).
Data writes happen only via the command / admin API (audited in AdminAuditLog, JSON rollback snapshot).

## Test results
- Backend new: 31 + 26 + 34 pass. `manage.py check` clean; `makemigrations --check` no changes.
- `api.payments.tests.PaymentsFlowTest` 4 errors need a local Redis (ConnectionRefused); identical on
  baseline main, so pre-existing and environmental.
- Frontend: `tsc --noEmit` clean, vitest 20 pass, `vite build` ok.

## Remaining issues
- `AdminCourses.tsx` PATCHes a read-only endpoint (non-functional, left as is).
- Seed commands contain hardcoded old prices; they do not affect live data.
- AI course generator prompt mentions "49-99"; AI-created courses can be off-ladder until
  `apply_course_price_tiers --only-invalid` is run (audit flags them).
- Run the dry-run on prod and review before `--apply`.


---

## Update 2026-11-10: currency conversion, round-up, fixed USD surcharge

Branch `feat/pricing-usd-surcharge-ceiling` (off `main` c6dadc7).

### Formula (single function `api/payments/pricing.py::convert_course_price`)
    converted = EGP_base × rate(EGP→X) + surcharge_USD × rate(USD→X)     # rate(USD→X) = rate(EGP→X) / rate(EGP→USD)
    final     = round_up_price(converted, X)                               # ceiling, never down
- EGP: never converted, never surcharged; it is what checkout charges (verified by test).
- USD: always whole dollars (`PRICE_WHOLE_UNIT_CURRENCIES`, default `USD`).
- Other currencies: `PRICE_DISPLAY_DECIMALS` (default 0 = whole units), clamped to minor units, ceiling.
- Exact arithmetic (`fractions.Fraction`), so an exact 30.00 stays 30 and 30.0000001 becomes 31.
- If a needed rate is missing/stale (target, or USD when surcharge > 0) the quote is unavailable and the UI shows EGP only.

### Surcharge setting
- `PricingSettings.usd_surcharge` (payments, singleton row, migration `payments.0008`), default **0.00 USD**
  (initial value can be set with env `PRICING_USD_SURCHARGE_DEFAULT`).
- Edit: `/admin/pricing` → Exchange rates → "Fixed USD surcharge" (needs `payments.pricing_edit`), or Django admin.
- API: `GET/PUT /api/v1/pricing/admin/settings/` (0–1000, max 2 decimals; audited; caches cleared).

### Live exchange rates
- `manage.py sync_exchange_rates [--dry-run]` and `POST /api/v1/pricing/admin/rates/sync/` (needs `currency_manage`).
- Source `FX_RATES_SYNC_URL` (default `https://open.er-api.com/v6/latest/EGP`, free, no key, updated daily).
  Its terms require attribution ("Rates By Exchange Rate API") where rates are shown: owner decision, not added.
- A sync replaces manual rates for the synced currencies (manual rates remain possible if sync is not scheduled).

### Verified (local, live rates of 2026-11-10: 1 EGP = 0.018527 USD / 0.069353 SAR / 0.067919 AED)
| EGP | USD (+0) | SAR (+0) | AED (+0) | USD (+2) | SAR (+2) | AED (+2) |
|---|---|---|---|---|---|---|
| 200 | 4 | 14 | 14 | 6 | 22 | 21 |
| 250 | 5 | 18 | 17 | 7 | 25 | 25 |
| 300 | 6 | 21 | 21 | 8 | 29 | 28 |
| 350 | 7 | 25 | 24 | 9 | 32 | 32 |
| 400 | 8 | 28 | 28 | 10 | 36 | 35 |
| 450 | 9 | 32 | 31 | 11 | 39 | 38 |

Tests: `api.courses.test_currency_conversion` (26 new) + pricing/payments suites: 151 pass. Frontend vitest 22 pass, tsc clean, build ok.
Bundles (`CourseBundle`) still use their own display estimate (`CurrencyContext.formatFromBase`) without surcharge: out of scope (course prices only).
