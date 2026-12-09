from django.contrib import admin

from .models import Program, ProgramCertificate, ProgramEnrollment, ProgramItem, ProgramMaterial


@admin.register(ProgramCertificate)
class ProgramCertificateAdmin(admin.ModelAdmin):
    list_display = ("user", "program", "issued_at", "is_revoked")
    list_filter = ("is_revoked",)
    readonly_fields = ("verification_code", "issued_at")
    raw_id_fields = ("user", "program", "enrollment")


class ProgramItemInline(admin.TabularInline):
    model = ProgramItem
    extra = 0
    ordering = ("order",)
    autocomplete_fields = ()
    raw_id_fields = ("course", "simulation_template")


@admin.register(Program)
class ProgramAdmin(admin.ModelAdmin):
    list_display = ("title_en", "title_ar", "kind", "status", "access_mode", "duration_hours")
    list_filter = ("kind", "status", "access_mode")
    search_fields = ("title_en", "title_ar", "slug")
    prepopulated_fields = {"slug": ("title_en",)}
    raw_id_fields = ("certificate_template", "default_mailbox")
    inlines = [ProgramItemInline]


@admin.register(ProgramMaterial)
class ProgramMaterialAdmin(admin.ModelAdmin):
    list_display = ("title_en", "program", "cohort", "kind", "visibility", "release_at")
    list_filter = ("kind", "visibility")
    search_fields = ("title_en", "title_ar")
    raw_id_fields = ("program", "cohort", "release_session")


@admin.register(ProgramEnrollment)
class ProgramEnrollmentAdmin(admin.ModelAdmin):
    list_display = ("user", "program", "status", "progress_percentage", "enrolled_at")
    list_filter = ("status",)
    raw_id_fields = ("user", "program")
