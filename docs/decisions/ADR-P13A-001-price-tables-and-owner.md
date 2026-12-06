# ADR-P13A-001: Price tables live in `api.billing` and are created by P13A

Status: proposed (slice 1). Default taken, owner may change.

## Context
Pack 07 gives "feature/package/price data" to P13B. `ADR-P13B-001` says P13B slice 1 does not create `PackagePrice`, `CoursePriceTier`, `BundleRule` or `CreditPack`, because prices belong to P13A and P13C. Pack P13B (line 19 to 24) names those tables and their fields.

Code facts (main 6ac52b4):
- No `backend/api/billing` folder exists. The P13B tables are not on main.
- Prices today: `payments.Plan.price_minor` (monthly or annual only), `Course.price` (whole EGP), `courses.CourseBundle.price`, `bundles.Bundle.price` (plain decimals).
- `payments/billing.py` (`BillingService`) is called from nowhere else.

## Options
1. P13B creates all tables in one go. Contradicts the accepted ADR-P13B-001.
2. P13A creates the price tables inside `api.billing`, after P13B T1 gives the app.
3. P13A creates a separate app `pricebook`. Splits one domain over two apps.

## Decision
Option 2.
- New tables in `api.billing`: `PackagePrice`, `CoursePriceTier`, `BundleRule`, `CreditPack`, `CreditCost`.
- Money is integer minor units, currency EGP only. No django-money.
- Every table has a `status` (`draft`, `active`, `archived`). An active row is never edited; a new row supersedes it (edge case 28, PR6).
- No table has a default price. A migration creates no row.
- No org tables (P13B slice 2 and P07 B4).
- P13C edits and publishes these rows. P13A only reads them (public list) and seeds drafts.
- If P13B changes the app name, only import paths in T1 to T3 change.

## Consequences
Four migrations in P13A (T1 to T4). Each is additive. P13A cannot start T1 to T3 until P13B T1 is on main.

## Rollback
Reverse the migrations in reverse order. No existing table is touched. Seeded draft rows go with the tables.
