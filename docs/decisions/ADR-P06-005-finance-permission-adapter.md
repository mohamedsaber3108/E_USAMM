# ADR-P06-005: `FinancePermission` merged into the catalogue by adapter

Status: accepted for slice 1 task 1.

## Context
`payments.FinancePermission` (managed=False) declares 10 Django perms. Eight are enforced by classes in
`backend/api/payments/permissions.py` (`CanViewPayments`, `CanRefund`, `CanApproveRefund`,
`CanEditPricing`, `CanManageCurrency`, `CanManageSubscriptions`, `CanExportFinancial`,
`CanManageReconciliation`). `legal_publish` and `privacy_handle` have no enforcing class yet; they
are declared only. Pack says merge into the catalogue, keep the table.

## Decision
Catalogue module `backend/api/core/permission_catalogue.py` holds a mapping from catalogue code
(for example `finance.payment.view`) to the existing Django codename (`payments.payment_view`).
`has_catalogue_permission(user, code)` reads through Django perms, so existing group and user grants
keep working. Superusers pass, as today. `payments/permissions.py` stays unchanged and marked
deprecated later, when `HasPermission` replaces it.

## Consequences
No data move, no migration. A test fails if a perm is added to `FinancePermission` without a
catalogue entry.
