# ADR-P06-005: `FinancePermission` merged into the catalogue by adapter

Status: accepted for slice 1 task 1.

## Context
`payments.FinancePermission` (managed=False) declares 10 Django perms, enforced by
`backend/api/payments/permissions.py`. Pack says merge into the catalogue, keep the table.

## Decision
Catalogue module `backend/api/core/permission_catalogue.py` holds a mapping from catalogue code
(for example `finance.payment.view`) to the existing Django codename (`payments.payment_view`).
`has_catalogue_permission(user, code)` reads through Django perms, so existing group and user grants
keep working. Superusers pass, as today. `payments/permissions.py` stays unchanged and marked
deprecated later, when `HasPermission` replaces it.

## Consequences
No data move, no migration. A test fails if a perm is added to `FinancePermission` without a
catalogue entry.
