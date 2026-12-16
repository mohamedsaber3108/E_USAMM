"""People import routes under /api/v1/admin/import/ (P24-A1).

preview/                          POST  parse and check, writes nothing (PR1, T4 statuses)
options/                          GET   courses, tags, tag segments, packages for the action pickers
batches/                          GET   my batches still inside the 24 hour undo window (no rows)
batches/                          POST  save the preview as a batch
batches/<id>/                     GET   status, counts, progress (?rows=1 adds the rows)
batches/<id>/rows/<row_no>/       PATCH fix one row inline
batches/<id>/commit/              POST  invite / create / contact; may ask for approval
batches/<id>/dry-run/             POST  what a commit would do; writes nothing
batches/<id>/undo/                POST  within 24 hours
batches/<id>/errors.csv           GET   rows that failed or were invalid

Order of answers: anonymous 401, non-staff 403, staff with PEOPLE_IMPORT_ENABLED off 404.
"""
from collections.abc import Mapping

from django.conf import settings
from django.db import transaction
from django.http import Http404, HttpResponse
from django.utils import timezone
from rest_framework import status
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView

from services import people_import

from . import service
from .matching import classify


def enabled():
    return bool(getattr(settings, "PEOPLE_IMPORT_ENABLED", False))


class StaffImportView(APIView):
    permission_classes = [IsAdminUser]

    def check_permissions(self, request):
        super().check_permissions(request)
        if not enabled():
            raise Http404

    def handle_exception(self, exc):
        if isinstance(exc, service.ImportRefused):
            # "code" is a stable name: the screen shows its own EN or AR text for it.
            return Response({"detail": str(exc), "code": exc.code}, status=exc.status)
        return super().handle_exception(exc)


def read_input(request):
    """Return (kind, data, sheet) from an upload or pasted text. Raises ImportError_."""
    if not isinstance(request.data, Mapping):  # e.g. a JSON list body
        raise people_import.ImportError_("Send a file or some text.")
    upload = request.FILES.get("file")
    sheet = request.data.get("sheet")
    if upload is not None:
        if upload.size > people_import.MAX_BYTES:
            raise people_import.ImportError_("The file is too large.")
        data = upload.read()
        name = (upload.name or "").lower()
        if name.endswith(".xlsx"):
            return "xlsx", data, sheet
        if name.endswith((".csv", ".tsv", ".txt")):
            return "csv", data, sheet
        raise people_import.ImportError_("Use a .xlsx or .csv file, or paste the text.")
    data = request.data.get("text")
    if not isinstance(data, str) or not data.strip():
        raise people_import.ImportError_("Send a file or some text.")
    return "paste", data, sheet


def bad_request(exc):
    return Response({"detail": str(exc), "code": "bad_input"}, status=status.HTTP_400_BAD_REQUEST)


def row_data(r):
    return {
        "row_no": r.row_no, "status": r.status, "reasons": r.reasons, "existing": r.existing,
        "normalized": r.normalized, "outcome": r.outcome, "error": r.error,
    }


def batch_data(batch, rows=False):
    out = {
        "id": batch.pk, "status": batch.status, "kind": batch.source_kind, "counts": batch.counts,
        "action": batch.action, "progress": batch.progress, "undo_deadline": batch.undo_deadline,
        "approval_id": batch.approval_id,
        # The reason on record for a grant (staff text, no personal data), so the screen can show it.
        "reason": ((batch.target or {}).get("params") or {}).get("reason", ""),
    }
    if rows:
        out["rows"] = [row_data(r) for r in batch.rows.order_by("row_no")]
    return out


class ImportPreviewView(StaffImportView):
    parser_classes = [JSONParser, MultiPartParser, FormParser]

    def post(self, request):
        try:
            kind, data, sheet = read_input(request)
            result = people_import.preview(kind=kind, data=data, sheet=sheet)
        except people_import.ImportError_ as exc:
            return bad_request(exc)
        result["counts"] = classify(result["rows"])
        return Response(result)


OPTION_CAP = 500
LIST_CAP = 20


class OptionsView(StaffImportView):
    """What the action pickers offer: published courses, tags, tag segments, and the packages
    this staff member may grant (none without the grant permission)."""

    def get(self, request):
        from api.analytics.models import Segment
        from api.billing.models import Package
        from api.courses.models import Course
        from api.users.models import UserTag

        from .account_actions import has_package_permission

        courses = list(Course.objects.filter(status="published").order_by("title")
                       .values("id", "title")[:OPTION_CAP + 1])
        packages = []
        if has_package_permission(request.user):
            seen = set()
            for p in Package.objects.filter(status="active").order_by("code", "-version"):
                if p.code not in seen:  # newest version of each code
                    seen.add(p.code)
                    packages.append({"code": p.code, "name": p.name, "name_ar": p.name_ar})
        return Response({
            "courses": courses[:OPTION_CAP], "courses_more": len(courses) > OPTION_CAP,
            "tags": list(UserTag.objects.order_by("name_key").values("id", "name")[:OPTION_CAP]),
            "segments": [{"id": s.pk, "name": s.name} for s in Segment.objects.order_by("name")
                         if (s.definition or {}).get("kind") == "tag"][:OPTION_CAP],
            "packages": packages[:OPTION_CAP],
        })


class BatchListView(StaffImportView):
    parser_classes = [JSONParser, MultiPartParser, FormParser]

    def get(self, request):
        """Finished batches that can still be undone (inside the 24 hour window). Counts only, no rows."""
        now = timezone.now()
        rows = service.scoped(request.user).filter(
            status="committed", undo_deadline__gt=now,
        ).order_by("-committed_at", "-pk")[:LIST_CAP]
        return Response({"results": [batch_data(b) | {"committed_at": b.committed_at} for b in rows]})

    def post(self, request):
        try:
            kind, data, sheet = read_input(request)
            batch, meta = service.create_batch(request.user, kind=kind, data=data, sheet=sheet)
        except people_import.ImportError_ as exc:
            return bad_request(exc)
        return Response({**batch_data(batch, rows=True), "meta": meta}, status=status.HTTP_201_CREATED)


class BatchDetailView(StaffImportView):
    def get(self, request, pk):
        batch = service.scoped(request.user).filter(pk=pk).first()
        if batch is None:
            raise Http404
        return Response(batch_data(batch, rows=request.query_params.get("rows") == "1"))


class RowFixView(StaffImportView):
    parser_classes = [JSONParser]

    def patch(self, request, pk, row_no):
        if not isinstance(request.data, Mapping):
            return bad_request("Send the fields to change.")
        batch, row = service.fix_row(request.user, pk, row_no, dict(request.data))
        return Response({"batch": batch_data(batch), "row": row})


class CommitView(StaffImportView):
    parser_classes = [JSONParser]

    def post(self, request, pk):
        body = request.data if isinstance(request.data, Mapping) else {}
        state, obj = service.request_commit(
            request.user, pk, action=body.get("action"), adults_attested=body.get("adults_attested"),
            reason=body.get("reason") if isinstance(body.get("reason"), str) else "",
            params=body.get("params") if isinstance(body.get("params"), Mapping) else {},
        )
        if state == "approval":
            return Response(
                {"approval_required": True, "approval_id": obj.pk, "approval_status": obj.status,
                 "approval_reason": obj.reason},
                status=status.HTTP_202_ACCEPTED,
            )
        transaction.on_commit(lambda: service.enqueue_commit(obj.pk))
        return Response(batch_data(obj), status=status.HTTP_202_ACCEPTED)


class DryRunView(StaffImportView):
    """What a commit would do (counts only). Writes nothing."""

    parser_classes = [JSONParser]

    def post(self, request, pk):
        body = request.data if isinstance(request.data, Mapping) else {}
        out = service.dry_run(
            request.user, pk, action=body.get("action"),
            params=body.get("params") if isinstance(body.get("params"), Mapping) else {},
            reason=body.get("reason") if isinstance(body.get("reason"), str) else "",
        )
        return Response(out)


class UndoView(StaffImportView):
    def post(self, request, pk):
        batch = service.undo_batch(request.user, pk)
        return Response(batch_data(batch))


class ErrorFileView(StaffImportView):
    def get(self, request, pk):
        batch = service.scoped(request.user).filter(pk=pk).first()
        if batch is None:
            raise Http404
        resp = HttpResponse(service.errors_csv(batch), content_type="text/csv; charset=utf-8")
        resp["Content-Disposition"] = f'attachment; filename="import-{batch.pk}-errors.csv"'
        return resp
