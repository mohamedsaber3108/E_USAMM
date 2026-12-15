"""
D5 staff API for partner attribution. 404 while PARTNER_ATTRIBUTION_ENABLED is off.
Reads need payments.payment_view; writes need payments.pricing_edit (same as promo admin).
Every write is audited in the same transaction. Payments are never called from here.
"""
from django.core.exceptions import ValidationError
from django.core.validators import validate_slug
from django.db import IntegrityError, transaction
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from api.core import audit

from . import promo_attribution as pa
from .models import PartnerPromoLink, PromoCode, PromoPartner
from .permissions import CanEditPricing, CanViewPayments


def _off():
    return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)


def _bad(message):
    return Response({"detail": message}, status=status.HTTP_400_BAD_REQUEST)


def _row(p):
    return {"id": p.pk, "name": p.name, "slug": p.slug, "is_active": p.is_active, "notes": p.notes}


class _Base(APIView):
    def get_permissions(self):
        cls = CanViewPayments if self.request.method == "GET" else CanEditPricing
        return [cls()]


class PartnerListView(_Base):
    """GET partners. POST creates one (name, slug, optional notes)."""

    def get(self, request):
        if not pa.enabled():
            return _off()
        return Response({"results": [_row(p) for p in PromoPartner.objects.all()[:200]]})

    def post(self, request):
        if not pa.enabled():
            return _off()
        d = request.data
        if not isinstance(d, dict):
            return _bad("Send a JSON object.")
        name, slug = d.get("name"), d.get("slug")
        notes = d.get("notes") or ""
        if not isinstance(name, str) or not name.strip() or len(name) > 120:
            return _bad("name is required (at most 120 characters).")
        if not isinstance(slug, str) or not slug.strip() or len(slug) > 60:
            return _bad("slug is required (at most 60 characters).")
        try:
            validate_slug(slug.strip())
        except ValidationError:
            return _bad("slug may only have letters, numbers, hyphens and underscores.")
        if not isinstance(notes, str) or len(notes) > 255:
            return _bad("notes must be text of at most 255 characters.")
        try:
            with transaction.atomic():
                p = PromoPartner.objects.create(name=name.strip(), slug=slug.strip().lower(), notes=notes)
                audit.record(
                    request.user, "promo_partner_create", "PromoPartner", object_id=str(p.pk),
                    object_repr=p.name, changes={"name": p.name, "slug": p.slug}, request=request,
                )
        except IntegrityError:
            return _bad("That slug already exists.")
        return Response(_row(p), status=status.HTTP_201_CREATED)


class PartnerLinkView(_Base):
    """POST {promo_id}: credit a promo code to this partner."""

    def post(self, request, pk):
        if not pa.enabled():
            return _off()
        if not isinstance(request.data, dict):
            return _bad("Send a JSON object.")
        promo_id = request.data.get("promo_id")
        if isinstance(promo_id, bool) or not isinstance(promo_id, int):
            return _bad("promo_id must be a whole number.")
        partner = PromoPartner.objects.filter(pk=pk).first()
        promo = PromoCode.objects.filter(pk=promo_id).first()
        if partner is None or promo is None:
            return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)
        try:
            with transaction.atomic():
                if PartnerPromoLink.objects.filter(promo=promo).exists():
                    return _bad("That code already has a partner.")
                PartnerPromoLink.objects.create(partner=partner, promo=promo)
                audit.record(
                    request.user, "promo_partner_link", "PromoPartner", object_id=str(partner.pk),
                    object_repr=partner.name, changes={"promo_id": promo.pk, "code": promo.code}, request=request,
                )
        except IntegrityError:  # two requests linked the same code at once
            return Response({"detail": "That code already has a partner."}, status=status.HTTP_409_CONFLICT)
        return Response({"partner_id": partner.pk, "promo_id": promo.pk}, status=status.HTTP_201_CREATED)


class PartnerReportView(_Base):
    """GET attributed orders and revenue per partner and currency. ?partner=<id> narrows it."""

    def get(self, request):
        if not pa.enabled():
            return _off()
        raw = request.query_params.get("partner")
        pid = None
        if raw not in (None, ""):
            if not raw.isdigit() or len(raw) > 9:
                return _bad("partner must be a whole number.")
            pid = int(raw)
        return Response({"results": pa.partner_report(pid)})
