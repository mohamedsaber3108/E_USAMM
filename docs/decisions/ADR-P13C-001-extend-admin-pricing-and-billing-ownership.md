# ADR-P13C-001: Extend `/admin/pricing`; package and price data live in `api.billing`

Status: proposed.

## Context
Pack 07 says P13B owns feature, package and price data, and P13C is the UI inside the P06 shell that extends `/admin/pricing` and replaces nothing. On main, `/admin/pricing` has three tabs (`courses`, `summary`, `rates`) in `frontend/src/pages/AdminPricing.tsx`, backed by `backend/api/courses/views_pricing_admin.py` and `pricing_ops.py`. The P13B billing skeleton (branch `eusam/feat-p13b-billing-skeleton`) has `FeatureDefinition`, `Package`, `PackageFeature` and no price model. `payments.Plan` holds one price per row and is used by no view.

## Decision
1. New tabs (`packages`, `features`, `history`) are added to the same page. The three existing tabs and their endpoints are not changed or moved.
2. `PackagePrice` and the display fields (EN/AR names, kind, badge, sort order, `is_public`, `is_active`) are added to `api.billing` with additive migrations. P13C does not create a second package or price table.
3. Admin endpoints for packages, features, overrides and history live in `api.billing` under `/api/v1/pricing/admin/`. Course, rate and surcharge endpoints stay in `courses` under the same prefix.
4. `payments.Plan` and `Subscription` stay. `Package.legacy_plan` maps them. `PackagePrice` is the price of a package version; `Plan.price_minor` is not read or written by P13C.
5. Every write goes through a service function, never straight from a view (same pattern as `pricing_ops`).

## Consequences
Two apps hold pricing data (`payments`, `billing`). That already holds today. The page stays one route and one menu entry.

## Rollback
Hide the new tabs behind the permission check; drop no table.
