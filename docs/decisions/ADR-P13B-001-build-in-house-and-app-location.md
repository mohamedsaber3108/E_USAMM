# ADR-P13B-001: Build in-house, in a new app `api.billing`, money tables later

Status: proposed (slice 1). Default taken, owner may change.

## Context
Pack P13B and decision PR4 say: no Lago, OpenMeter or Kill Bill; money stays integer minor units; do not add django-money. The pack puts the models in a new app `billing` and the service in `backend/services/entitlements.py`.

Code facts (main 1f1da39):
- No `billing` app and no `entitlements` module exist. `INSTALLED_APPS` in `backend/config/settings/base.py` lists `api.payments`, `api.bundles`, `api.practice` and others, not `api.billing`.
- `backend/api/payments/billing.py` already exists (`BillingService`). Nothing calls it (grep for `BillingService` and `process_period_end` finds only that file). A new app named `billing` has a different dotted path (`api.billing`) so there is no import clash, but the two names are easy to confuse.
- P06 adds an `access` app (branch `origin/eusam/feat-p06-access-models`) with models `Role`, `UserRole`, `Grant`. Those are staff permissions, not learner entitlements. A model named `Grant` already exists there.

## Options
1. Put the models in `payments`. Mixes a learner-access concept into the money app.
2. New app `api.billing` (pack name).
3. New app `api.entitlements`. Clear name, differs from the pack.

## Decision
Option 2, pack name `api.billing`, because the pack, P13A and P13C all refer to it. Rules that avoid the confusion:
- Entitlement models never use the class name `Grant`. Use `UserPackage` and `EntitlementOverride`.
- The service lives at `backend/services/entitlements.py` (pack). Nothing in `api.payments.billing` is edited or moved.
- Slice 1 creates only the tables that decide access: `FeatureDefinition`, `Package`, `PackageFeature`, `UserPackage`, `EntitlementOverride`, `UsageCounter`, `UsageEvent`, `CreditWallet`, `CreditLedger`.
- Slice 1 does NOT create `PackagePrice`, `CoursePriceTier`, `BundleRule`, `CreditPack`, `OrgAccount`, `OrgSeat`, `OrgAdmin`, `UserEntitlement`. Prices belong to P13A and P13C. `Package.legacy_plan` points at `payments.Plan`, so existing plan prices stay the only price source until then.

## Consequences
One new app and one migration per task (all additive). If the owner prefers `api.entitlements`, only the app label and import paths change in task T1.

## Rollback
Remove the app from `INSTALLED_APPS` and reverse its migrations. No existing table is touched.
