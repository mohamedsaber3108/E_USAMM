"""P06 access models (plan task 6). Codes come from api.core.permission_catalogue."""

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q
from django.utils import timezone

from api.core.permission_catalogue import CATALOGUE


def validate_catalogue_code(value):
    if value not in CATALOGUE:
        raise ValidationError(f"Unknown permission code: {value}")


class Role(models.Model):
    code = models.SlugField(max_length=64, unique=True)
    name = models.CharField(max_length=120)
    name_ar = models.CharField(max_length=120, blank=True, default="")
    is_system = models.BooleanField(default=False)

    def __str__(self):
        return self.code


class RolePermission(models.Model):
    role = models.ForeignKey(Role, on_delete=models.CASCADE, related_name="permissions")
    code = models.CharField(max_length=100, validators=[validate_catalogue_code])

    class Meta:
        constraints = [models.UniqueConstraint(fields=["role", "code"], name="access_roleperm_unique")]

    def clean(self):
        validate_catalogue_code(self.code)


class _Expiring(models.Model):
    granted_at = models.DateTimeField(default=timezone.now)
    expires_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        abstract = True


class UserRole(_Expiring):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="access_roles")
    role = models.ForeignKey(Role, on_delete=models.CASCADE, related_name="assignments")
    granted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    # P06-S2-T02: why the role was given (role builder assignment). Empty for rows made before.
    reason = models.CharField(max_length=300, blank=True, default="")

    class Meta:
        constraints = [models.UniqueConstraint(fields=["user", "role"], name="access_userrole_unique")]


class Grant(_Expiring):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="access_grants")
    code = models.CharField(max_length=100, validators=[validate_catalogue_code])
    granted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    reason = models.CharField(max_length=300, blank=True, default="")

    def clean(self):
        validate_catalogue_code(self.code)


def active(qs):
    """Rows already started (granted_at <= now) with no expiry or an expiry in the future."""
    now = timezone.now()
    return qs.filter(granted_at__lte=now).filter(Q(expires_at__isnull=True) | Q(expires_at__gt=now))
