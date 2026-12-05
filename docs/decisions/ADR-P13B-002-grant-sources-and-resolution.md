# ADR-P13B-002: Grant sources and resolution order

Status: proposed (slice 1). Default taken, owner may change.

## Context
Today a learner gets access by one route: a `CourseEnrollment` row (unique user + course, no source field). It is created by `Order.grant_entitlement()` (course or `courses.CourseBundle` only), by the free `enroll` action in `backend/api/courses/views.py`, and by `get_or_create` elsewhere. `payments.Subscription` rows can be made by `BillingService.start`, but no code calls it, `Order.item_type` has only `course` and `bundle`, and no view reads `Subscription.is_current`. A learner cannot buy a plan today, and a plan gives no feature.

Pack resolution order: user override > segment override > best active `UserPackage` (by `combine_rule`) > one-time purchases > org seat > `FeatureDefinition.default_value`.

## Decision
Keep the pack order and add the legacy rows as read-only virtual sources. Order, first match wins for `override`, otherwise combined by the feature's `combine_rule`:

1. `EntitlementOverride` for the user (active window).
2. `EntitlementOverride` for a segment. Segments do not exist yet (P07 A5). Slice 1 ships the nullable column and ignores it.
3. Active `UserPackage` rows (status active or grace, `starts_at <= now`, `ends_at` null or in the future), values from `PackageFeature`.
4. Virtual source `legacy_subscription`: a current `payments.Subscription` (`is_current`) whose plan is mapped by `Package.legacy_plan`. No mapped package means no feature from it (deny).
5. One-time grants: for course access only (see ADR-P13B-004).
6. Org seat. Slice 1 does not build it; the slot exists in the resolver as an empty source.
7. `FeatureDefinition.default_value` (free tier). A key with no `FeatureDefinition` row has no default and is denied.

`UserPackage.source` values: `order`, `promo`, `manual`, `org_seat`, `referral`, `migration`. A unique constraint on (`user`, `package`, `source`, `source_id`) makes `grant_package` idempotent for webhook retries (edge case 15).

Only a verified payment may create a `UserPackage` with source `order` (PR7). In slice 1 nothing calls `grant_package` from payments. `manual` needs the permission code `pricing.price.edit` (exists in the P06 catalogue branch) and an `AdminAuditLog` row.

## Consequences
The segment and org slots are empty but real, so P07 and the org phase add data without changing the resolver. Combining rules (`max`, `sum`, `or`, `override`) are pure functions with a test matrix.

## Rollback
Tables are additive. With the flag off (ADR-P13B-005) no request path reads them.
