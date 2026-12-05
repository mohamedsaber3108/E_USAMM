# P13A Slice 1 Plan: Pricing Strategy and v1 Price Book (draft data only, no live price)

Base: main 6ac52b4. Branch: eusam/docs-p13a-plan. Docs only: no code, tests or migrations were changed.

Method: read the pack files (01, 02, 07, 08, P13A, and P13B for model names) and real code. Status docs were not trusted. Nothing was run: no tests, no Postgres, no browser, no live database. Plans for P07 and P13B were read from main (`docs/decisions/P07-SLICE1-PLAN.md`, `P13B-SLICE1-PLAN.md`, `ADR-P13B-001`).

Code read in full or in large part: `backend/api/payments/{pricing,fx,money,billing}.py`, `payments/models.py` lines 600 to 830 (Plan, Subscription, FinancePermission, ExchangeRate, PricingSettings), `courses/views_pricing_admin.py` (settings view, permission classes), `courses/models.py` (`validate_whole_egp_amount`, `Course.pricing_type`, `Course.price`), `courses/urls.py` (pricing routes), `frontend/src/pages/Pricing.tsx` (first 120 lines). Read by grep only: `payments/views.py` checkout lines, `AdminPricing.tsx`, `frontend/src/lib/pricing.ts`, `bundles/models.py`, `payments/test_pricing.py`.

Owner rule used in this plan: pricing is an owner decision. This plan picks no price, tier, threshold, discount or quota. Every number in the pack (P13A section 1) is a pack proposal. Each one is listed in section 6 as an owner input. The seed task loads numbers from one data file that the owner reviews first (ADR-P13A-002).

## 1. Facts that change the plan (code against pack)

| # | Pack says | Code says | Effect |
|---|---|---|---|
| 1 | Order is P13B then P13A then P13C. P13A seeds Feature, Package, PackagePrice, PackageFeature, credit packs, tiers, bundle rules | There is no `backend/api/billing` folder on main (listed `backend/api`: no `billing`). P13B slice 1 plan exists, no code. `ADR-P13B-001` says slice 1 creates NO `PackagePrice`, `CoursePriceTier`, `BundleRule` or `CreditPack`: "prices belong to P13A and P13C". | P13A owns those four tables (ADR-P13A-001). Every P13A task waits for P13B T1 (app, `Package`, `PackageFeature`) and the seed waits for P13B T2 (registry keys). |
| 2 | `seed_price_book_v1` inserts everything with `status=draft` | `Package` status (`draft`, `active`, `archived`) is in the P13B pack (line 19) only. Nothing exists in code. | Draft status is a P13B model field. P13A adds the same status to its own tables. |
| 3 | Move `COURSE_PRICE_POINTS` into an admin-managed setting; keep settings and `DEFAULT_PRICE_POINTS` as fallback; add 500 to the default tuple | `payments/pricing.py` `approved_price_points()` reads `settings.COURSE_PRICE_POINTS` or `DEFAULT_PRICE_POINTS = (200, 250, 300, 350, 400, 450)`. `base.py` line 136 reads env `COURSE_PRICE_POINTS`, default `200,...,450`. Nothing reads an admin value. `PricingSettings` (singleton pk=1) holds only `usd_surcharge`. `payments/test_pricing.py` asserts the default ladder and `max_course_price() == 450` (lines 30 to 35). `Course.price` help text says "(200/250/300/350/400/450)". Frontend `lib/pricing.ts` line 18 holds the same six points as a fallback. | Add a nullable field on `PricingSettings` and read it first (ADR-P13A-003). Do NOT change the default tuple in slice 1: adding 500 changes what admins may save today, and which points exist is an owner input. |
| 4 | Plus and Pro have monthly, quarterly and annual prices | `Plan.INTERVALS` is monthly or annual only. `BillingService._period_delta` gives 365 days for annual, else 30. No quarterly interval exists. `Order.item_type` is `course` or `bundle`; a plan or package cannot be ordered (`payments/views.py` lines 46 to 173). `BillingService` is called from nowhere except its own file (grep). | Slice 1 stores quarterly in `PackagePrice` only. Nothing sells a package. Quarterly selling waits for P07 and a subscription ADR. |
| 5 | Existing `payments.Plan` rows map to Packages through an adapter | No code creates `Plan` rows: migration `0005` is schema only, `payments/management` has only `sync_exchange_rates`. Live rows were not read. | The adapter is read-only and optional (`Package.legacy_plan`). Live `Plan` count is an owner or Lead check (section 7). |
| 6 | Seed promotions (launch month 99, first purchase 20 percent, student 40 percent, referral, win-back, upgrade credit) | `PromoCode` does not exist (P07 T7 not merged). Only `bundles.BundlePromotion` exists. No student verification model, no referral model, no upgrade-credit code found (grep of `models.py` for student or referral found only `courses/models.py`, not read in depth). | Seed promotions wait for P07 T7. Student price rows are `PackagePrice.is_student_price`. Referral, verification, upgrade credit: MISSING, slice 2 (ADR-P13A-004). |
| 7 | AI credit packs and credit costs | P13B T5 plans `CreditWallet` and `CreditLedger`. Packs and costs are not in P13B slice 1. | P13A adds `CreditPack` and `CreditCost` (static price and cost tables). No sale (ADR-P13A-001). |
| 8 | Course tiers with hours and simulation counts, "suggested automatically from duration/simulations" | `Course.price` is the only price field. No tier field. Whether `Course` stores duration in hours was not checked. | `CoursePriceTier` only validates and suggests. It never writes `Course.price`. Auto-suggest waits for a duration check (slice 2). |
| 9 | Public `/pricing` reads packages from the API | `Pricing.tsx` calls `/pricing/courses/` and `/pricing/bundles/` only (public, AllowAny). It shows free and paid course counts and bundle cards. It has no package, plan or interval text. | Add a packages section that renders only when the API returns active public packages. Before the owner publishes, the page is unchanged. |
| 10 | Display currency: "charge in EGP, show indicative FX" (edge case 22) | The surcharge and round-up formula (`convert_course_price`) is written for course prices: base times rate plus USD surcharge, ceiling. USD is whole dollars. `quote()` takes a whole-EGP base. `validate_whole_egp_amount` rejects any fractional value, so every course price is whole EGP. | Whether package prices get the surcharge is an owner input. Default taken: packages show EGP only in slice 1 (ADR-P13A-005). `amount_minor` on `PackagePrice` may hold piastres; the pack prices are whole EGP, and the seed rejects fractions. |
| 11 | Prices are VAT-inclusive by default; store net plus VAT once the accountant confirms | No VAT field on `Order`, `Plan` or `PricingSettings` (grep `vat` in `payments/models.py`: empty). | No VAT field in slice 1. Owner input. |
| 12 | Existing paid courses keep their price | The seed command never opens `Course`. `Course.clean` blocks save when `evaluate_course_pricing` finds a problem (`courses/models.py` line 429). Checkout recomputes price from `item.price` and warns if it is not an approved point (`payments/views.py` lines 103 to 112). | Slice 1 touches no course price. Legacy 450 and any future 500 coexist only if the list is widened first (edge case 36). |
| 13 | Pricing admin is P13C; P07 owns promo and checkout display | `/admin/pricing` has three tabs: courses, summary, exchange rates (`AdminPricing.tsx` lines 33 to 215). Routes under `courses/pricing/admin/*`. Permissions: `IsAdminUser` for reads, `CanEditPricing` for writes, `CanManageCurrency` for rates. Audit uses `core.AdminAuditLog` (`_audit`). | P13A adds no admin page. Draft review is read-only Django admin until P13C. Settings writes reuse `CanEditPricing` and `_audit`. |

## 2. PART A classification

| Item (pack section) | Status | Evidence |
|---|---|---|
| 1.1 `FeatureDefinition` keys for the learner table | MISSING | No `billing` app. Keys are seeded by P13B T2, not P13A. |
| 1.1 `Package` rows (Free, Course Purchase, Plus, Pro) | MISSING | No model. Existing `payments.Plan` has `code`, `price_minor`, `interval`, `trial_days`, `grace_days` and nothing else of the package shape. |
| 1.1 `PackageFeature` values (limits, roles, shares) | MISSING | P13B T1 creates the table. P13A supplies the values. |
| 1.1 `PackagePrice` (monthly, quarterly, annual) | MISSING | `Plan.price_minor` is the only plan price. No quarterly. |
| 1.2 Course price tiers | MISSING | No tier model. Ladder exists as a flat list (`approved_price_points`). |
| 1.2 Allowed price points 200 to 500, admin-managed | PARTIAL | Ladder validators are REAL (`validate_course_base_price`, `is_approved_course_price`, `apply_discount` floor, tests in `test_pricing.py`). The list is settings or code only. |
| 1.2 Whole-EGP rule | REAL | `normalize_whole_price` and `validate_whole_egp_amount` on `Course.price`. |
| 1.3 Bundle rules (any 3, any 5, career track) | MISSING | `bundles.Bundle.price` and `CourseBundle.price` are plain stored prices. No rule table, no auto-bundle. |
| 1.3 Diploma, instructor-led, stand-alone certification products | MISSING | No product model. Program ownership is P10. |
| 1.4 Credit packs and credit costs | MISSING | `payments.LedgerEntry` is money only. |
| 1.5 Seed promotions | MISSING | `PromoCode` absent (P07 T7). `BundlePromotion` is REAL for bundles (percent or fixed). |
| 1.6 Organization plans | MISSING | No org model. Pack says "implement data model now": P13B defers org tables (P13B plan section 2). Conflict, rule in section 3. |
| 2.1 `seed_price_book_v1 [--dry-run]` | MISSING | `payments/management/commands` has `sync_exchange_rates` only. |
| 2.3 Admin-managed price points with fallback | PARTIAL | Fallback chain exists; the admin layer does not. |
| 2.4 Legacy mapping (`Plan`, `Bundle`, `CourseBundle`, `BundlePromotion` keep working) | PARTIAL | They work today and nothing replaces them. The adapter is MISSING. |
| 2.5 `/pricing` reads packages from the API | MISSING | See fact 9. |
| FX display, USD surcharge, round-up | REAL | `fx.py`, `pricing.py`, admin routes `pricing/admin/rates/` and `pricing/admin/settings/`, cap 1000 USD, two decimals, audit row on every change. |
| Addendum `practice.*` price rows | MISSING | Keys are P13B T2. Values are P13A owner inputs. |
| Part B (validate after 60 days, installments, scholarship, regional pricing) | MISSING | Needs real data. See section 8. |

## 3. Pack versus code conflicts and the rule taken

1. **Who owns price tables.** Pack 07 says P13B owns "feature/package/price data". `ADR-P13B-001` defers `PackagePrice`, `CoursePriceTier`, `BundleRule`, `CreditPack` to P13A and P13C. Rule: the tables live in `api.billing`, are created by P13A tasks, and P13C edits them (ADR-P13A-001).
2. **Seed numbers versus the owner rule.** The pack calls its numbers "initial proposal" and "seed data, not hard-coded". The owner rule says never pick a price. Rule: the seed code holds no number. One reviewed data file holds them. The owner signs the file before the seed task merges, and every row is `draft` (ADR-P13A-002).
3. **Ladder default.** Pack: add 500 to the default tuple. Code and tests: default max is 450. Rule: build the admin-managed list, keep the default as is, and let the owner enter the list (ADR-P13A-003). Tests that assert 450 stay valid.
4. **Quarterly.** `Plan` has no quarterly. Rule: quarterly lives in `PackagePrice`; nothing sells it in slice 1.
5. **Org data model.** Pack P13A: "implement data model now". P13B: org tables deferred. Rule: P13A adds no org table. The org prices stay rows in the data file with `kind=org`, loaded as `Package` plus `PackagePrice` per seat per year. Seats and invoicing are P07 B4 and P13B slice 2.
6. **Seed promotions.** Pack: seed them as draft. Code: no engine. Rule: the seed prints "skipped: promo engine not on main" for each (ADR-P13A-004).
7. **Existing prices.** Pack: existing courses keep price. Rule: seed never reads or writes `Course`, `Plan`, `Bundle`, `CourseBundle` or `BundlePromotion`.
8. **Surcharge on packages.** Course formula adds a USD surcharge. Pack is silent for packages. Rule: EGP only for packages until the owner says (ADR-P13A-005).
9. **Status of promotions on `/pricing`.** Pack says no hard-coded prices. Rule: the page shows no package text when the API returns none.

## 4. Ordered small tasks (all additive; each is one branch and one PR; each at most one day)

"Dep" names what must be on main first. P13B T1 and T2 are not merged (checked: no `api/billing`). Migration numbers: "migration: yes (number from the Lead)".

### Layer 1: model and migration

| # | Task | Files (new unless marked) | Migration | Tests | Dep |
|---|---|---|---|---|---|
| T1 | `PackagePrice`: package FK, interval (`monthly`, `quarterly`, `annual`, `one_time`), `amount_minor`, currency EGP only, `is_student_price`, `valid_from`, `valid_to`, status (`draft`, `active`, `archived`). Rows for an active package cannot be edited, only superseded. Read-only Django admin. | edit `backend/api/billing/models.py`, `admin.py`; new `billing/tests_price_models.py` | yes (number from the Lead) | negative amount refused; non-EGP refused; overlap of two active rows for the same package, interval and student flag refused; active row edit refused; new row with future `valid_from` allowed | P13B T1 |
| T2 | `CoursePriceTier` (code, names EN/AR, `allowed_points` JSON, `rules` JSON) and `BundleRule` (type, `n`, `discount_percent`, `max_discount_minor`, window). Validators only: a tier never writes `Course.price`. | edit `billing/models.py`, `admin.py`; new `billing/tests_tiers.py` | yes (number from the Lead) | percent outside 0 to 100 refused; `allowed_points` must be whole positive integers; tier code unique; no import of `courses` in the model | P13B T1 |
| T3 | `CreditPack` (code, credits, `amount_minor`, `expires_days`) and `CreditCost` (action key, cost). Static tables. No sale, no wallet change. | edit `billing/models.py`, `admin.py`; new `billing/tests_credit_tables.py` | yes (number from the Lead) | credits and cost positive; action key unique; no write to `CreditWallet` | P13B T1 |
| T4 | Admin-managed price points: nullable JSON `course_price_points` on `PricingSettings`; `approved_price_points()` reads it first, then `settings.COURSE_PRICE_POINTS`, then `DEFAULT_PRICE_POINTS`. Cached, cleared by `invalidate_price_caches`. Default tuple unchanged. | edit `payments/models.py`, `payments/pricing.py`, `payments/admin.py` (if it lists the settings); new `payments/test_price_points_setting.py` | yes (number from the Lead; one nullable field, no data change) | null gives today's ladder (existing `test_pricing.py` unchanged and green); admin list wins; invalid list falls back and logs; cache cleared on save | none |

### Layer 2: API

| # | Task | Files | Migration | Tests | Dep |
|---|---|---|---|---|---|
| T5 | Admin API for price points: extend `AdminPricingSettingsView.put` with `course_price_points` (whole positive integers, ascending, at most 12 values, each at most a cap named by the owner). Permission `CanEditPricing`. Audit row with before and after. Reject a list that makes an existing paid course price fall outside the ladder unless `confirm_legacy=true`, and return the affected count. | edit `courses/views_pricing_admin.py`; new `courses/tests_price_points_api.py` | no | permission matrix (reader gets 403 on write); audit row written; affected-course count correct; ladder shrink without confirm is 409; `AdminPricingSummaryView` shows the new list | T4 |
| T6 | Public read `GET /api/v1/billing/packages/`: packages that are `active` and `public`, with active prices and the feature list. AllowAny, cached, no user data. Empty list while nothing is published. | new `billing/views.py`, `serializers.py`; edit `billing/urls.py`, `api/urls.py` (one include) | no | draft and archived never appear; scheduled `valid_from` in the future hidden; response has no internal ids beyond the code; query count fixed; empty array on a fresh database | T1 |

### Layer 3: seed and legacy map

| # | Task | Files | Migration | Tests | Dep |
|---|---|---|---|---|---|
| T7 | Price book data file `backend/api/billing/price_book_v1.json` with every pack number, each key tagged `"source": "pack proposal, owner to confirm"`. The file is the only place numbers appear. A test lists every key so the owner can read the diff. | new `billing/price_book_v1.json`, `billing/tests_price_book_file.py` | no | JSON loads; amounts are whole EGP; no duplicate keys; every `PackageFeature` key exists in the P13B registry; every price row names a package in the file | none (owner sign-off OI-1 before merge) |
| T8 | Command `seed_price_book_v1 [--dry-run]`: reads the file, creates Packages, `PackageFeature` values, `PackagePrice`, tiers, bundle rules, credit packs and costs, all `status=draft`, `public=False`. Idempotent. Skips an existing key and never overwrites. Prints a count of created, skipped and "promo engine not on main". Never opens `Course`, `Plan`, `Bundle` or `CourseBundle`. | new `billing/management/commands/seed_price_book_v1.py`, `billing/price_book_loader.py`, `billing/tests_seed_price_book.py` | no | run twice, same counts; admin edit survives a second run; dry run writes nothing; all rows draft and not public; no `Course.price` change (row hash before and after); a fraction in the file fails the run | T1, T2, T3, T7, P13B T2 |
| T9 | Legacy adapter `billing/legacy_map.py`: read-only function listing each `payments.Plan` with a suggested `Package` match (by interval and price) and each `CourseBundle` and `bundles.Bundle` price. No write. Management command `report_price_book_legacy_map`. | new `billing/legacy_map.py`, management command, `billing/tests_legacy_map.py` | no | no row changes; handles zero `Plan` rows; unmatched plan listed, not guessed | T1 |

### Layer 4: frontend

| # | Task | Files | Migration | Tests | Dep |
|---|---|---|---|---|---|
| T10 | `/pricing` packages section: new component renders cards from T6 only when the list is not empty; one card per package with its prices per interval; EGP only; no hard-coded number; RTL and Arabic keys; existing catalog and bundles unchanged. | new `frontend/src/components/pricing/PackageCards.tsx`; edit `frontend/src/pages/Pricing.tsx`, `locales/en.json`, `locales/ar.json` | no | vitest: empty list renders nothing and leaves the page snapshot unchanged; two packages render; Arabic digits; API error hides the section | T6 |
| T11 | Frontend fallback list: `lib/pricing.ts` `DEFAULT_PRICE_POINTS` kept as is; admin courses tab reads `approved_price_points` from the API (already returned). Add a test that no price list is hard-coded in `CoursesTab` and the course price input. Fix only a real hard-coded 450 if the test finds one. | edit `frontend/src/lib/pricing.test.ts`; maybe `components/admin-pricing/CoursesTab.tsx` | no | list from API of `[200, 500]` is used in the select; fallback only when the API lacks the field | T5 |

### Layer 5: admin

| # | Task | Files | Migration | Tests | Dep |
|---|---|---|---|---|---|
| T12 | Price points control on `/admin/pricing` (Exchange rates tab, next to the surcharge): show the current list, edit as numbers, confirm dialog with the affected-course count from T5, success and error toasts, EN and AR text. No package editor (P13C). | edit `frontend/src/pages/AdminPricing.tsx`, `components/admin-pricing/RatesTab.tsx`, `frontend/src/api/admin.ts`, locale files | no | vitest: shows list; confirm needed; 409 message shown; reader role sees it disabled | T5 |

### Layer 6: tests across layers

| # | Task | Files | Migration | Tests | Dep |
|---|---|---|---|---|---|
| T13 | Invariant tests for the whole slice: after the seed, every price stays EGP integer; no `Order`, `Plan`, `Subscription`, `Course.price`, `Bundle.price` row changes; `quote()` output for 200 to 450 is identical before and after (golden dict from today's `test_pricing.py` values); checkout still rejects a client price (edge case 2) and a non-approved point. | new `billing/tests_p13a_invariants.py` | no | as listed | T8, T4 |

Order: T4 and T7 first (no dependency on P13B), then T1, T2, T3 once P13B T1 is on main, then T5, T6, T8, T9, then T10 to T12, then T13. After T4, T5 and T12 the owner can change the ladder with no package code at all.

ADRs (same folder): ADR-P13A-001 price tables and owner, 002 seed from one reviewed file, 003 admin-managed price points, 004 promotions and missing engines, 005 display currency for packages.

## 5. What will not change

- No price, tier, threshold, discount, quota or package value is set in code. The default price ladder stays 200 to 450.
- No live price: every seeded row is `draft` and not public. Nothing goes live from code (pack P13A section 2, step 2).
- `Course.price`, `Course.pricing_type`, `payments.Plan`, `Subscription`, `BillingService`, `ExchangeRate`, `PricingSettings.usd_surcharge`, `convert_course_price`, `quote()`, `validate_whole_egp_amount`, `apply_discount`, `bundles.Bundle`, `courses.CourseBundle`, `BundlePromotion`, `FinancePermission` and all `/admin/pricing` routes keep their behaviour. Existing tests in `payments/test_pricing.py`, `test_fx.py` and `bundles/tests_promo_redemption.py` pass unchanged.
- No checkout change. Packages cannot be ordered. `PAYMENTS_ENABLED` stays off and payments stay stubbed (P07 owns the name and the guard).
- No FX, surcharge or rounding change.
- No new dependency. No secrets. No deploy. No delete.
- AI-created content stays draft.

## 6. Owner inputs (every one is an owner decision; none is chosen here)

| # | Input | Status |
|---|---|---|
| OI-1 | Confirm or edit the price book file (T7): all package prices per interval (Plus 249 / 649 / 1,999; Pro 449 / 1,199 / 3,599 are pack proposals), course purchase tier prices, diploma range, program range, certification fees, credit packs and costs, org seat prices and floor | Open. Gate for T8. |
| OI-2 | Course tier ranges and points (200 to 500 in steps), the 500 top point, and whether the default ladder changes | Open. Default taken: no change to the default ladder; the owner enters the list in admin (T12). |
| OI-3 | Feature quotas per package (messages a day, grading a month, forecast credits, advisor consults, practice items, mock exams) | Open. Registry defaults are P13B's (equal to today). |
| OI-4 | Bundle discount percents (any 3, any 5, career track) and the cap | Open. |
| OI-5 | Discount percents: launch month price, first purchase, student, referral reward, win-back maximum, early bird, installment surcharge | Open. Promo engine absent (ADR-P13A-004). |
| OI-6 | Student discount rule and verification method (academic email or document review) | Open. No model exists. |
| OI-7 | Whether package prices show a USD or other currency, and whether the USD surcharge applies to them | Open. Default taken: EGP only (ADR-P13A-005). |
| OI-8 | VAT: inclusive or exclusive display, and the net and VAT split | Open. Needs the accountant (edge case 21). |
| OI-9 | Quarterly billing: sell it or not, and the period length (the code has 30 and 365 days only) | Open. |
| OI-10 | Upgrade rules Plus to Pro, downgrade timing, proration (edge cases 7, 8) | Open, needs owner. |
| OI-11 | Refund window and progress limit for courses and plans (edge cases 11, 12) | Open, needs legal. |
| OI-12 | Credit expiry (pack: 12 months) and refund of unused credits | Open. |
| OI-13 | Org plan seat bands and prices, and whether the data model starts now or with P07 B4 | Open. Default taken: no org table in slice 1. |
| OI-14 | Cap for the course price points list (largest allowed value) used by T5 | Open. |
| OI-15 | Whether to keep the Arabic and English names and badges text on the packages | Open. Seed leaves Arabic names empty and marked for owner text. |
| OI-16 | Price A/B tests and regional pricing | Open. Out of slice 1. Legal review needed (edge case 38). |
| OI-17 | App name `billing` or `entitlements` | Inherited from ADR-P13B-001. Default taken: `billing`. |

## 7. Not checked

Tests, migrations, Postgres, browser. The live database: the number of `Plan` rows, `Subscription` rows, paid courses, and the courses priced at 450 or outside the ladder were not read (OWNER: check with a read-only count before T5 goes to staging). `courses/models.py` was read only near the pricing fields: duration fields, a hours field for tier suggestion, and a student or referral model in `courses` were not looked at. `AdminPricing.tsx`, `CoursesTab.tsx` and `RatesTab.tsx` were read by grep only. `payments/views.py` checkout read by grep only. `bundles/models.py` price fields by grep only. `payments/admin.py` was not read in full. P13B and P13C code is absent from main; only plans and pack text were read, so model names and flag names for P13B are plan names, not code. `docs/decisions` ADRs for P13B 002, 003 and 006 were not read. Risks: T1, T2, T3 and T4 add migrations; each needs an up, down, up check on Postgres. T5 can lock a course price outside a shortened ladder; the confirm and count step is the guard.
