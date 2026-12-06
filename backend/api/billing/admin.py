from django.contrib import admin

from .models import EntitlementOverride, FeatureDefinition, Package, PackageFeature, UserPackage


class ReadOnlyAdmin(admin.ModelAdmin):
    """View only. Changes go through code or a later, reviewed editor."""

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(FeatureDefinition)
class FeatureDefinitionAdmin(ReadOnlyAdmin):
    list_display = ("key", "value_type", "period", "combine")
    search_fields = ("key", "name")


@admin.register(Package)
class PackageAdmin(ReadOnlyAdmin):
    list_display = ("code", "version", "name", "status")
    list_filter = ("status",)
    search_fields = ("code", "name")


@admin.register(UserPackage)
class UserPackageAdmin(ReadOnlyAdmin):
    list_display = ("user", "package", "status", "source", "starts_at", "ends_at")
    list_filter = ("status", "source")
    raw_id_fields = ("user",)


@admin.register(EntitlementOverride)
class EntitlementOverrideAdmin(ReadOnlyAdmin):
    list_display = ("user", "segment", "feature", "value", "starts_at", "ends_at")
    raw_id_fields = ("user",)


@admin.register(PackageFeature)
class PackageFeatureAdmin(ReadOnlyAdmin):
    list_display = ("package", "feature", "value")
    list_select_related = ("package", "feature")
