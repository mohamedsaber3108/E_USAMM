"""P13C T13: pricing history (read) and restore of an old package version as a new draft.

History reads AdminAuditLog only. Nothing here edits or deletes a history row.
Restore copies the chosen version into a new draft with the next number. The old version is not touched.
"""

from django.db import IntegrityError, transaction
from django.utils.dateparse import parse_date
from rest_framework import status
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.response import Response

from api.core.models import AdminAuditLog

from .models import Package
from .serializers import PackageVersionSerializer
from .views_admin import (
    Conflict,
    PricingReadView,
    PricingView,
    _audit,
    _package_snapshot,
    _versions_qs,
)

HISTORY_MODELS = (
    "Package",
    "PackageFeature",
    "PackagePrice",
    "FeatureDefinition",
    "CourseBundle",
    "Course",
    "PricingSettings",
    "ExchangeRate",
)
DEFAULT_PAGE_SIZE = 25
MAX_PAGE_SIZE = 100


def _whole(request, name, default, minimum=1):
    raw = request.query_params.get(name)
    if raw is None or raw == "":
        return default
    try:
        value = int(raw)
    except ValueError:
        raise ValidationError({name: "A whole number is required."})
    if value < minimum:
        raise ValidationError({name: "A whole number is required."})
    return value


def _date(request, name):
    raw = request.query_params.get(name)
    if not raw:
        return None
    value = parse_date(raw)
    if value is None:
        raise ValidationError({name: "Use the form YYYY-MM-DD."})
    return value


class AdminHistoryView(PricingReadView):
    """GET ?model=&object=&user=&date_from=&date_to=&page=&page_size= (page size is capped at 100)."""

    def get(self, request):
        qs = AdminAuditLog.objects.filter(model_name__in=HISTORY_MODELS).select_related("user")
        model = request.query_params.get("model")
        if model:
            if model not in HISTORY_MODELS:
                raise ValidationError({"model": "Unknown model. Use one of: " + ", ".join(HISTORY_MODELS)})
            qs = qs.filter(model_name=model)
        obj = request.query_params.get("object")
        if obj:
            qs = qs.filter(object_id=obj)
        if request.query_params.get("user"):
            qs = qs.filter(user_id=_whole(request, "user", None))
        date_from, date_to = _date(request, "date_from"), _date(request, "date_to")
        if date_from:
            qs = qs.filter(created_at__date__gte=date_from)
        if date_to:
            qs = qs.filter(created_at__date__lte=date_to)
        page = _whole(request, "page", 1)
        size = min(_whole(request, "page_size", DEFAULT_PAGE_SIZE), MAX_PAGE_SIZE)
        total = qs.count()
        start = (page - 1) * size
        rows = qs.order_by("-created_at", "-pk")[start:start + size]
        return Response(
            {
                "count": total,
                "page": page,
                "page_size": size,
                "results": [
                    {
                        "id": r.pk,
                        "created_at": r.created_at.isoformat(),
                        "user_id": r.user_id,
                        "user_email": r.user.email if r.user else None,
                        "action": r.action,
                        "model_name": r.model_name,
                        "object_id": r.object_id,
                        "object_repr": r.object_repr,
                        "changes": r.changes,
                        "reason": r.reason,
                        "approval_id": r.approval_id,
                    }
                    for r in rows
                ],
            }
        )


class AdminVersionRestoreView(PricingView):
    """POST: copy version n (any status) into a new draft. Version n stays as it is."""

    def post(self, request, code, version):
        try:
            with transaction.atomic():
                # Lock every version of the code so two restores cannot take the same number.
                versions = list(Package.objects.select_for_update().filter(code=code))
                source = next((v for v in versions if v.version == version), None)
                if source is None:
                    raise NotFound("Version not found.")
                copy = source.new_version()
                _audit(
                    request, "restore", "Package", copy,
                    {"restored_from": source.version},
                    {**_package_snapshot(copy), "restored_from": source.version,
                     "features": copy.features.count(), "prices": copy.prices.count()},
                )
        except IntegrityError:
            raise Conflict({"detail": "Another version was made at the same time. Try again."})
        return Response(
            PackageVersionSerializer(_versions_qs(code).get(pk=copy.pk)).data, status=status.HTTP_201_CREATED
        )
