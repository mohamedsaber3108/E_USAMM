"""Practice v2 staff API (P14 T8; ADR-P14-002).

Staff only (``IsAdminUser``; swaps to the P06 ``practice.*`` codes after P06 merges).
Not behind PRACTICE_V2_ENABLED: staff must review draft templates while the learner
feature is still off. Every write records an AdminAuditLog row in the same
transaction (fail closed).

Status flow: draft -> review -> published -> retired. Publish needs a passing
validation_report for the current content (the model guard from T7 enforces it).
Editing a published template bumps ``version`` and moves it back to draft: the
edit needs a new validator run and a new publish. Instances keep their own stem
and answer key, so old instances do not change.
"""

import re

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView

from api.core.audit import record
from services.practice_generator import GeneratorError, evaluate_expression, generate_instance, render_stem
from services.practice_validator import validate_template

from .models import ItemTemplate

FAMILIES = (
    "mcq_param", "numeric_calc", "multi_select", "code_trace",
    "chart_read", "diagnosis_logs", "design_critique", "sql_query", "expression",
)
CODE_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,79}$")
TEXT_FIELDS = ("title", "title_ar", "stem", "stem_ar", "worked_solution", "worked_solution_ar", "bloom")
JSON_FIELDS = {"param_schema": (dict, list), "answer_spec": (dict,), "hints": (list,), "source_citations": (list,)}
EDITABLE = TEXT_FIELDS + tuple(JSON_FIELDS) + ("estimated_seconds",)
MAX_TEXT = 20_000
MAX_PREVIEW = 20
SEED_MOD = 2 ** 62
LIST_LIMIT = 500


def _summary(t):
    rep = t.validation_report if isinstance(t.validation_report, dict) else {}
    return {
        "id": t.pk, "code": t.code, "family": t.family, "title": t.title, "title_ar": t.title_ar,
        "status": t.status, "version": t.version, "updated_at": t.updated_at.isoformat(),
        "validation": {"passed": rep.get("passed"), "checked_at": rep.get("checked_at")} if rep else None,
    }


def _detail(t):
    data = _summary(t)
    data.update({f: getattr(t, f) for f in EDITABLE})
    data["validation_report"] = t.validation_report
    return data


def _bad(code, detail="", http=status.HTTP_400_BAD_REQUEST):
    return Response({"code": code, "detail": detail}, status=http)


def _clean(data, creating):
    """Return (fields, error_response). Only known keys are read; types and sizes are checked."""
    if not isinstance(data, dict):
        return None, _bad("invalid_body")
    out = {}
    for name in TEXT_FIELDS:
        if name in data:
            v = data[name]
            if not isinstance(v, str) or len(v) > MAX_TEXT:
                return None, _bad("invalid_field", name)
            out[name] = v
    for name, types in JSON_FIELDS.items():
        if name in data:
            v = data[name]
            if not isinstance(v, types) or len(str(v)) > MAX_TEXT * 5:
                return None, _bad("invalid_field", name)
            out[name] = v
    if "estimated_seconds" in data:
        v = data["estimated_seconds"]
        if isinstance(v, bool) or not isinstance(v, int) or not 1 <= v <= 7200:
            return None, _bad("invalid_field", "estimated_seconds")
        out["estimated_seconds"] = v
    if "title" in out and (not out["title"].strip() or len(out["title"]) > 200):
        return None, _bad("invalid_field", "title")
    if "title_ar" in out and len(out["title_ar"]) > 200:
        return None, _bad("invalid_field", "title_ar")
    if creating:
        code, family = data.get("code"), data.get("family")
        if not isinstance(code, str) or not CODE_RE.match(code):
            return None, _bad("invalid_field", "code")
        if family not in FAMILIES:
            return None, _bad("invalid_field", "family")
        if not out.get("title", "").strip() or not out.get("stem", "").strip():
            return None, _bad("invalid_field", "title and stem are required")
        out["code"], out["family"] = code, family
    return out, None


class StaffView(APIView):
    permission_classes = [IsAdminUser]


class TemplateListCreateView(StaffView):
    """GET /api/v1/practice/admin/templates/?status=  |  POST creates a draft."""

    def get(self, request):
        qs = ItemTemplate.objects.order_by("code")
        st = request.query_params.get("status")
        if st:
            qs = qs.filter(status=st)
        rows = [_summary(t) for t in qs[:LIST_LIMIT]]
        return Response({"count": len(rows), "results": rows})

    def post(self, request):
        fields, err = _clean(request.data, creating=True)
        if err:
            return err
        try:
            with transaction.atomic():
                t = ItemTemplate(status="draft", **fields)
                t.save()
                record(request.user, "create", "ItemTemplate", object_id=t.pk, object_repr=t.code,
                       changes={"code": t.code, "family": t.family, "version": 1}, request=request)
        except IntegrityError:
            return _bad("code_taken", "", status.HTTP_409_CONFLICT)
        return Response(_detail(t), status=status.HTTP_201_CREATED)


class TemplateDetailView(StaffView):
    """GET one (with answer_spec and report)  |  PATCH edit."""

    def get(self, request, pk):
        return Response(_detail(get_object_or_404(ItemTemplate, pk=pk)))

    def patch(self, request, pk):
        fields, err = _clean(request.data, creating=False)
        if err:
            return err
        if isinstance(request.data, dict) and any(k in request.data for k in ("code", "family", "status", "version")):
            return _bad("immutable_field", "code, family, status and version cannot be edited here")
        with transaction.atomic():
            t = get_object_or_404(ItemTemplate.objects.select_for_update(), pk=pk)
            if t.status == "retired":
                return _bad("retired", "A retired template cannot be edited.", status.HTTP_409_CONFLICT)
            changed = sorted(k for k, v in fields.items() if getattr(t, k) != v)
            if not changed:
                return Response(_detail(t))
            old_version, old_status = t.version, t.status
            for k in changed:
                setattr(t, k, fields[k])
            if old_status == "published":
                t.version = old_version + 1
                t.status = "draft"
            elif old_status == "review":
                t.status = "draft"  # content changed: review starts again
            t.save()
            record(request.user, "update", "ItemTemplate", object_id=t.pk, object_repr=t.code,
                   changes={"fields": changed, "version": {"from": old_version, "to": t.version},
                            "status": {"from": old_status, "to": t.status}}, request=request)
        return Response(_detail(t))


class TemplatePreviewView(StaffView):
    """GET .../preview/?n=5: N seeds with the stems and the answer key (staff only)."""

    def get(self, request, pk):
        t = get_object_or_404(ItemTemplate, pk=pk)
        try:
            n = max(1, min(int(request.query_params.get("n", 5)), MAX_PREVIEW))
        except ValueError:
            return _bad("invalid_field", "n")
        schema, constraints = t.param_schema, []
        if isinstance(schema, dict):
            constraints = schema.get("constraints") or []
            schema = schema.get("params")
        spec = t.answer_spec if isinstance(t.answer_spec, dict) else {}
        seeds = []
        for i in range(1, n + 1):
            try:
                g = generate_instance(
                    template_id=t.pk, user_id="preview", attempt_no=i, param_schema=schema,
                    constraints=constraints, stem=t.stem, stem_ar=t.stem_ar or t.stem,
                )
            except GeneratorError as exc:
                return _bad("template_invalid", str(exc)[:300], status.HTTP_422_UNPROCESSABLE_ENTITY)
            key = None
            try:
                if t.family == "design_critique":
                    key = {"flawed": spec.get("flawed")}
                elif t.family in ("numeric_calc", "chart_read"):
                    key = {"value": str(evaluate_expression(spec.get("expression"), g["params"])), "unit": spec.get("unit")}
                elif t.family == "sql_query":
                    key = {"expected_sql": spec.get("expected_sql")}
                elif t.family == "expression":
                    key = {"expression": spec.get("expression")}
                elif t.family == "code_trace":
                    key = {"expected": render_stem(spec.get("expected"), {k: str(v) for k, v in g["params"].items()}, "expected")}
                elif t.family in ("mcq_param", "diagnosis_logs"):
                    key = {"correct": render_stem(spec.get("correct"), {k: str(v) for k, v in g["params"].items()}, "option")}
            except Exception:  # a bad spec must show as no key, not a 500; the validator reports the cause
                key = None
            seeds.append({"seed": g["seed"] % SEED_MOD, "params": g["params"], "stem": g["stem"],
                          "stem_ar": g["stem_ar"], "answer_key": key})
        return Response({"id": t.pk, "code": t.code, "family": t.family, "seeds": seeds})


class TemplateValidateView(StaffView):
    """POST .../validate/: run the T7 validator and store the report."""

    def post(self, request, pk):
        with transaction.atomic():
            t = get_object_or_404(ItemTemplate.objects.select_for_update(), pk=pk)
            if t.status == "retired":
                return _bad("retired", "", status.HTTP_409_CONFLICT)
            report = validate_template(t)
            t.validation_report = report
            t.save(update_fields=["validation_report", "updated_at"])
            record(request.user, "update", "ItemTemplate", object_id=t.pk, object_repr=t.code,
                   changes={"action": "validate", "passed": report["passed"]}, request=request)
        return Response({"id": t.pk, "passed": report["passed"], "validation_report": report})


def _move(request, pk, *, allowed_from, to, action):
    with transaction.atomic():
        t = get_object_or_404(ItemTemplate.objects.select_for_update(), pk=pk)
        if t.status not in allowed_from:
            return _bad("bad_status", "%s needs status %s, not %s" % (action, "/".join(allowed_from), t.status),
                        status.HTTP_409_CONFLICT)
        old = t.status
        t.status = to
        try:
            t.save()
        except ValidationError as exc:
            return _bad("publish_blocked", "; ".join(exc.messages)[:300])
        record(request.user, "update", "ItemTemplate", object_id=t.pk, object_repr=t.code,
               changes={"action": action, "status": {"from": old, "to": to}, "version": t.version}, request=request)
    return Response(_detail(t))


class TemplateReviewView(StaffView):
    def post(self, request, pk):
        return _move(request, pk, allowed_from=("draft",), to="review", action="review")


class TemplatePublishView(StaffView):
    """Needs status review and a passing report for the current content (T7 guard)."""

    def post(self, request, pk):
        return _move(request, pk, allowed_from=("review",), to="published", action="publish")


class TemplateRetireView(StaffView):
    def post(self, request, pk):
        return _move(request, pk, allowed_from=("published",), to="retired", action="retire")
