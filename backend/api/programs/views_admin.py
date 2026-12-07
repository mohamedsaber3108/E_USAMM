"""Programs staff API (admin SPA page /admin/programs).

Staff only (IsAdminUser). Every write records an AdminAuditLog row in the same
transaction (fail closed). Setting status to "published" is a superuser action,
checked on the server. There is no price field. Items cannot be replaced once a
program has enrollments (it would wipe their progress rows).
"""
import re

from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404
from rest_framework import status as http
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView

from api.core.audit import record

from .models import Program, ProgramItem

SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,119}$")
TEXT = ("title_en", "title_ar", "description_en", "description_ar", "level")
MAX_TEXT = 20_000
MAX_ITEMS = 100
LIST_LIMIT = 500
STATUSES = {c[0] for c in Program.STATUS_CHOICES}
KINDS = {c[0] for c in Program.KIND_CHOICES}


def _bad(code, detail="", code_http=http.HTTP_400_BAD_REQUEST):
    return Response({"code": code, "detail": detail}, status=code_http)


def _item(i):
    return {
        "order": i.order, "item_type": i.item_type, "required": i.required,
        "course_id": i.course_id, "simulation_template_id": i.simulation_template_id,
        "title": (i.course.title if i.course_id else i.simulation_template.title),
    }


def _summary(p):
    return {
        "id": p.pk, "slug": p.slug, "kind": p.kind, "title_en": p.title_en, "title_ar": p.title_ar,
        "status": p.status, "access_mode": p.access_mode, "duration_hours": p.duration_hours,
        "item_count": p.items.count(), "updated_at": p.updated_at.isoformat(),
    }


def _detail(p):
    data = _summary(p)
    data.update({
        "description_en": p.description_en, "description_ar": p.description_ar, "level": p.level,
        "items": [_item(i) for i in p.items.select_related("course", "simulation_template").order_by("order")],
        "enrollment_count": p.enrollments.count(),
    })
    return data


def _clean_items(raw):
    from api.courses.models import Course
    from api.simulations.models import SimulationTemplate

    if not isinstance(raw, list) or len(raw) > MAX_ITEMS:
        return None, _bad("invalid_field", "items")
    out = []
    for n, row in enumerate(raw):
        if not isinstance(row, dict):
            return None, _bad("invalid_field", "items")
        kind = row.get("item_type")
        ref = row.get("course_id") if kind == "course" else row.get("simulation_template_id")
        if kind not in ("course", "simulation") or isinstance(ref, bool) or ref in (None, ""):
            return None, _bad("invalid_field", "items")
        model = Course if kind == "course" else SimulationTemplate
        try:
            obj = model.objects.filter(pk=ref).first()
        except (ValueError, TypeError):
            obj = None
        if obj is None:
            return None, _bad("unknown_item", str(ref))
        out.append(ProgramItem(
            order=n, item_type=kind, required=bool(row.get("required", True)),
            course=obj if kind == "course" else None,
            simulation_template=obj if kind == "simulation" else None,
        ))
    return out, None


def _clean(request, creating):
    data = request.data
    if not isinstance(data, dict):
        return None, None, _bad("invalid_body")
    out = {}
    for name in TEXT:
        if name in data:
            v = data[name]
            if not isinstance(v, str) or len(v) > MAX_TEXT or (name.startswith("title") and len(v) > 200):
                return None, None, _bad("invalid_field", name)
            out[name] = v
    if creating:
        slug = data.get("slug")
        if not isinstance(slug, str) or not SLUG_RE.match(slug):
            return None, None, _bad("invalid_field", "slug")
        out["slug"] = slug
        if not out.get("title_en", "").strip():
            return None, None, _bad("invalid_field", "title_en")
    elif "title_en" in out and not out["title_en"].strip():
        return None, None, _bad("invalid_field", "title_en")
    if "kind" in data:
        if data["kind"] not in KINDS:
            return None, None, _bad("invalid_field", "kind")
        out["kind"] = data["kind"]
    if "duration_hours" in data:
        v = data["duration_hours"]
        if isinstance(v, bool) or not isinstance(v, int) or not 0 <= v <= 10_000:
            return None, None, _bad("invalid_field", "duration_hours")
        out["duration_hours"] = v
    if "status" in data:
        if data["status"] not in STATUSES:
            return None, None, _bad("invalid_field", "status")
        if data["status"] == Program.STATUS_PUBLISHED and not request.user.is_superuser:
            return None, None, _bad("superuser_required", "Only a super admin can publish.", http.HTTP_403_FORBIDDEN)
        out["status"] = data["status"]
    items = None
    if "items" in data:
        items, err = _clean_items(data["items"])
        if err:
            return None, None, err
    return out, items, None


def _swap_items(program, items):
    program.items.all().delete()
    for i in items:
        i.program = program
    ProgramItem.objects.bulk_create(items)


class StaffView(APIView):
    permission_classes = [IsAdminUser]


class AdminProgramListCreateView(StaffView):
    """GET /api/v1/programs/admin/programs/  |  POST creates (draft unless a superuser asks otherwise)."""

    def get(self, request):
        rows = [_summary(p) for p in Program.objects.order_by("title_en")[:LIST_LIMIT]]
        return Response({"count": len(rows), "results": rows})

    def post(self, request):
        fields, items, err = _clean(request, creating=True)
        if err:
            return err
        try:
            with transaction.atomic():
                p = Program.objects.create(**fields)
                if items:
                    _swap_items(p, items)
                record(request.user, "create", "Program", object_id=p.pk, object_repr=p.slug,
                       changes={"slug": p.slug, "status": p.status, "items": len(items or [])}, request=request)
        except IntegrityError:
            return _bad("slug_taken", "", http.HTTP_409_CONFLICT)
        return Response(_detail(p), status=http.HTTP_201_CREATED)


class AdminProgramDetailView(StaffView):
    """GET one  |  PATCH edit (slug is fixed after creation)."""

    def get(self, request, pk):
        return Response(_detail(get_object_or_404(Program, pk=pk)))

    def patch(self, request, pk):
        if isinstance(request.data, dict) and "slug" in request.data:
            return _bad("invalid_field", "slug cannot change")
        fields, items, err = _clean(request, creating=False)
        if err:
            return err
        with transaction.atomic():
            p = get_object_or_404(Program.objects.select_for_update(), pk=pk)
            if items is not None and p.enrollments.exists():
                return _bad("has_enrollments", "Items cannot change after learners enrolled.", http.HTTP_409_CONFLICT)
            changed = {k: v for k, v in fields.items() if getattr(p, k) != v}
            for k, v in fields.items():
                setattr(p, k, v)
            p.save()
            if items is not None:
                _swap_items(p, items)
                changed["items"] = len(items)
            record(request.user, "update", "Program", object_id=p.pk, object_repr=p.slug,
                   changes={k: (v if k in ("status", "items") else "changed") for k, v in changed.items()},
                   request=request)
        return Response(_detail(p))
