"""P19-A2-T1/T2: cohort materials.

Staff API (instructors may read): /programs/admin/cohorts/<id>/materials/.
Learner API: /programs/<slug>/cohorts/<id>/materials/.

Answer order, both APIs: 401 anonymous, 403 no role on the cohort, then 404 while
PROGRAMS_MATERIALS_ENABLED is off (so only staff and members ever see the 404).
"""
from django.db import transaction
from django.http import Http404
from rest_framework import serializers, status as http
from rest_framework.exceptions import APIException, PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from api.core.audit import record

from . import materials
from .flags import materials_enabled
from .models import Cohort, ProgramMaterial
from .views_sessions import CohortSessionBase


class BilingualError(APIException):
    """400 whose body stays flat: code, detail (request language), detail_en, detail_ar."""

    status_code = 400


MESSAGES = {
    "release_session_other_program": ("The session belongs to another program.", "الجلسة تابعة لبرنامج آخر."),
    "release_session_other_cohort": ("The session belongs to another cohort.", "الجلسة تابعة لدفعة أخرى."),
    "scheduled_needs_release": (
        "A scheduled material needs a release time or a release session.",
        "المادة المجدولة تحتاج وقت إصدار أو جلسة إصدار.",
    ),
}


class MaterialSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProgramMaterial
        fields = [
            "id", "kind", "title_en", "title_ar", "description_en", "description_ar", "url", "order",
            "visibility", "release_at", "release_session", "cohort", "program", "created_at", "updated_at",
        ]
        read_only_fields = ["id", "cohort", "program", "created_at", "updated_at"]
        extra_kwargs = {"order": {"max_value": 100_000}}

    def validate(self, attrs):
        cohort = self.context["cohort"]
        probe = ProgramMaterial(program=cohort.program, cohort=cohort)
        for name in ("visibility", "release_at", "release_session"):
            default = getattr(self.instance, name, None) if self.instance else getattr(probe, name)
            setattr(probe, name, attrs.get(name, default))
        from django.core.exceptions import ValidationError as DjangoValidationError

        try:
            probe.clean()
        except DjangoValidationError as exc:
            err = exc.error_dict if hasattr(exc, "error_dict") else {"non_field_errors": exc.error_list}
            first = next(iter(err.values()))[0]
            code = first.code or "invalid"
            en, ar = MESSAGES.get(code, (first.messages[0], first.messages[0]))
            request = self.context.get("request")
            lang = (request.query_params.get("lang") or request.headers.get("Accept-Language", "")) if request else ""
            raise BilingualError(
                {"code": code, "detail": ar if lang.lower().startswith("ar") else en, "detail_en": en, "detail_ar": ar}
            )
        return attrs


class MaterialsBase(CohortSessionBase):
    """Staff and the cohort's instructors read; only is_staff writes."""

    staff_only = ("post", "patch")

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        if not materials_enabled():
            raise Http404


class MaterialListCreateView(MaterialsBase):
    def get(self, request, cohort_id):
        rows = ProgramMaterial.objects.filter(cohort=self.cohort).order_by("order", "id")[:500]
        return Response({"results": MaterialSerializer(rows, many=True, context={"cohort": self.cohort}).data})

    def post(self, request, cohort_id):
        ser = MaterialSerializer(data=request.data, context={"cohort": self.cohort, "request": request})
        ser.is_valid(raise_exception=True)
        with transaction.atomic():
            m = ser.save(cohort=self.cohort, program=self.cohort.program)
            record(request.user, "create", "ProgramMaterial", object_id=m.pk, object_repr=str(m),
                   changes={"cohort": self.cohort.pk, "visibility": m.visibility}, request=request)
        return Response(MaterialSerializer(m, context={"cohort": self.cohort}).data, status=http.HTTP_201_CREATED)


class MaterialDetailView(MaterialsBase):
    def _row(self, pk):
        try:
            return ProgramMaterial.objects.get(pk=pk, cohort=self.cohort)
        except ProgramMaterial.DoesNotExist:
            raise Http404

    def get(self, request, cohort_id, pk):
        return Response(MaterialSerializer(self._row(pk), context={"cohort": self.cohort}).data)

    def patch(self, request, cohort_id, pk):
        m = self._row(pk)
        ser = MaterialSerializer(m, data=request.data, partial=True, context={"cohort": self.cohort, "request": request})
        ser.is_valid(raise_exception=True)
        with transaction.atomic():
            m = ser.save()
            record(request.user, "update", "ProgramMaterial", object_id=m.pk, object_repr=str(m),
                   changes={k: (ser.validated_data[k] if k == "visibility" else "changed") for k in ser.validated_data},
                   request=request)
        return Response(MaterialSerializer(m, context={"cohort": self.cohort}).data)


class LearnerMaterialsView(APIView):
    """GET the released, learner-visible materials of a cohort the user belongs to."""

    permission_classes = [IsAuthenticated]

    def get(self, request, slug, cohort_id):
        cohort = Cohort.objects.select_related("program").filter(pk=cohort_id, program__slug=slug).first()
        # A missing cohort answers like "not yours", so ids reveal nothing.
        allowed = request.user.is_staff or (cohort is not None and materials.is_learner_member(request.user, cohort))
        if not allowed:
            raise PermissionDenied()
        if cohort is None or not materials_enabled():
            raise Http404
        lang = request.query_params.get("lang") or request.headers.get("Accept-Language", "")
        rows = materials.learner_materials(cohort)
        return Response({"results": [materials.learner_payload(m, lang) for m in rows]})
