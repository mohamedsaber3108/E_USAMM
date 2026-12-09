"""P19-A3 staff API: program versions, offers to running cohorts, price band suggestion.

GET/POST admin/programs/<id>/versions/        list, create a draft (snapshot of the current items)
POST     admin/versions/<id>/publish/         draft to published (super admin)
POST     admin/cohorts/<id>/version/          {"version_id"} pin a draft/open cohort, or offer to a running one
POST     admin/version-offers/<id>/approve/   super admin; moves the cohort to the offered version
POST     admin/version-offers/<id>/decline/
GET      admin/programs/<id>/price-band/      suggestion only; writes no price

Order of answers: anonymous 401, non-staff 403, staff with PROGRAMS_VERSIONS_ENABLED off 404.
Every write records one audit row in the same transaction. Errors carry code, detail and detail_ar.
"""
from django.db import transaction
from django.http import Http404
from rest_framework import status as http
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView

from api.core.audit import record

from . import price_band, versions
from .flags import versions_enabled
from .models import Cohort, Program, ProgramVersion, ProgramVersionOffer

MAX_TEXT = 5_000
AR = {
    "not_draft": "يمكن نشر المسودة فقط.",
    "changelog_required": "اكتب سجل التغييرات قبل النشر.",
    "wrong_program": "هذا الإصدار يتبع برنامجا آخر.",
    "not_published": "يمكن استخدام إصدار منشور فقط.",
    "already_pinned": "الدفعة تعمل بهذا الإصدار بالفعل.",
    "cohort_closed": "الدفعة منتهية أو مؤرشفة.",
    "not_newer": "يمكن عرض إصدار أحدث فقط.",
    "offer_pending": "يوجد عرض معلق لهذا الإصدار.",
    "already_decided": "تم البت في هذا العرض من قبل.",
    "superuser_required": "هذا الإجراء للمشرف العام فقط.",
    "invalid_field": "قيمة غير صالحة.",
}


class VersionStaffView(APIView):
    permission_classes = [IsAdminUser]

    def check_permissions(self, request):
        super().check_permissions(request)
        if not versions_enabled():
            raise Http404

    def handle_exception(self, exc):
        if isinstance(exc, versions.VersionRefused):
            return Response(
                {"code": exc.code, "detail": exc.detail, "detail_ar": AR.get(exc.code, "")}, status=exc.status
            )
        return super().handle_exception(exc)


def _obj(model, pk):
    row = model.objects.filter(pk=pk).first()
    if row is None:
        raise Http404
    return row


def _version(v):
    return {
        "id": v.pk, "program_id": v.program_id, "number": v.number, "status": v.status,
        "changelog_en": v.changelog_en, "changelog_ar": v.changelog_ar, "items": v.items_snapshot,
        "published_at": v.published_at.isoformat() if v.published_at else None,
        "created_at": v.created_at.isoformat(),
    }


def _offer(o):
    return {
        "id": o.pk, "cohort_id": o.cohort_id, "version_id": o.version_id, "status": o.status,
        "decided_at": o.decided_at.isoformat() if o.decided_at else None,
    }


def _text(data, name):
    value = data.get(name, "")
    if not isinstance(value, str) or len(value) > MAX_TEXT:
        raise versions.VersionRefused("invalid_field", name)
    return value


class ProgramVersionsView(VersionStaffView):
    def get(self, request, pk):
        program = _obj(Program, pk)
        rows = [_version(v) for v in program.versions.order_by("number")]
        return Response({"count": len(rows), "results": rows})

    def post(self, request, pk):
        program = _obj(Program, pk)
        data = request.data if isinstance(request.data, dict) else {}
        en, ar = _text(data, "changelog_en"), _text(data, "changelog_ar")
        with transaction.atomic():
            v = versions.create_draft(program, request.user, en, ar)
            record(request.user, "create", "ProgramVersion", object_id=v.pk, object_repr=f"{program.slug} v{v.number}",
                   changes={"program": program.pk, "number": v.number, "items": len(v.items_snapshot)}, request=request)
        return Response(_version(v), status=http.HTTP_201_CREATED)


class VersionPublishView(VersionStaffView):
    def post(self, request, pk):
        if not request.user.is_superuser:
            raise versions.VersionRefused("superuser_required", "Only a super admin can publish.", 403)
        v = _obj(ProgramVersion, pk)
        with transaction.atomic():
            v = versions.publish(v, request.user)
            record(request.user, "update", "ProgramVersion", object_id=v.pk, object_repr=f"{v.program_id} v{v.number}",
                   changes={"status": v.status}, request=request)
        return Response(_version(v))


class CohortVersionView(VersionStaffView):
    def post(self, request, pk):
        cohort = _obj(Cohort, pk)
        data = request.data if isinstance(request.data, dict) else {}
        vid = data.get("version_id")
        if isinstance(vid, bool) or not isinstance(vid, int):
            raise versions.VersionRefused("invalid_field", "version_id")
        version = _obj(ProgramVersion, vid)
        with transaction.atomic():
            kind, row = versions.offer(cohort, version, request.user)
            record(request.user, "update", "Cohort" if kind == "pinned" else "ProgramVersionOffer",
                   object_id=row.pk, object_repr=f"cohort {cohort.pk}",
                   changes={"version": version.pk, "result": kind}, request=request)
        if kind == "pinned":
            return Response({"result": "pinned", "cohort_id": row.pk, "version_id": version.pk})
        return Response({"result": "offered", "offer": _offer(row)}, status=http.HTTP_201_CREATED)


class OfferDecisionView(VersionStaffView):
    approve = False

    def post(self, request, pk):
        _obj(ProgramVersionOffer, pk)
        with transaction.atomic():
            o = versions.decide(pk, request.user, self.approve)
            record(request.user, "update", "ProgramVersionOffer", object_id=o.pk, object_repr=f"cohort {o.cohort_id}",
                   changes={"status": o.status, "version": o.version_id}, request=request)
        return Response(_offer(o))


class OfferApproveView(OfferDecisionView):
    approve = True


class OfferDeclineView(OfferDecisionView):
    approve = False


class PriceBandView(VersionStaffView):
    def get(self, request, pk):
        data = price_band.suggest(_obj(Program, pk))
        data["note_en"] = "A suggestion only. The admin sets the price."
        data["note_ar"] = "اقتراح فقط. المسؤول هو من يحدد السعر."
        return Response(data)
