"""P27-13a: admin upload of a LiaScript file. Backend only (the page is P27-13b).

Mounted at /api/v1/knowledge/lia-import/. Needs the catalogue code lia_import.manage (P27-01) for every
method. The flag LIA_IMPORT_ENABLED must be on: with it off every route answers 404 and nothing is
stored, queued or logged. An upload writes one LiaImportJob row and one audit row in one transaction, then
queues the rq job. The result is a DRAFT course only (see tasks.lia_import_tasks).
"""
import hashlib

from django.db import transaction
from django.shortcuts import get_object_or_404
from django.urls import path
from rest_framework.response import Response
from rest_framework.views import APIView

from api.core import audit
from api.core.permission_classes import HasPermission
from api.core.throttles import LiaImportUploadThrottle
from services import lia_messages
from services.lia_import import MAX_BYTES
from services.p27_flags import flag_on

from .models import LiaImportJob

CODE = "lia_import.manage"
MAX_LICENCE_CHARS = 2000
LIST_LIMIT = 50
# Form fields and multipart framing around the file. A request bigger than this is refused before parsing.
BODY_OVERHEAD = 64 * 1024


def _too_large():
    return Response({"code": "file_too_large",
                     "detail": "The file is larger than %d bytes." % MAX_BYTES,
                     "detail_ar": "حجم الملف أكبر من %d بايت." % MAX_BYTES}, status=413)


def _truthy(value):
    return value is True or (isinstance(value, str) and value.strip().lower() in ("true", "1", "yes", "on"))


def job_json(job):
    return {
        "id": job.pk, "status": job.status, "file_name": job.file_name, "file_sha256": job.file_sha256,
        "rights_attested": job.rights_attested, "licence_text": job.licence_text,
        "warnings": job.warnings, "gate_result": job.gate_result, "error": job.error,
        "status_text": lia_messages.status_text(job.status),
        "error_text": lia_messages.error_text(job.error),
        "warning_texts": [lia_messages.warning_text(w) for w in job.warnings or []],
        "result_course_id": job.result_course_id, "ai_calls": job.ai_calls,
        "ai_cost_usd": str(job.ai_cost_usd),
        "created_at": job.created_at.isoformat(),
        "finished_at": job.finished_at.isoformat() if job.finished_at else None,
    }


def _off():
    return Response({"detail": "Not found."}, status=404)


class LiaImportListCreateView(APIView):
    permission_classes = [HasPermission.for_code(CODE)]

    def get_throttles(self):
        # Permission is checked first, so anonymous users get 401/403 and are not counted.
        throttles = super().get_throttles()
        if self.request.method == "POST":
            throttles.append(LiaImportUploadThrottle())
        return throttles

    def get(self, request):
        if not flag_on("LIA_IMPORT_ENABLED"):
            return _off()
        return Response({"results": [job_json(j) for j in LiaImportJob.objects.all()[:LIST_LIMIT]]})

    def post(self, request):
        if not flag_on("LIA_IMPORT_ENABLED"):
            return _off()
        # The cap is enforced here, not only in nginx: a declared body size over the cap is refused before
        # the body is parsed, and the file is read at most MAX_BYTES + 1 bytes.
        try:
            declared = int(request.META.get("CONTENT_LENGTH") or 0)
        except ValueError:
            declared = 0
        if declared > MAX_BYTES + BODY_OVERHEAD:
            return _too_large()
        if not _truthy(request.data.get("rights_attested")):
            return Response({"code": "rights_attestation_required",
                             "detail": "Confirm you have the right to import this file.",
                             "detail_ar": "أكد أن لديك الحق في استيراد هذا الملف."}, status=400)
        licence = request.data.get("licence_text")
        licence = licence.strip() if isinstance(licence, str) else ""
        if not licence or len(licence) > MAX_LICENCE_CHARS:
            return Response({"code": "licence_text_required",
                             "detail": "Licence text is required (1 to %d characters)." % MAX_LICENCE_CHARS,
                             "detail_ar": "نص الترخيص مطلوب (من 1 إلى %d حرف)." % MAX_LICENCE_CHARS},
                            status=400)
        upload = request.FILES.get("file")
        if upload is None or not (upload.name or "").lower().endswith(".md"):
            return Response({"code": "md_file_required", "detail": "Upload one .md file.",
                             "detail_ar": "ارفع ملف .md واحدا."}, status=400)
        raw = upload.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            return _too_large()
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            return Response({"code": "not_utf8", "detail": "The file is not valid UTF-8 text.",
                             "detail_ar": "الملف ليس نصا صالحا بترميز UTF-8."}, status=400)
        if "\x00" in text:
            return Response({"code": "not_text", "detail": "The file looks binary.",
                             "detail_ar": "الملف يبدو ثنائيا."}, status=400)

        with transaction.atomic():
            job = LiaImportJob.objects.create(
                user=request.user, rights_attested=True, attested_by=request.user, licence_text=licence,
                file_name=(upload.name or "")[:200], file_sha256=hashlib.sha256(raw).hexdigest(),
                source_text=text,
            )
            audit.record(request.user, "lia_import.upload", "LiaImportJob", str(job.pk), str(job),
                         request=request, changes={"file_sha256": job.file_sha256, "bytes": len(raw),
                                                   "rights_attested": True})
        from tasks import lia_import_tasks

        try:
            lia_import_tasks.enqueue_lia_import_job(job.pk)
        except Exception:
            job.status, job.error, job.source_text = LiaImportJob.STATUS_FAILED, "queue_unavailable", ""
            job.save(update_fields=["status", "error", "source_text", "updated_at"])
            audit.record(request.user, "lia_import.finish", "LiaImportJob", str(job.pk), str(job),
                         request=request, strict=False,
                         changes={"status": job.status, "error": job.error, "course_id": None, "ai_calls": 0})
            return Response({"code": "queue_unavailable", "detail": "The job queue is not available.",
                             "detail_ar": "قائمة المهام غير متاحة.", "id": job.pk}, status=503)
        return Response({"id": job.pk, "status": job.status}, status=202)


class LiaImportDetailView(APIView):
    permission_classes = [HasPermission.for_code(CODE)]

    def get(self, request, pk):
        if not flag_on("LIA_IMPORT_ENABLED"):
            return _off()
        return Response(job_json(get_object_or_404(LiaImportJob, pk=pk)))


urlpatterns = [
    path("", LiaImportListCreateView.as_view(), name="lia-import-list"),
    path("<int:pk>/", LiaImportDetailView.as_view(), name="lia-import-detail"),
]
