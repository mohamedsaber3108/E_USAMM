"""
Financial RBAC — granular, server-side permission classes.

The real security boundary is the backend. Not every staff member should have
every finance capability, so we define discrete permissions and enforce them in
the API. Superusers always pass; other staff must hold the specific Django
permission (grantable per-admin in Django admin → Users → user permissions, or
via a group).

Permissions are declared as custom perms on the FinancePermission meta model
(migration-created) so they appear in the Django admin permission picker:
    payment.view, payment.refund, refund.approve, pricing.edit,
    currency.manage, subscription.manage, financial.export,
    reconciliation.manage, legal.publish, privacy.handle
"""

from rest_framework.permissions import BasePermission


def _has(user, codename: str) -> bool:
    if not (user and user.is_authenticated):
        return False
    if user.is_superuser:
        return True
    # Django stores perms as "<app_label>.<codename>".
    return user.has_perm(f"payments.{codename}")


class _FinancePerm(BasePermission):
    """Base: requires staff + a specific finance permission."""
    codename = ""
    message = "You do not have the required financial permission."

    def has_permission(self, request, view):
        user = request.user
        if not (user and user.is_authenticated and user.is_staff):
            return False
        return _has(user, self.codename)


class CanViewPayments(_FinancePerm):
    codename = "payment_view"


class CanRefund(_FinancePerm):
    codename = "payment_refund"


class CanApproveRefund(_FinancePerm):
    codename = "refund_approve"


class CanEditPricing(_FinancePerm):
    codename = "pricing_edit"


class CanManageCurrency(_FinancePerm):
    codename = "currency_manage"


class CanManageSubscriptions(_FinancePerm):
    codename = "subscription_manage"


class CanExportFinancial(_FinancePerm):
    codename = "financial_export"


class CanManageReconciliation(_FinancePerm):
    codename = "reconciliation_manage"
