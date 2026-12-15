"""Staff routes under /api/v1/admin/users/ for tags and bulk actions (P24-A2 T1, T2, T3).

tags/                              GET list (with counts), POST create
tags/<id>/                         PATCH rename or recolour, DELETE
bulk/                              POST run an action on user ids; may answer 202 with an approval
bulk/export/                       POST ask for an export (always needs approval)
bulk/export/<approval_id>/         GET the file once a different super admin approved it

Order of answers: anonymous 401, non-staff 403, staff with USERS_BULK_ENABLED off 404.
"""
import re
from collections.abc import Mapping
from urllib.parse import urlencode

from django.db import IntegrityError, transaction
from django.db.models import Count
from django.http import Http404, HttpResponse, StreamingHttpResponse
from django.urls import reverse
from rest_framework import status
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView

from api.access.roles import notify_in_app
from api.core.audit import record
from api.core.permission_catalogue import has_catalogue_permission

from . import bulk
from .models import UserTag
from .staff_mfa import require_recent_mfa
from .throttles import AdminPiiExportThrottle

COLOR = re.compile(r"^#[0-9a-fA-F]{6}$")


class StaffBulkView(APIView):
    permission_classes = [IsAdminUser]

    def check_permissions(self, request):
        super().check_permissions(request)
        if not bulk.enabled():
            raise Http404

    def handle_exception(self, exc):
        if isinstance(exc, bulk.BulkRefused):
            return Response({"detail": str(exc)}, status=exc.status)
        return super().handle_exception(exc)


def body(request):
    return request.data if isinstance(request.data, Mapping) else {}


def tag_json(t, count=None):
    out = {"id": t.pk, "name": t.name, "color": t.color}
    if count is not None:
        out["users"] = count
    return out


def clean_tag(data, partial=False):
    out = {}
    if "name" in data or not partial:
        name = data.get("name")
        if not isinstance(name, str) or not 1 <= len(name.strip()) <= 40:
            raise bulk.BulkRefused("name must be 1 to 40 characters.")
        out["name"] = name.strip()
    if "color" in data:
        color = data["color"]
        if not isinstance(color, str) or (color and not COLOR.match(color)):
            raise bulk.BulkRefused("color must be empty or like #1a2b3c.")
        out["color"] = color
    return out


class TagListView(StaffBulkView):
    def get(self, request):
        tags = UserTag.objects.annotate(n=Count("links"))
        return Response({"results": [tag_json(t, t.n) for t in tags]})

    def post(self, request):
        fields = clean_tag(body(request))
        try:
            with transaction.atomic():
                tag = UserTag.objects.create(created_by=request.user, **fields)
                record(request.user, "tag_created", "UserTag", object_id=tag.pk, object_repr=f"tag {tag.pk}",
                       changes={"tag_id": tag.pk}, request=request)
        except IntegrityError:
            return Response({"detail": "A tag with this name exists."}, status=status.HTTP_409_CONFLICT)
        return Response(tag_json(tag, 0), status=status.HTTP_201_CREATED)


class TagDetailView(StaffBulkView):
    def patch(self, request, pk):
        fields = clean_tag(body(request), partial=True)
        if not fields:
            raise bulk.BulkRefused("Send name or color.")
        try:
            with transaction.atomic():
                tag = UserTag.objects.select_for_update().filter(pk=pk).first()
                if tag is None:
                    raise Http404
                for k, v in fields.items():
                    setattr(tag, k, v)
                tag.save()
                record(request.user, "tag_updated", "UserTag", object_id=tag.pk, object_repr=f"tag {tag.pk}",
                       changes={"tag_id": tag.pk, "fields": sorted(fields)}, request=request)
        except IntegrityError:
            return Response({"detail": "A tag with this name exists."}, status=status.HTTP_409_CONFLICT)
        return Response(tag_json(tag))

    def delete(self, request, pk):
        with transaction.atomic():
            tag = UserTag.objects.select_for_update().filter(pk=pk).first()
            if tag is None:
                raise Http404
            links = tag.links.count()
            tag.delete()
            record(request.user, "tag_deleted", "UserTag", object_id=pk, object_repr=f"tag {pk}",
                   changes={"tag_id": pk, "links_removed": links}, request=request)
        return Response(status=status.HTTP_204_NO_CONTENT)


class BulkRunView(StaffBulkView):
    def post(self, request):
        data = body(request)
        approval_id = data.get("approval_id")
        if approval_id is not None and (isinstance(approval_id, bool) or not isinstance(approval_id, int)):
            raise bulk.BulkRefused("approval_id must be a number.")
        state, obj = bulk.run(
            request.user, data.get("action"), data.get("user_ids"), data.get("params"), data.get("reason"),
            approval_id=approval_id, request=request)
        if state == "approval":
            return Response({"approval_required": True, "approval_id": obj.pk, "approval_status": obj.status},
                            status=status.HTTP_202_ACCEPTED)
        return Response(obj)


class PiiExportView(StaffBulkView):
    """P06-S2-T05: a learner-PII export needs the users.user.export code, a fresh second factor
    and the per-user rate limit. Order: 401, 403 (not staff), 404 (flag off), 403 (no code), 403 (step-up)."""

    throttle_classes = [AdminPiiExportThrottle]

    def check_permissions(self, request):
        super().check_permissions(request)
        if not has_catalogue_permission(request.user, "users.user.export"):
            self.permission_denied(request, message="You do not have permission to export users.")

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        require_recent_mfa(request, force=True)  # raises 403 mfa_step_up_required


class ExportRequestView(PiiExportView):
    def post(self, request):
        data = body(request)
        req = bulk.request_export(request.user, data, data.get("format"), data.get("reason"), request=request)
        return Response({"approval_required": True, "approval_id": req.pk, "approval_status": req.status},
                        status=status.HTTP_202_ACCEPTED)


class ExportLinkView(PiiExportView):
    """GET the short-lived signed link for an approved export. Reads and marks nothing."""

    def get(self, request, approval_id):
        token, ttl = bulk.export_link(request.user, approval_id)
        url = reverse("users-bulk-export-file", args=[approval_id]) + "?" + urlencode({"t": token})
        return Response({"url": url, "expires_in": ttl})


class ExportDownloadView(PiiExportView):
    """GET the file. Needs the signed link from ExportLinkView (?t=...). CSV is streamed."""

    def get(self, request, approval_id):
        content, ctype, name = bulk.download_export(request.user, approval_id, request.query_params.get("t"),
                                                    request=request)
        notify_in_app(f"Learner export downloaded: approval {approval_id}", f"By user {request.user.pk}.")
        if isinstance(content, bytes):
            resp = HttpResponse(content, content_type=ctype)
        else:
            resp = StreamingHttpResponse(content, content_type=ctype)
        resp["Content-Disposition"] = f'attachment; filename="{name}"'
        resp["Cache-Control"] = "no-store"
        return resp
