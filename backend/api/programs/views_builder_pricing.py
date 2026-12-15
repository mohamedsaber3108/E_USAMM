"""B1c staff API: builder price band and cost log.

POST admin/program-builder/jobs/<id>/price-band/          ask the AI to explain a rule-based band (a SUGGESTION)
GET  admin/program-builder/jobs/<id>/price-band/          suggestions and decisions
POST admin/program-builder/jobs/<id>/price-band/decide/   {"low", "high", "currency"} the admin sets the band
GET  admin/program-builder/jobs/<id>/costs/               tokens and USD per generation step (usd null when a model has no price)
GET  admin/program-builder/programs/<id>/costs/           the same, summed over every job of one program

Same access order as B1a: anonymous 401, non-staff 403, no programs.builder.run 403, flag off 404.
No price is applied to a program from here. Errors carry code, detail and detail_ar.
"""
from decimal import Decimal

from django.http import Http404
from rest_framework import status as http
from rest_framework.response import Response
from rest_framework.settings import api_settings

from . import builder, builder_costs, builder_pricing
from .models import Program
from .models_builder import BuilderJob, BuilderPriceBand
from .throttles import BuilderPriceDecideThrottle, BuilderPricingThrottle
from .views_builder import BuilderStaffView

CENT = Decimal("0.01")
NOTE = ("A suggestion only. The admin sets the price. Nothing is applied automatically.",
        "اقتراح فقط. المسؤول هو من يحدد السعر. لا يُطبَّق شيء تلقائيا.")


class PricingStaffView(BuilderStaffView):
    def handle_exception(self, exc):
        if isinstance(exc, builder.BuilderRefused) and exc.code in builder_pricing.MESSAGES:
            en, ar = builder_pricing.MESSAGES[exc.code]
            return Response({"code": exc.code, "detail": en, "detail_ar": ar}, status=exc.status)
        return super().handle_exception(exc)


def _band(b):
    return {
        "id": b.pk, "job_id": b.job_id, "status": b.status,
        "low": str(Decimal(b.low).quantize(CENT)), "high": str(Decimal(b.high).quantize(CENT)),
        "currency": b.currency, "rationale": b.rationale, "applied": False, "created_at": b.created_at.isoformat(),
    }


def _job(pk):
    job = BuilderJob.objects.filter(pk=pk).first()
    if job is None:
        raise Http404
    return job


class JobPriceBandView(PricingStaffView):
    def get_throttles(self):  # the throttle counts the AI request only; reading is free
        return super().get_throttles() if self.request.method == "POST" else []

    throttle_classes = [*api_settings.DEFAULT_THROTTLE_CLASSES, BuilderPricingThrottle]

    def get(self, request, pk):
        rows = [_band(b) for b in BuilderPriceBand.objects.filter(job=_job(pk)).exclude(rationale="")]
        return Response({"count": len(rows), "results": rows, "note": NOTE[0], "note_ar": NOTE[1]})

    def post(self, request, pk):
        band = builder_pricing.suggest_band(pk, request.user, request)
        return Response({**_band(band), "note": NOTE[0], "note_ar": NOTE[1]}, status=http.HTTP_201_CREATED)


class JobPriceBandDecideView(PricingStaffView):
    throttle_classes = [*api_settings.DEFAULT_THROTTLE_CLASSES, BuilderPriceDecideThrottle]

    def post(self, request, pk):
        row, created = builder_pricing.decide(pk, request.data, request.user, request)
        return Response(_band(row), status=http.HTTP_201_CREATED if created else http.HTTP_200_OK)


class JobCostsView(PricingStaffView):
    def get(self, request, pk):
        return Response(builder_costs.summary(_job(pk)))


class ProgramCostsView(PricingStaffView):
    """Builder AI cost summed over every job of one program."""

    def get(self, request, pk):
        if not Program.objects.filter(pk=pk).exists():
            raise Http404
        return Response(builder_costs.program_summary(pk))
