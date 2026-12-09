"""P22-A4-T1 staff API for the per-cohort Masar settings, under /api/v1/programs/admin/masar-settings/.

GET   masar-settings/              cohorts with their settings (defaults when no row); ?program=<id>
GET   masar-settings/<cohort_id>/  one cohort
PATCH masar-settings/<cohort_id>/  change some fields; writes one audit row in the same transaction

Order of answers: anonymous 401, non-staff 403, staff with PROGRAMS_COHORTS_ENABLED off 404.
The settings are only enforced while the module flag masar.programs is on (masar_settings.py).
"""
from django.db import transaction
from django.http import Http404
from rest_framework import status as http
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView

from api.core.audit import record

from .flags import cohorts_enabled
from .models import Cohort, MasarProgramSettings

BOOLS = ("masar_enabled", "guide_enabled", "tutor_enabled", "coach_enabled", "proactive_nudges", "staff_assistant_enabled")
FIELDS = BOOLS + ("tutor_max_hint_level", "daily_message_cap")
MAX_CAP = 1000
PAGE = 200


def _defaults():
    return {f.name: f.get_default() for f in MasarProgramSettings._meta.fields if f.name in FIELDS}


def serialize(cohort, row):
    data = {f: getattr(row, f) for f in FIELDS} if row else _defaults()
    return {
        "cohort_id": cohort.pk,
        "cohort_name": cohort.name,
        "cohort_status": cohort.status,
        "program_id": cohort.program_id,
        "program_title_en": cohort.program.title_en,
        "program_title_ar": cohort.program.title_ar,
        "configured": row is not None,
        "updated_at": row.updated_at.isoformat() if row else None,
        **data,
    }


def validate(body):
    """Return (clean, error_field). Unknown fields and wrong types are refused, never coerced."""
    if not isinstance(body, dict) or not body:
        return None, "body"
    clean = {}
    for key, value in body.items():
        if key in BOOLS:
            if not isinstance(value, bool):
                return None, key
        elif key == "tutor_max_hint_level":
            if isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= 3:
                return None, key
        elif key == "daily_message_cap":
            if value is not None and (isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= MAX_CAP):
                return None, key
        else:
            return None, key
        clean[key] = value
    return clean, None


class MasarStaffView(APIView):
    permission_classes = [IsAdminUser]

    def check_permissions(self, request):
        super().check_permissions(request)
        if not cohorts_enabled():
            raise Http404


class MasarSettingsListView(MasarStaffView):
    def get(self, request):
        qs = Cohort.objects.select_related("program", "masar_settings").order_by("program_id", "id")
        program = request.query_params.get("program")
        if program:
            if not program.isdigit():
                return Response({"code": "invalid_filter"}, status=http.HTTP_400_BAD_REQUEST)
            qs = qs.filter(program_id=int(program))
        rows = [serialize(c, getattr(c, "masar_settings", None)) for c in qs[:PAGE]]
        return Response({"count": len(rows), "results": rows})


class MasarSettingsDetailView(MasarStaffView):
    def get(self, request, cohort_id):
        cohort = Cohort.objects.select_related("program").filter(pk=cohort_id).first()
        if cohort is None:
            raise Http404
        return Response(serialize(cohort, MasarProgramSettings.objects.filter(cohort=cohort).first()))

    def patch(self, request, cohort_id):
        clean, bad = validate(request.data)
        if bad:
            return Response({"code": "invalid_field", "field": bad}, status=http.HTTP_400_BAD_REQUEST)
        with transaction.atomic():
            cohort = Cohort.objects.select_for_update(of=("self",)).select_related("program").filter(pk=cohort_id).first()
            if cohort is None:
                raise Http404
            row, _created = MasarProgramSettings.objects.get_or_create(cohort=cohort)
            before = {f: getattr(row, f) for f in clean}
            for key, value in clean.items():
                setattr(row, key, value)
            row.updated_by = request.user
            row.save()
            record(request.user, "masar_settings_changed", "Cohort", object_id=cohort.pk,
                   changes={"before": before, "after": clean}, request=request)
        return Response(serialize(cohort, row))
