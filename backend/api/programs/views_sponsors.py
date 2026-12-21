"""P19-A9-T2 / A4-T6 staff API under /api/v1/programs/admin/.

sponsors/                       GET list, POST create        (contact details are PII: staff only)
sponsors/<id>/                  GET, PATCH
cohorts/<id>/seat-pools/        GET list, POST {sponsor, seats, allowed_email_domain}
seat-pools/<id>/assign/         POST {user_id}
seat-pools/<id>/release/        POST {user_id}               (idempotent)
seat-pools/<id>/transfer/       POST {to_cohort}

Order of answers: anonymous 401, non-staff 403, staff with PROGRAMS_SPONSORS_ENABLED off 404.
No payment is made or asked for. Every change writes one audit row.
"""
from django.http import Http404
from rest_framework import serializers, status as http
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView

from api.core.audit import record

from . import sponsors
from .flags import sponsors_enabled
from .models import Cohort, SeatAssignment, SeatPool, Sponsor


class StaffView(APIView):
    permission_classes = [IsAdminUser]

    def check_permissions(self, request):
        super().check_permissions(request)
        if not sponsors_enabled():
            raise Http404

    def handle_exception(self, exc):
        if isinstance(exc, sponsors.SeatError):
            return Response(
                {"code": exc.code, "detail": exc.detail, "detail_en": exc.detail, "detail_ar": exc.detail_ar},
                status=exc.status,
            )
        return super().handle_exception(exc)


class SponsorSerializer(serializers.ModelSerializer):
    # Staff API (IsAdminUser only): the stored logo_url is always returned, so a read-then-write
    # round trip keeps it. The public path (Sponsor.public_data) hides it until signed.
    logo_visible = serializers.SerializerMethodField()

    class Meta:
        model = Sponsor
        fields = [
            "id", "name", "name_ar", "logo_url", "logo_visible", "contact_name", "contact_email",
            "contact_phone", "agreement_status", "created_at", "updated_at",
        ]
        read_only_fields = ["id", "created_at", "updated_at", "logo_visible"]

    def get_logo_visible(self, instance):
        return instance.agreement_status == Sponsor.AGREEMENT_SIGNED


def pool_data(pool):
    return {
        "id": pool.pk, "sponsor": pool.sponsor_id, "cohort": pool.cohort_id, "seats": pool.seats,
        "seats_used": pool.seats_used, "seats_free": pool.seats - pool.seats_used,
        "allowed_email_domain": pool.allowed_email_domain,
    }


class SponsorListView(StaffView):
    def get(self, request):
        return Response({"results": SponsorSerializer(Sponsor.objects.all()[:500], many=True).data})

    def post(self, request):
        ser = SponsorSerializer(data=request.data)
        ser.is_valid(raise_exception=True)
        sponsor = ser.save()
        record(request.user, "sponsor_created", "Sponsor", object_id=sponsor.pk, request=request)
        return Response(SponsorSerializer(sponsor).data, status=http.HTTP_201_CREATED)


class SponsorDetailView(StaffView):
    def _get(self, pk):
        sponsor = Sponsor.objects.filter(pk=pk).first()
        if sponsor is None:
            raise Http404
        return sponsor

    def get(self, request, pk):
        return Response(SponsorSerializer(self._get(pk)).data)

    def patch(self, request, pk):
        sponsor = self._get(pk)
        ser = SponsorSerializer(sponsor, data=request.data, partial=True)
        ser.is_valid(raise_exception=True)
        ser.save()
        # The audit row names the fields, never the contact values.
        record(request.user, "sponsor_updated", "Sponsor", object_id=sponsor.pk,
               changes={"fields": sorted(ser.validated_data)}, request=request)
        return Response(ser.data)


class CohortSeatPoolsView(StaffView):
    def get(self, request, cohort_id):
        if not Cohort.objects.filter(pk=cohort_id).exists():
            raise Http404
        pools = SeatPool.objects.filter(cohort_id=cohort_id)
        return Response({"results": [pool_data(p) for p in pools]})

    def post(self, request, cohort_id):
        body = request.data if isinstance(request.data, dict) else {}
        sponsor_id = body.get("sponsor")
        if isinstance(sponsor_id, bool) or not isinstance(sponsor_id, int):
            raise sponsors.SeatError("invalid_field", "sponsor")
        domain = body.get("allowed_email_domain", "")
        if not isinstance(domain, str) or len(domain) > 100:
            raise sponsors.SeatError("invalid_field", "allowed_email_domain")
        pool = sponsors.create_pool(sponsor_id, cohort_id, body.get("seats"), domain, actor=request.user)
        record(request.user, "seat_pool_created", "SeatPool", object_id=pool.pk,
               changes={"cohort_id": cohort_id, "seats": pool.seats}, request=request)
        return Response(pool_data(pool), status=http.HTTP_201_CREATED)


def _user_id(request):
    body = request.data if isinstance(request.data, dict) else {}
    uid = body.get("user_id")
    if isinstance(uid, bool) or not isinstance(uid, int):
        raise sponsors.SeatError("invalid_field", "user_id")
    return uid


class SeatAssignView(StaffView):
    def post(self, request, pk):
        uid = _user_id(request)
        assignment, created = sponsors.assign(pk, uid)
        if created:
            record(request.user, "seat_assigned", "SeatPool", object_id=pk, changes={"user_id": uid}, request=request)
        pool = SeatPool.objects.get(pk=pk)
        return Response(
            {"assigned": True, "created": created, "pool": pool_data(pool)},
            status=http.HTTP_201_CREATED if created else http.HTTP_200_OK,
        )


class SeatReleaseView(StaffView):
    def post(self, request, pk):
        uid = _user_id(request)
        freed = sponsors.release(pk, uid)
        if freed:
            record(request.user, "seat_released", "SeatPool", object_id=pk, changes={"user_id": uid}, request=request)
        return Response({"released": freed, "pool": pool_data(SeatPool.objects.get(pk=pk))})


class SeatPoolTransferView(StaffView):
    def post(self, request, pk):
        body = request.data if isinstance(request.data, dict) else {}
        to = body.get("to_cohort")
        if isinstance(to, bool) or not isinstance(to, int):
            raise sponsors.SeatError("invalid_field", "to_cohort")
        pool = sponsors.transfer(pk, to)
        record(request.user, "seat_pool_transferred", "SeatPool", object_id=pk, changes={"to_cohort_id": to}, request=request)
        return Response(pool_data(pool))
