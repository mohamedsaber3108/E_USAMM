"""
Export utilities for admin - CSV/Excel export actions.
"""

import csv
from django.http import HttpResponse


def export_as_csv(modeladmin, request, queryset):
    """Generic CSV export action for any admin model."""
    meta = modeladmin.model._meta
    field_names = [f.name for f in meta.fields]

    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = f"attachment; filename={meta.model_name}_export.csv"

    writer = csv.writer(response)
    writer.writerow(field_names)
    for obj in queryset:
        writer.writerow([getattr(obj, f) for f in field_names])

    return response


export_as_csv.short_description = "📥 Export selected as CSV"
