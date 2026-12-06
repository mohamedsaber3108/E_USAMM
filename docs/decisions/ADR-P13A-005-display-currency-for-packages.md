# ADR-P13A-005: Package prices show in EGP only in slice 1

Status: proposed (slice 1). Default taken, owner may change.

## Context
Pack edge case 22: charge in EGP, show indicative FX with source and time. P13A Part B item 4 proposes regional pricing as an owner decision.

Code facts:
- `convert_course_price` (`payments/pricing.py`) computes: EGP base times rate, plus the fixed USD surcharge converted to the target currency, then rounded up. USD is whole dollars. Missing or stale rate returns None and the caller shows EGP.
- The surcharge is stored in `PricingSettings.usd_surcharge` (admin cap 1000 USD, two decimals). It is documented as a surcharge on "every converted course price".
- `quote()` takes a whole-EGP base and builds quotes for each display currency. `normalize_whole_price` rejects fractions.
- Rates come from `ExchangeRate` rows (manual or external sync); stale after `FX_RATE_STALE_HOURS` (default 48).
- `Pricing.tsx` uses `useCurrency` and `CoursePrice` for courses.

## Options
1. Run package prices through `quote()` and the same surcharge. Applies a course rule to subscriptions without an owner decision.
2. A separate surcharge for packages. New setting and a new price decision.
3. EGP only for packages now; reuse the course path later by owner decision.

## Decision
Option 3.
- `/pricing` package cards show the EGP amount and interval only.
- The public packages API returns `amount_minor` and `currency` (EGP). It returns no converted value.
- Nothing in the FX or surcharge code is edited.
- When the owner decides (OI-7), a later task reuses `convert_course_price` for whole-EGP amounts. Piastre amounts would be rejected by `normalize_whole_price`, so the seed requires whole EGP.

## Consequences
Non-Egyptian visitors see EGP for packages and converted prices for courses. This is a known gap until OI-7.

## Rollback
None needed. The cards read an API field; hide the section by leaving packages unpublished.
