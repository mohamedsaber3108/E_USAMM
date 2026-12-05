# ADR-P13C-006: Course price points held in the database, with settings fallback

Status: proposed. Needs the owner to confirm whether 500 is allowed.

## Context
`approved_price_points()` in `backend/api/payments/pricing.py` reads `settings.COURSE_PRICE_POINTS` (env, default `200,250,300,350,400,450`) and falls back to `DEFAULT_PRICE_POINTS` (same six). Every course price write and the Summary and Rates tabs use it. Tests `courses/test_pricing_admin.py` (asserts the six values) and `payments/test_pricing.py` (asserts the tuple, uses `override_settings`) depend on it. P13A and pack 07 say the list is an admin setting with a code fallback, 200 to 500. Pricing today is edited by env change and deploy.

## Decision
1. Add a nullable JSON field `course_price_points` on the existing `PricingSettings` singleton. Null means "use settings". One additive migration.
2. `approved_price_points()` order: database value, then `settings.COURSE_PRICE_POINTS`, then `DEFAULT_PRICE_POINTS`. The result is cached with the existing price cache and cleared by `invalidate_price_caches()`.
3. Validation on write: whole numbers, unique, sorted, between 1 and 100000, at most 20 entries. A bad list is a 400 and nothing is written.
4. Removing a point does not touch any course. Courses off the list are reported as invalid by the existing `evaluate_course_pricing` and show in the Summary tab. Checkout is not changed. Whether checkout refuses a course whose price is off the list was not checked; T22 must test it and keep today's result.
5. Adding 500 to `DEFAULT_PRICE_POINTS` waits for the owner's yes. Until then the list changes only through the new endpoint or env.
6. The change is a price rule change. It writes an audit row with before and after. When `PRICING_APPROVALS_ON_COURSES` is on (ADR-P13C-002), it goes through approval.

## Consequences
Rate ladder previews and the sync command read the new list. Converted-price caches rebuild after a change.

## Rollback
Set the field to null. The list returns to the settings value.
