"""P27-09: ink stories. Staff import a compiled ink JSON as a draft and publish it. Learners read published ones.

Staff (courses.change_course, or a superuser):
  GET/POST /api/v1/admin/ink-stories/            list / import (JSON body: title, compiled_json, or compiled_json as text)
  POST     /api/v1/admin/ink-stories/<id>/publish/   a human decision, audit-logged
Learner:
  GET /api/v1/ink-stories/<id>/                  a published story

Check order: auth (401/403) first, then INK_STORY_ENABLED off -> 404.
"""

import json

from django.db import transaction
from django.http import Http404
from django.shortcuts import get_object_or_404
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from api.core.audit import record
from services.p27_flags import flag_on

from .models import InkStory
from .views_learning_mode import CanChangeCourse

MAX_BYTES = 1_000_000  # shortcut: one size cap for the whole body, raise it when a real story needs more


def _row(s, with_json=False):
    row = {"id": s.pk, "title": s.title, "status": s.status, "created_by": s.created_by_id,
           "created_at": s.created_at, "updated_at": s.updated_at}
    if with_json:
        row["compiled_json"] = s.compiled_json
    return row


def _err(code, message, status=400):
    return Response({"error": message, "code": code}, status=status)


class _FlagAfterAuth(APIView):
    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)  # auth first: anonymous gets 401, a non-admin 403
        if not flag_on("INK_STORY_ENABLED"):
            raise Http404


class AdminInkStoryListImportView(_FlagAfterAuth):
    permission_classes = [CanChangeCourse]

    def get(self, request):
        return Response([_row(s) for s in InkStory.objects.all()[:200]])

    def post(self, request):
        title = str(request.data.get("title") or "").strip()[:200]
        if not title:
            return _err("title_required", "title is required")
        data = request.data.get("compiled_json")
        if isinstance(data, str):
            if len(data.encode("utf-8")) > MAX_BYTES:
                return _err("too_large", "story is too large", 413)
            try:
                data = json.loads(data)
            except ValueError:
                return _err("bad_json", "compiled_json is not valid JSON")
        if not isinstance(data, dict) or not isinstance(data.get("inkVersion"), int) or isinstance(data.get("inkVersion"), bool):
            return _err("not_ink", "compiled_json must be a compiled ink story with an inkVersion")
        if len(json.dumps(data).encode("utf-8")) > MAX_BYTES:
            return _err("too_large", "story is too large", 413)
        with transaction.atomic():
            story = InkStory.objects.create(title=title, compiled_json=data, created_by=request.user)
            record(request.user, "create", "InkStory", object_id=story.pk, object_repr=title,
                   changes={"status": story.status}, request=request)
        return Response(_row(story), status=201)


class AdminInkStoryPublishView(_FlagAfterAuth):
    permission_classes = [CanChangeCourse]

    def post(self, request, pk):
        with transaction.atomic():
            story = get_object_or_404(InkStory.objects.select_for_update(), pk=pk)
            old = story.status
            if old != InkStory.STATUS_PUBLISHED:
                story.status = InkStory.STATUS_PUBLISHED
                story.save(update_fields=["status", "updated_at"])
                record(request.user, "update", "InkStory", object_id=story.pk, object_repr=story.title,
                       changes={"status": {"from": old, "to": story.status}}, request=request)
        return Response(_row(story))


class InkStoryReadView(_FlagAfterAuth):
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):
        story = get_object_or_404(InkStory, pk=pk, status=InkStory.STATUS_PUBLISHED)
        response = Response(_row(story, with_json=True))
        response["Cache-Control"] = "no-store"
        return response
