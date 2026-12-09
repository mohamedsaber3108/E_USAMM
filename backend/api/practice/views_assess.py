"""P20-A6 staff API: items across content, visibility edits and the AI item generator.

Staff only (IsAdminUser runs first, so strangers get 401/403). With ASSESS_V2_ENABLED off,
staff get 404. Lists carry no answer keys: keys stay in the staff template detail view.
Every write records an AdminAuditLog row in the same transaction (fail closed).
"""

from django.db import transaction
from django.http import Http404
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView

from api.core.audit import record
from api.courses.models import ITEM_VISIBILITY_CHOICES, AssessmentQuestion, Course, Lesson
from services.assessment_item_generator import GEN_VISIBILITIES, AIOff, generate_items

from .flags import assess_v2_enabled
from .models import ItemTemplate

VISIBILITIES = tuple(v for v, _ in ITEM_VISIBILITY_CHOICES)
KINDS = ("practice", "assessment")
LIMIT = 500


def _bad(code, detail="", http=status.HTTP_400_BAD_REQUEST):
    return Response({"code": code, "detail": detail}, status=http)


class AssessStaffView(APIView):
    permission_classes = [IsAdminUser]

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)  # authentication and permission first
        if not assess_v2_enabled():
            raise Http404


def _practice_row(t):
    return {
        "kind": "practice", "id": t.pk, "code": t.code, "title": t.title, "family": t.family,
        "course_id": t.course_id, "lesson_id": t.lesson_id, "visibility": t.visibility,
        "status": t.status, "ai_generated": t.ai_generated,
    }


def _assessment_row(q):
    return {
        "kind": "assessment", "id": q.pk, "code": "", "title": q.question_text[:120], "family": q.question_type,
        "course_id": q.assessment.course_id, "lesson_id": q.source_card.lesson_id if q.source_card_id else None,
        "visibility": q.visibility, "status": "active" if q.is_active else "inactive", "ai_generated": False,
    }


def _int_param(request, name):
    raw = request.query_params.get(name)
    if raw in (None, ""):
        return None, None
    try:
        return int(raw), None
    except ValueError:
        return None, _bad("invalid_field", name)


class ItemListView(AssessStaffView):
    """GET /api/v1/practice/admin/items/?course=&lesson=&visibility=&kind="""

    def get(self, request):
        course, err = _int_param(request, "course")
        if err:
            return err
        lesson, err = _int_param(request, "lesson")
        if err:
            return err
        vis = request.query_params.get("visibility")
        kind = request.query_params.get("kind")
        if vis and vis not in VISIBILITIES:
            return _bad("invalid_field", "visibility")
        if kind and kind not in KINDS:
            return _bad("invalid_field", "kind")
        rows = []
        if kind in (None, "", "practice"):
            qs = ItemTemplate.objects.order_by("code")
            if course is not None:
                qs = qs.filter(course_id=course)
            if lesson is not None:
                qs = qs.filter(lesson_id=lesson)
            if vis:
                qs = qs.filter(visibility=vis)
            rows += [_practice_row(t) for t in qs[:LIMIT]]
        if kind in (None, "", "assessment"):
            qs = AssessmentQuestion.objects.select_related("assessment", "source_card").order_by("id")
            if course is not None:
                qs = qs.filter(assessment__course_id=course)
            if lesson is not None:
                qs = qs.filter(source_card__lesson_id=lesson)
            if vis:
                qs = qs.filter(visibility=vis)
            rows += [_assessment_row(q) for q in qs[:LIMIT]]
        return Response({"count": len(rows), "results": rows})


class ItemVisibilityView(AssessStaffView):
    """PATCH /api/v1/practice/admin/items/<kind>/<pk>/visibility/ {visibility}"""

    def patch(self, request, kind, pk):
        data = request.data if isinstance(request.data, dict) else {}
        vis = data.get("visibility")
        if vis not in VISIBILITIES:
            return _bad("invalid_field", "visibility")
        if kind not in KINDS:
            raise Http404
        model = ItemTemplate if kind == "practice" else AssessmentQuestion
        with transaction.atomic():
            obj = get_object_or_404(model.objects.select_for_update(), pk=pk)
            before = obj.visibility
            if before != vis:
                obj.visibility = vis
                obj.save(update_fields=["visibility"])
                record(request.user, "update", model.__name__, object_id=obj.pk, object_repr=str(obj)[:200],
                       changes={"action": "visibility", "visibility": {"from": before, "to": vis}}, request=request)
        return Response({"kind": kind, "id": obj.pk, "visibility": obj.visibility})


class ItemGenerateView(AssessStaffView):
    """POST /api/v1/practice/admin/items/generate/ {course, lesson?, count?, visibility?}

    Makes draft items. 503 ``ai_off`` when the AI kill switch is off.
    """

    def post(self, request):
        data = request.data if isinstance(request.data, dict) else {}
        course_id, lesson_id = data.get("course"), data.get("lesson")
        count, vis = data.get("count", 5), data.get("visibility", "internal")
        if isinstance(course_id, bool) or not isinstance(course_id, int):
            return _bad("invalid_field", "course")
        if isinstance(count, bool) or not isinstance(count, int) or not 1 <= count <= 10:
            return _bad("invalid_field", "count")
        if vis not in GEN_VISIBILITIES:
            return _bad("invalid_field", "visibility")
        course = get_object_or_404(Course, pk=course_id)
        lesson = None
        if lesson_id is not None:
            if isinstance(lesson_id, bool) or not isinstance(lesson_id, int):
                return _bad("invalid_field", "lesson")
            lesson = get_object_or_404(Lesson, pk=lesson_id, module__course=course)
        try:
            result = generate_items(course, lesson=lesson, count=count, visibility=vis)
        except AIOff:
            return _bad("ai_off", "The AI is switched off.", status.HTTP_503_SERVICE_UNAVAILABLE)
        with transaction.atomic():
            record(request.user, "create", "ItemTemplate", object_id=course.pk, object_repr=course.title[:200],
                   changes={"action": "ai_generate", "created": [t.pk for t in result["created"]],
                            "rejected": len(result["rejected"]), "skipped": result["skipped"]}, request=request)
        return Response({
            "created": [_practice_row(t) for t in result["created"]],
            "rejected": result["rejected"], "skipped": result["skipped"],
        }, status=status.HTTP_201_CREATED)
