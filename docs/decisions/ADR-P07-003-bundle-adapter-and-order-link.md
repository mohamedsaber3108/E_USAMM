# ADR-P07-003: BundleAdapter and how an Order points at the new Bundle

Status: proposed

## Context
`courses.CourseBundle` (Masar and curated course groups, `/api/v1/admin/course-bundles`, price Decimal) is the only bundle an `Order` can reference (`Order.bundle` FK). `bundles.Bundle` (courses, simulations, career journeys, `BundlePromotion`, `UserBundle` progress) has its own API at `/api/v1/bundles/` and no order path. The pack says: do not delete either, build `BundleAdapter`, new bundles go to `bundles.Bundle`, `CourseBundle` becomes read-only later by a separate ADR.

## Options
1. Generic foreign key on Order. Hard to query and to index.
2. A new nullable FK `Order.bundle_v2` to `bundles.Bundle` and a new `item_type` value.
3. Store the bundle id in `Order.metadata`. No constraint, no joins.

## Decision
Step 1 (task T9, no migration): `BundleAdapter` in `backend/api/bundles/adapter.py`. It returns one read shape (source, id, titles, course ids, extra item ids, price in minor units, currency, is_purchasable). It never writes. Step 2 (task T10): option 2, one nullable FK and one choice value, additive. `grant_entitlement` for `bundle_v2` enrols the bundle's courses and creates the `UserBundle` row. Simulations and journeys are granted only after P13B provides the entitlement call; until then the order for a bundle with extra items is refused with a clear message, not half-granted. Owned-course rule (edge case 4): breakdown shown; price is not reduced in slice 1, the order is blocked if every course is owned (same as today).

## Consequences
One migration in T10. Admin lists both systems with a source label. `CourseBundle` stays writable until a later ADR sets the read-only date and a data plan. No double discount: the adapter returns one price, and a promo applies to it once.

## Rollback
T9 is read-only. T10 can be hidden by not exposing `bundle_v2` in the checkout serializer.
