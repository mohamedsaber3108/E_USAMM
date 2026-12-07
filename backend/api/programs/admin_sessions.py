"""P10-S2-T06: staff create, edit and delete program sessions in Django admin.

Kept in its own module (loaded from apps.ready) so admin.py stays untouched.
"""
from django.contrib import admin

from .models import ProgramSession


@admin.register(ProgramSession)
class ProgramSessionAdmin(admin.ModelAdmin):
    list_display = ("title_en", "title_ar", "program", "order", "starts_at", "is_published")
    list_filter = ("is_published", "program")
    search_fields = ("title_en", "title_ar")
    raw_id_fields = ("program",)
    ordering = ("program", "order")
