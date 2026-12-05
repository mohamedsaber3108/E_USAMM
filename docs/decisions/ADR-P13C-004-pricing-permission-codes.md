# ADR-P13C-004: Pricing permission codes

Status: proposed. Depends on P06 access and catalogue (`eusam/feat-p06-approval-thresholds`) being merged.

## Context
Pack P13C lists ten codes: `pricing.view`, `pricing.package.edit`, `pricing.package.publish`, `pricing.price.change`, `pricing.course.price`, `pricing.offer.manage`, `pricing.credits.grant`, `pricing.override.grant`, `pricing.org.manage`, `pricing.experiment.manage`. The P06 catalogue branch has `pricing.price.edit` mapped to the Django perm `payments.pricing_edit`, used today by `CanEditPricing` on every course price write. `CataloguePermission` requires a `django_perm`. Existing grants are Django perms on `payments.FinancePermission`.

## Decision
1. Keep `pricing.price.edit` as the code for price writes on courses and rates. Do not add `pricing.price.change` (same meaning, second name).
2. Add only the codes a built screen needs. Slice 1: `pricing.view`, `pricing.package.edit`, `pricing.package.publish`, `pricing.override.grant`. The others are added with their screens.
3. New codes have no Django perm. They are granted only through P06 roles and grants (`access`). The catalogue accepts a code whose `django_perm` is empty. `has_catalogue_permission` for such a code checks the staff and active rules, superuser, then the access grant. It never falls back to a Django perm.
4. Role seeds: Super Admin all four. Finance Operator `pricing.view`. Content Manager `pricing.view`. Pack also lists "offers and credits up to a threshold" for Finance Operator; that waits for those screens.
5. `pricing.package.publish` is `critical`. Nobody can grant it to themselves (`can_grant` already blocks that for critical codes). Publishing still needs a second superuser to decide (ADR-P13C-002), so holding the code alone never makes a price live.
6. The frontend hides tabs by permission as a hint only. Every endpoint checks the code on the server.

## Consequences
Until P06 merges, the new endpoints cannot be built with their final permission class. Tasks T5 to T13 wait.

## Rollback
Remove the new codes from the catalogue; staff with only the old Django perms keep today's access.
