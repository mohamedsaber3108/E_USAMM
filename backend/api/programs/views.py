"""Learner API for programs. Everything answers 404 while the flag is off."""
from django.db import IntegrityError, transaction
from django.db.models import Count
from django.http import Http404
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.settings import api_settings
from rest_framework.views import APIView

from api.core.throttles import ProgramEnrollThrottle

from . import services
from .flags import programs_enabled
from .models import Program, ProgramEnrollment, ProgramItem
from .serializers import (
    EnrollmentSerializer,
    MyProgramSerializer,
    ProgramListSerializer,
    item_payload,
)


class FlagGatedView(APIView):
    def initial(self, request, *args, **kwargs):
        # Auth and permissions first, so anonymous writes get 401 and a method the
        # view does not have gets 405, whatever the flag says.
        super().initial(request, *args, **kwargs)
        if hasattr(self, request.method.lower()) and not programs_enabled():
            raise Http404


def _published():
    return Program.objects.filter(status=Program.STATUS_PUBLISHED)


class ProgramListView(FlagGatedView):
    permission_classes = [AllowAny]

    def get(self, request):
        qs = _published().annotate(item_count=Count("items")).order_by("title_en")
        data = ProgramListSerializer(qs, many=True, context={"request": request}).data
        return Response({"results": data})


class ProgramDetailView(FlagGatedView):
    permission_classes = [AllowAny]

    def get(self, request, slug):
        try:
            program = _published().get(slug=slug)
        except Program.DoesNotExist:
            raise Http404
        enrollment = None
        if request.user.is_authenticated:
            enrollment = ProgramEnrollment.objects.filter(user=request.user, program=program).first()
            if enrollment and enrollment.status != ProgramEnrollment.STATUS_DROPPED:
                services.recompute(enrollment)  # ADR-P10-003: fresh state on read
        items = list(
            ProgramItem.objects.filter(program=program)
            .select_related("program", "course", "simulation_template")
            .order_by("order", "id")
        )
        rows = services.item_states(enrollment, items)
        program.item_count = len(items)
        body = ProgramListSerializer(program, context={"request": request}).data
        body["items"] = [item_payload(r) for r in rows]
        body["enrollment"] = EnrollmentSerializer(enrollment).data if enrollment else None
        return Response(body)


class ProgramEnrollView(FlagGatedView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [*api_settings.DEFAULT_THROTTLE_CLASSES, ProgramEnrollThrottle]

    def post(self, request, slug):
        try:
            program = _published().get(slug=slug)
        except Program.DoesNotExist:
            raise Http404
        if program.access_mode != Program.ACCESS_FREE:
            # ADR-P10-006: nothing is sold in slice 1.
            return Response(
                {"code": "purchase_required", "detail": "This program must be purchased."},
                status=status.HTTP_402_PAYMENT_REQUIRED,
            )
        created = False
        try:
            with transaction.atomic():
                enrollment, created = ProgramEnrollment.objects.get_or_create(user=request.user, program=program)
        except IntegrityError:
            enrollment = ProgramEnrollment.objects.get(user=request.user, program=program)
        if enrollment.status == ProgramEnrollment.STATUS_DROPPED:
            enrollment.status = ProgramEnrollment.STATUS_ACTIVE
            enrollment.save(update_fields=["status"])
        services.recompute(enrollment)
        return Response(
            EnrollmentSerializer(enrollment).data,
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )


class MyProgramsView(FlagGatedView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        enrollments = list(
            ProgramEnrollment.objects.filter(user=request.user)
            .exclude(status=ProgramEnrollment.STATUS_DROPPED)
            .select_related("program")
            .annotate(item_count=Count("program__items"))
        )
        for e in enrollments:
            services.recompute(e)
            e.program.item_count = e.item_count
        data = MyProgramSerializer(enrollments, many=True, context={"request": request}).data
        return Response({"results": data})
