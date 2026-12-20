"""P27-08a: H5P packages. Admin upload and review, signed-URL mint, and the content server.

Admin (staff with courses.change_course, or a superuser):
  GET/POST /api/v1/admin/courses/<id>/h5p/            list / upload (multipart: file, licence, source_url)
  POST     /api/v1/admin/h5p/<id>/approve/ | reject/  a human decision, audit-logged
Learner:
  GET /api/v1/courses/<slug>/h5p/<id>/url/            signed URL (cards.h5p entitlement, enrolled or staff)
Content (no cookies: the player runs in an opaque-origin iframe, so the token is the permission):
  GET /h5p-content/<sha256>/<token>/<relative path>

Check order everywhere: auth (401/403) first, then H5P_EMBED_ENABLED off -> 404. The content server has no
login, so it checks the flag first and then the token. Only `approved` packages are ever served.
Nothing here is AI-approved: approving needs a signed-in person.
"""

import mimetypes
import posixpath
import shutil

from django.db import transaction
from django.http import FileResponse, Http404, HttpResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.views.decorators.http import require_safe
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from api.core.audit import record
from api.courses import access_gate
from services import h5p_package
from services.p27_flags import flag_on

from .models import Course, CourseEnrollment, H5PPackage
from .views_learning_mode import CanChangeCourse


def _row(p):
    return {
        "id": p.pk, "course": p.course_id, "title": p.title, "sha256": p.sha256, "status": p.status,
        "main_library": p.main_library, "library_list": p.library_list, "licence": p.licence,
        "source_url": p.source_url, "attribution": _attribution(p), "reject_reasons": p.reject_reasons,
        "reject_reasons_text": [h5p_package.reason_text(c) for c in p.reject_reasons],
        "attested_by": p.attested_by_id, "reviewed_by": p.reviewed_by_id,
        "approved_at": p.approved_at, "created_at": p.created_at,
    }


def _attribution(p):
    """The package's own attribution data, for the 08b host to show. Empty strings when the package has none."""
    return {"title": p.title, "author": p.author, "source": p.attribution_source,
            "licence": p.package_licence or p.licence, "licence_url": p.licence_url}


def _fail(error, code, status, **extra):
    """An error body: English `error` (kept for old clients), stable `code`, and `message` with English and Arabic."""
    return Response({"error": error, "code": code, "message": h5p_package.error_text(code), **extra}, status=status)


class _FlagAfterAuth(APIView):
    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)  # auth first: anonymous gets 401, a non-admin 403
        if not flag_on("H5P_EMBED_ENABLED"):
            raise Http404


class AdminH5PListUploadView(_FlagAfterAuth):
    permission_classes = [CanChangeCourse]

    def get(self, request, pk):
        course = get_object_or_404(Course, pk=pk)
        return Response([_row(p) for p in course.h5p_packages.all()])

    def post(self, request, pk):
        course = get_object_or_404(Course, pk=pk)
        upload = request.FILES.get("file")
        if upload is None:
            return _fail("file is required", "file_required", 400)
        licence = str(request.data.get("licence") or "").strip()[:200]
        source_url = str(request.data.get("source_url") or "").strip()[:500]
        reasons, info = h5p_package.inspect(upload, licence, source_url)
        if not info["sha256"]:
            # Too large or not a zip: nothing to key a row on and nothing to keep.
            return Response({"status": H5PPackage.STATUS_REJECTED, "reject_reasons": reasons,
                             "reject_reasons_text": [h5p_package.reason_text(c) for c in reasons]}, status=400)
        pkg = None
        try:
            with transaction.atomic():
                existing = H5PPackage.objects.select_for_update().filter(course=course, sha256=info["sha256"]).first()
                if existing is not None and existing.status != H5PPackage.STATUS_REJECTED:
                    return _fail("already uploaded", "duplicate", 409, id=existing.pk)
                pkg = existing or H5PPackage(course=course, sha256=info["sha256"])
                pkg.title, pkg.main_library, pkg.library_list = info["title"], info["main_library"], info["library_list"]
                pkg.package_licence, pkg.author = info["package_licence"], info["author"]
                pkg.attribution_source, pkg.licence_url = info["attribution_source"], info["licence_url"]
                pkg.licence, pkg.source_url, pkg.attested_by = licence, source_url, request.user
                pkg.reject_reasons = reasons
                pkg.reviewed_by, pkg.approved_at = None, None
                pkg.status = H5PPackage.STATUS_REJECTED if reasons else H5PPackage.STATUS_DRAFT
                pkg.save()
                shutil.rmtree(h5p_package.package_dir(pkg.pk), ignore_errors=True)  # stale files of an earlier try
                if not reasons:
                    try:
                        h5p_package.unpack(upload, pkg.pk)
                    except Exception:  # noqa: BLE001
                        shutil.rmtree(h5p_package.package_dir(pkg.pk), ignore_errors=True)
                        pkg.status, pkg.reject_reasons = H5PPackage.STATUS_REJECTED, ["unpack_failed"]
                        pkg.save(update_fields=["status", "reject_reasons"])
                record(request.user, "create", "H5PPackage", object_id=pkg.pk, object_repr=pkg.title or "",
                       changes={"status": pkg.status, "sha256": pkg.sha256, "reasons": pkg.reject_reasons},
                       request=request)
        except Exception:
            # The row change is rolled back, so no file may stay behind without a row.
            if pkg is not None and pkg.pk:
                shutil.rmtree(h5p_package.package_dir(pkg.pk), ignore_errors=True)
            raise
        return Response(_row(pkg), status=201 if pkg.status == H5PPackage.STATUS_DRAFT else 400)


class AdminH5PReviewView(_FlagAfterAuth):
    permission_classes = [CanChangeCourse]
    action = None  # "approve" or "reject", set in urls

    def post(self, request, pk):
        with transaction.atomic():
            pkg = get_object_or_404(H5PPackage.objects.select_for_update(), pk=pk)
            old = pkg.status
            if self.action == "approve":
                if old != H5PPackage.STATUS_DRAFT:
                    return _fail("only a draft can be approved", "not_draft", 409)
                if not h5p_package.package_dir(pkg.pk).is_dir():
                    return _fail("package files are missing", "files_missing", 409)
                pkg.status, pkg.reviewed_by, pkg.approved_at = H5PPackage.STATUS_APPROVED, request.user, timezone.now()
                fields = ["status", "reviewed_by", "approved_at"]
            else:
                if old == H5PPackage.STATUS_REJECTED:
                    return Response(_row(pkg))
                pkg.status, pkg.reviewed_by, pkg.approved_at = H5PPackage.STATUS_REJECTED, request.user, None
                pkg.reject_reasons = list(pkg.reject_reasons) + ["rejected_by_reviewer"]
                fields = ["status", "reviewed_by", "approved_at", "reject_reasons"]
                # A rejected package is never served or approved again (upload the file again), so drop its files.
                transaction.on_commit(lambda: shutil.rmtree(h5p_package.package_dir(pkg.pk), ignore_errors=True))
            pkg.save(update_fields=fields)
            record(request.user, "update", "H5PPackage", object_id=pkg.pk, object_repr=pkg.title or "",
                   changes={"status": {"from": old, "to": pkg.status}}, request=request)
        return Response(_row(pkg))


class H5PSignedUrlView(_FlagAfterAuth):
    permission_classes = [IsAuthenticated]

    def get(self, request, slug, pk):
        course = get_object_or_404(Course, slug=slug)
        pkg = get_object_or_404(H5PPackage, pk=pk, course=course, status=H5PPackage.STATUS_APPROVED)
        user = request.user
        if not (user.is_staff or CourseEnrollment.objects.filter(user=user, course=course).exists()):
            return _fail("not enrolled", "not_enrolled", 403)
        if not access_gate.feature_on(user, "cards.h5p"):
            # Fallback, no URL. 402 so the front end shows the plain fallback or an upsell.
            return _fail("entitlement required", "entitlement_required", 402, feature="cards.h5p", url=None)
        token, expires = h5p_package.make_token(pkg)
        response = Response({"url": f"/h5p-content/{pkg.sha256}/{token}/", "expires_at": expires,
                             "attribution": _attribution(pkg)})
        response["Cache-Control"] = "no-store"
        return response


@require_safe
def h5p_content(request, sha256, token, rel_path):
    """Serve one file of an approved package. 404 for every failure, with no hint which check failed."""
    if not flag_on("H5P_EMBED_ENABLED"):
        raise Http404
    pid = h5p_package.parse_token(token, sha256)
    if pid is None:
        raise Http404
    pkg = H5PPackage.objects.filter(pk=pid, sha256=sha256, status=H5PPackage.STATUS_APPROVED).first()
    if pkg is None:
        raise Http404
    path = h5p_package.resolve_file(pkg.pk, rel_path)
    if path is None:
        raise Http404
    ext = posixpath.splitext(path.name)[1].lower()
    ctype = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
    if request.method == "HEAD":
        response = HttpResponse(content_type=ctype)
    else:
        response = FileResponse(open(path, "rb"), content_type=ctype)  # H5P_SERVE_MODE "django" (the only mode in 08a)
    response["Content-Security-Policy"] = h5p_package.CSP
    response["X-Content-Type-Options"] = "nosniff"
    response["X-Frame-Options"] = "SAMEORIGIN"
    response["Cache-Control"] = "no-store"
    # P27-08b: the sealed player frame has an opaque origin, so its fetch of h5p.json needs CORS. The signed token in the
    # path is the permission, no cookie is read, so "*" is safe here. nginx must not add this header again.
    response["Access-Control-Allow-Origin"] = "*"
    response.headers.pop("Content-Disposition", None)  # FileResponse adds "inline; filename=..."
    if ext not in h5p_package.INLINE_EXT:
        response["Content-Disposition"] = "attachment"
    return response
