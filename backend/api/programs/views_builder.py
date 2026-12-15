"""B1a staff API: program builder brief and outline.

GET/POST admin/program-builder/jobs/               list, create a job from a brief (no AI call)
GET      admin/program-builder/jobs/<id>/          job with its outlines
POST     admin/program-builder/jobs/<id>/outline/  ask the AI for an outline DRAFT

Order of answers: anonymous 401, non-staff 403, staff with PROGRAM_BUILDER_ENABLED off 404.
AI output is always a draft. Errors carry code, detail and detail_ar.
"""
from django.db import transaction
from django.http import Http404
from rest_framework import status as http
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView

from api.core.audit import record

from . import builder
from .flags import builder_enabled
from .models_builder import BuilderJob


class BuilderStaffView(APIView):
    permission_classes = [IsAdminUser]

    def check_permissions(self, request):
        super().check_permissions(request)
        if not builder_enabled():
            raise Http404

    def handle_exception(self, exc):
        if isinstance(exc, builder.BuilderRefused):
            en, ar = builder.MESSAGES[exc.code]
            return Response({"code": exc.code, "detail": en, "detail_ar": ar}, status=exc.status)
        return super().handle_exception(exc)


def _outline(o):
    return {
        "id": o.pk, "job_id": o.job_id, "number": o.number, "status": o.status,
        "sessions": o.sessions, "created_at": o.created_at.isoformat(),
    }


def _job(j, outlines=False):
    data = {
        "id": j.pk, "title": j.title, "brief": j.brief, "status": j.status,
        "program_id": j.program_id, "created_at": j.created_at.isoformat(),
    }
    if outlines:
        data["outlines"] = [_outline(o) for o in j.outlines.all()]
    return data


class JobListCreateView(BuilderStaffView):
    def get(self, request):
        rows = [_job(j) for j in BuilderJob.objects.all()[:100]]
        return Response({"count": len(rows), "results": rows})

    def post(self, request):
        title, brief = builder.clean_brief(request.data)
        with transaction.atomic():
            job = BuilderJob.objects.create(title=title, brief=brief, created_by=request.user)
            record(request.user, "create", "BuilderJob", object_id=job.pk, object_repr=title[:100],
                   changes={"status": job.status}, request=request)
        return Response(_job(job), status=http.HTTP_201_CREATED)


class JobDetailView(BuilderStaffView):
    def get(self, request, pk):
        job = BuilderJob.objects.filter(pk=pk).first()
        if job is None:
            raise Http404
        return Response(_job(job, outlines=True))


class JobOutlineView(BuilderStaffView):
    def post(self, request, pk):
        job = BuilderJob.objects.filter(pk=pk).first()
        if job is None:
            raise Http404
        outline = builder.generate_outline(job, request.user)
        record(request.user, "create", "BuilderOutline", object_id=outline.pk, object_repr=f"job {job.pk} #{outline.number}",
               changes={"status": outline.status, "sessions": len(outline.sessions)}, request=request)
        return Response(_outline(outline), status=http.HTTP_201_CREATED)
