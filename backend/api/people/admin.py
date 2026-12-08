from django.contrib import admin

from .models import ConsentRecord, Contact, ImportBatch, ImportRow


class ReadOnlyAdmin(admin.ModelAdmin):
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(ImportBatch)
class ImportBatchAdmin(ReadOnlyAdmin):
    list_display = ("id", "actor", "source_kind", "status", "created_at")


@admin.register(ImportRow)
class ImportRowAdmin(ReadOnlyAdmin):
    list_display = ("id", "batch", "row_no", "status")


@admin.register(Contact)
class ContactAdmin(ReadOnlyAdmin):
    list_display = ("id", "email", "phone", "source_batch", "created_at")


@admin.register(ConsentRecord)
class ConsentRecordAdmin(ReadOnlyAdmin):
    list_display = ("id", "purpose", "source", "given_at")
