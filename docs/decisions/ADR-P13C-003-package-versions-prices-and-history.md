# ADR-P13C-003: Package versions, scheduled prices and history are append-only

Status: proposed.

## Context
Pack edge cases 27 and 28: a package version edited while users subscribe is grandfathered until renewal; a feature cannot be removed from an active version. The P13B skeleton blocks edits of `PackageFeature` when its package is `active` and has `Package.new_version()`. No price model exists. `AdminAuditLog` on main records `changes` JSON, no reason column (the reason and approval id columns come with a P06 migration).

## Decision
1. `PackagePrice` rows belong to a package version and are frozen once that version is `active` (same guard as `PackageFeature`). To change a price: clone the version, edit the draft, publish.
2. Scheduled change = a new version with a later `valid_from`. The resolver picks, among active versions of a package code, the row with the latest `valid_from` that is not after `now`. No job and no cron is needed. Time is stored UTC and shown Cairo (edge case 35).
3. Old subscribers keep their version because `UserPackage.package_version` (P13B) points to it. A "migrate now" action is not built.
4. History is the audit log plus the version rows. Nothing is edited in place. "Restore" clones an old version into a new draft (version n+1) and goes through publish and approval again.
5. Prices are whole minor units of EGP. No float. Student price is optional and not above the normal price.
6. A package version can be archived, never deleted. A version in use by a `UserPackage` is never deleted.

## Consequences
Each price change costs one new version row set. Version numbers grow. The compare view (T8) makes this readable.

## Rollback
Stop publishing new versions. Old versions stay valid.
