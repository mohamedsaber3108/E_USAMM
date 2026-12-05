"""DRF permission class for P06 catalogue codes (ADR-P06-005).

Usage: ``permission_classes = [HasPermission.for_code("finance.payment.view")]``.
Not wired to any view yet. Staff only; an unknown code denies.
"""

from rest_framework.permissions import BasePermission

from api.core.permission_catalogue import has_catalogue_permission


class HasPermission(BasePermission):
    code = None

    @classmethod
    def for_code(cls, code):
        return type(f"HasPermission[{code}]", (cls,), {"code": code})

    def has_permission(self, request, view):
        if not self.code:
            return False
        return has_catalogue_permission(request.user, self.code)
