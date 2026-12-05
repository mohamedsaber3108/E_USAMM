from django.contrib import admin

from .models import FeatureDefinition, Package, PackageFeature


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


@admin.register(PackageFeature)
class PackageFeatureAdmin(ReadOnlyAdmin):
    list_display = ("package", "feature", "value")
    list_select_related = ("package", "feature")
