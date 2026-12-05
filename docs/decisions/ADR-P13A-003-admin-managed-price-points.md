# ADR-P13A-003: Course price points become an admin setting; the default ladder does not change

Status: proposed (slice 1). Default taken, owner may change.

## Context
Pack P13A section 2 step 3: move `COURSE_PRICE_POINTS` into an admin-managed setting, keep `settings.COURSE_PRICE_POINTS` and `DEFAULT_PRICE_POINTS` as fallback, add 500 to the default tuple, do not break `payments/pricing.py` validators.

Code facts:
- `approved_price_points()` (`payments/pricing.py`) returns `settings.COURSE_PRICE_POINTS` or `DEFAULT_PRICE_POINTS = (200, 250, 300, 350, 400, 450)`. `base.py` line 136 reads env `COURSE_PRICE_POINTS`, default the same six values.
- Callers: `validate_course_base_price`, `is_approved_course_price`, `min_course_price`, `max_course_price`, and admin payloads (`approved_price_points` in `views_pricing_admin.py`).
- `Course.clean` blocks save when the price is not on the ladder. Checkout logs a warning for an unapproved price.
- `payments/test_pricing.py` asserts the default ladder and `max_course_price() == 450`.
- Frontend `lib/pricing.ts` has the same six values as a fallback. The admin API already returns the list.
- `PricingSettings` is a singleton (pk=1) with `usd_surcharge`; it clears price caches on save; admin writes use `CanEditPricing` and `_audit`.

## Options
1. Add 500 to `DEFAULT_PRICE_POINTS` now. Changes what admins may save today; picks a price point; breaks two existing test assertions.
2. New singleton model for the list. One more table.
3. One nullable JSON field on `PricingSettings`; read it first, then settings, then the default. Default tuple unchanged.

## Decision
Option 3.
- New field `course_price_points` (JSON list of whole positive integers, null by default). Null means today's ladder.
- `approved_price_points()` order: admin value, then `settings.COURSE_PRICE_POINTS`, then `DEFAULT_PRICE_POINTS`. An invalid stored list logs a warning and falls back.
- Cached with the existing price cache; `invalidate_price_caches()` clears it.
- Write path: extend `PUT pricing/admin/settings/`. Permission `CanEditPricing`. Audit row with before and after. Values validated: ascending, unique, whole, at most 12 entries, each at most the owner's cap (OI-14).
- Shortening the list is refused with 409 and the count of paid courses that would fall off, unless `confirm_legacy=true`. Existing courses are never rewritten (edge case 36).
- The owner decides whether 500 is added (OI-2). The code does not.
- `DEFAULT_PRICE_POINTS`, the env default, `Course.price` help text, and the six-value frontend fallback stay.

## Consequences
One nullable field migration. Existing tests stay green without edits. A paid course at 450 stays valid in any list that keeps 450.

## Rollback
Set the field to null in admin (back to today's ladder). Reverse the migration to remove the field.
