from django.contrib import admin

from .models import EntitlementOverride, FeatureDefinition, Package, PackageFeature, PackagePrice, UserPackage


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
    list_display = ("key", "value_type", "period", "combine", "is_public", "is_active")
    list_filter = ("is_public", "is_active")
    search_fields = ("key", "name", "name_ar")


@admin.register(Package)
class PackageAdmin(ReadOnlyAdmin):
    list_display = ("code", "version", "name", "kind", "badge", "sort_order", "status")
    list_filter = ("status", "kind")
    search_fields = ("code", "name", "name_ar")


@admin.register(UserPackage)
class UserPackageAdmin(ReadOnlyAdmin):
    list_display = ("user", "package", "status", "source", "starts_at", "ends_at")
    list_filter = ("status", "source")
    raw_id_fields = ("user",)


@admin.register(EntitlementOverride)
class EntitlementOverrideAdmin(ReadOnlyAdmin):
    list_display = ("user", "segment", "feature", "value", "starts_at", "ends_at")
    raw_id_fields = ("user",)


@admin.register(PackagePrice)
class PackagePriceAdmin(ReadOnlyAdmin):
    list_display = ("package", "interval", "amount_minor", "student_amount_minor", "valid_from")
    list_filter = ("interval",)
    list_select_related = ("package",)


@admin.register(PackageFeature)
class PackageFeatureAdmin(ReadOnlyAdmin):
    list_display = ("package", "feature", "value")
    list_select_related = ("package", "feature")
