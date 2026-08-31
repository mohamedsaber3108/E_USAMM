"""
Reusable DRF permission classes based on real Django Groups.
"""

from rest_framework.permissions import BasePermission


class IsInGroup(BasePermission):
    """
    Grant access if the user belongs to *any* of the specified Django Groups
    OR is a staff/superuser (backward-compatible admin bypass).

    Usage::

        permission_classes = [IsInGroup('Content Manager', 'Instructor')]
    """

    def __init__(self, *group_names: str):
        self.group_names = group_names

    def __call__(self):
        return self

    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        if user.is_staff or user.is_superuser:
            return True
        return user.groups.filter(name__in=self.group_names).exists()


class IsAdminOrGroup(BasePermission):
    """
    Shorthand: staff/superuser always passes; otherwise checks group membership.
    Identical to IsInGroup but reads the group name from the view attribute
    ``required_group`` so it can be used declaratively without instantiation.

    Usage::

        class MyView(APIView):
            permission_classes = [IsAdminOrGroup]
            required_group = 'Reviewer'
    """

    def has_permission(self, request, view):
        user = request.user
        if not user or not user.is_authenticated:
            return False
        if user.is_staff or user.is_superuser:
            return True
        group_name = getattr(view, 'required_group', None)
        if not group_name:
            return False
        if isinstance(group_name, (list, tuple)):
            return user.groups.filter(name__in=group_name).exists()
        return user.groups.filter(name=group_name).exists()
