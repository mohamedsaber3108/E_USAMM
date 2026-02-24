from rest_framework import permissions


class IsEnrolledOrAdmin(permissions.BasePermission):
    """Allow access if user is enrolled in the course or is admin."""

    def has_object_permission(self, request, view, obj):
        if request.user.is_staff:
            return True
        from .models import CourseEnrollment
        return CourseEnrollment.objects.filter(
            user=request.user, course=obj
        ).exists()


class IsOwnerOrReadOnly(permissions.BasePermission):
    """Allow write only to the object owner."""

    def has_object_permission(self, request, view, obj):
        if request.method in permissions.SAFE_METHODS:
            return True
        return obj.user == request.user
