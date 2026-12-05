from django.contrib import admin

from .models import Program, ProgramEnrollment, ProgramItem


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
    raw_id_fields = ("certificate_template",)
    inlines = [ProgramItemInline]


@admin.register(ProgramEnrollment)
class ProgramEnrollmentAdmin(admin.ModelAdmin):
    list_display = ("user", "program", "status", "progress_percentage", "enrolled_at")
    list_filter = ("status",)
    raw_id_fields = ("user", "program")
