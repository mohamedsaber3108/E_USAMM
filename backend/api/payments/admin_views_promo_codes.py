"""
Staff API for single promo codes (P24-A4-T2, T3): hidden, soft delete, duplicate,
disable, scope, first-purchase-only. Same flag (PROMO_BATCH_TOOLS_ENABLED, default
off) and same permission (CanEditPricing, FINANCE tier) as the batch tools.
Payments are never called from here. Every write is audited in the same transaction.
"""
from decimal import Decimal

from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from api.core import audit

from . import promo_batch
from .admin_views_promo import _dt, _int, _off
from api.bundles.models import BundlePromotion

from .models import PromoCode, PromoRedemption
from .permissions import CanEditPricing

_EDITABLE = (
    "hidden", "discount_type", "discount_value", "min_order_amount", "max_uses",
    "per_user_limit", "starts_at", "expires_at", "scope_item_type", "scope_item_ids",
    "first_purchase_only",
)
_MONEY_FIELDS = ("discount_type", "discount_value")  # frozen once a code has been used
_SCOPE_IDS_MAX = 200
_NEW_BASE = {
    "discount_type": "", "discount_value": None, "starts_at": None, "expires_at": None,
    "scope_item_type": "", "scope_item_ids": [], "hidden": False, "first_purchase_only": False,
    "min_order_amount": Decimal("0"), "max_uses": 1, "per_user_limit": 1,
}


def _bool(value, name):
    if not isinstance(value, bool):
        raise promo_batch.BatchError(f"{name} must be true or false.")
    return value


def _limit(value, name, allow_none=False):
    if value is None and allow_none:
        return None
    if isinstance(value, bool) or not isinstance(value, int) or not (1 <= value <= promo_batch.INT_MAX):
        raise promo_batch.BatchError(f"{name} must be a whole number from 1 to {promo_batch.INT_MAX}.")
    return value


def _scope_ids(value):
    if not isinstance(value, list) or len(value) > _SCOPE_IDS_MAX:
        raise promo_batch.BatchError(f"scope_item_ids must be a list of at most {_SCOPE_IDS_MAX} ids.")
    ids = []
    for v in value:
        if isinstance(v, bool) or not isinstance(v, int) or v < 1 or v > promo_batch.INT_MAX:
            raise promo_batch.BatchError("scope_item_ids must hold positive whole numbers.")
        if v not in ids:
            ids.append(v)
    return ids


def _clean_fields(d, base):
    """Validate the keys present in `d` over `base` (current values). Returns the changed values."""
    out = {}
    for key in _EDITABLE:
        if key not in d:
            continue
        v = d[key]
        if key in ("hidden", "first_purchase_only"):
            out[key] = _bool(v, key)
        elif key == "max_uses":
            out[key] = _limit(v, key, allow_none=True)
        elif key == "per_user_limit":
            out[key] = _limit(v, key)
        elif key == "min_order_amount":
            out[key] = promo_batch._min_order(v)
        elif key in ("starts_at", "expires_at"):
            out[key] = _dt(v)
        elif key == "scope_item_type":
            if v not in ("", "course", "bundle", "bundle_v2"):
                raise promo_batch.BatchError("scope_item_type must be empty, course, bundle or bundle_v2.")
            out[key] = v
        elif key == "scope_item_ids":
            out[key] = _scope_ids(v)
    if "discount_type" in d or "discount_value" in d:
        dtype = d.get("discount_type", base["discount_type"])
        out["discount_type"] = dtype
        out["discount_value"] = promo_batch._check_discount(dtype, d.get("discount_value", base["discount_value"]))
    new = {**base, **out}
    try:
        if new["starts_at"] and new["expires_at"] and new["expires_at"] <= new["starts_at"]:
            raise promo_batch.BatchError("expires_at must be after starts_at.")
    except TypeError:
        raise promo_batch.BatchError("starts_at and expires_at must both have a time zone, or both none.")
    if bool(new["scope_item_ids"]) != bool(new["scope_item_type"]):
        raise promo_batch.BatchError("Set scope_item_type and scope_item_ids together, or leave both empty.")
    return out


def _row(p):
    return {
        "id": p.pk, "code": p.code, "discount_type": p.discount_type,
        "discount_value": str(p.discount_value), "currency": p.currency,
        "min_order_amount": str(p.min_order_amount), "max_uses": p.max_uses,
        "uses_count": p.uses_count, "per_user_limit": p.per_user_limit,
        "starts_at": p.starts_at.isoformat() if p.starts_at else None,
        "expires_at": p.expires_at.isoformat() if p.expires_at else None,
        "is_active": p.is_active, "hidden": p.hidden,
        "deleted_at": p.deleted_at.isoformat() if p.deleted_at else None,
        "scope_item_type": p.scope_item_type, "scope_item_ids": list(p.scope_item_ids or []),
        "first_purchase_only": p.first_purchase_only,
    }


def _base(p):
    return {k: getattr(p, k) for k in _NEW_BASE}


def _jsonable(values):
    return {
        k: (v.isoformat() if hasattr(v, "isoformat") else str(v) if isinstance(v, Decimal) else v)
        for k, v in values.items()
    }


def _bad(message):
    return Response({"detail": str(message)}, status=status.HTTP_400_BAD_REQUEST)


def _check_code_free(code):
    """The text may not equal any v2 code or any old BundlePromotion code (case-insensitive)."""
    if PromoCode.objects.filter(code__iexact=code).exists():
        raise promo_batch.BatchError("That code already exists.")
    if BundlePromotion.objects.filter(code__iexact=code).exists():
        raise promo_batch.BatchError("That code is already used by an older promotion.")


def _code_from(d):
    code = d.get("code")
    if not isinstance(code, str):
        raise promo_batch.BatchError("code is required.")
    code = promo_batch._clean_prefix(code)  # letters, digits, dashes, at most 20; upper-cased
    if not code:
        raise promo_batch.BatchError("code is required.")
    return code


class PromoCodeListView(APIView):
    """GET list (hidden and deleted codes left out unless asked). POST creates one code."""

    permission_classes = [CanEditPricing]

    def get(self, request):
        if not promo_batch.enabled():
            return _off()
        p = request.query_params
        qs = PromoCode.objects.all()
        if p.get("include_hidden") != "1":
            qs = qs.filter(hidden=False)
        if p.get("include_deleted") != "1":
            qs = qs.filter(deleted_at__isnull=True)
        q = (p.get("q") or "").strip()[:50]
        if q:
            qs = qs.filter(code__icontains=q)
        try:
            limit = min(max(_int(p.get("limit"), 100), 1), 200)
        except promo_batch.BatchError as exc:
            return _bad(exc)
        return Response({"results": [_row(c) for c in qs.order_by("-id")[:limit]]})

    def post(self, request):
        if not promo_batch.enabled():
            return _off()
        d = request.data
        try:
            code = _code_from(d)
            if (d.get("currency") or "EGP") != "EGP":
                raise promo_batch.BatchError("Only EGP codes are supported.")
            if "discount_type" not in d or "discount_value" not in d:
                raise promo_batch.BatchError("discount_type and discount_value are required.")
            values = {**_NEW_BASE, **_clean_fields(d, _NEW_BASE)}
            with transaction.atomic():
                _check_code_free(code)
                promo = PromoCode.objects.create(code=code, **values)
                audit.record(
                    request.user, "promo_code_create", "PromoCode", object_id=str(promo.pk),
                    object_repr=promo.code, changes=_jsonable(values), request=request,
                )
        except promo_batch.BatchError as exc:
            return _bad(exc)
        except IntegrityError:
            return _bad("That code already exists.")
        return Response(_row(promo), status=status.HTTP_201_CREATED)


def _toggle(request, pk, action):
    """disable / enable / delete (soft) / restore. Audited; none touches uses_count."""
    with transaction.atomic():
        promo = PromoCode.objects.select_for_update().filter(pk=pk).first()
        if promo is None:
            return _off()
        before = {"is_active": promo.is_active, "deleted_at": promo.deleted_at}
        if action == "disable":
            promo.is_active = False
        elif action == "enable":
            if promo.deleted_at is not None:
                return _bad("Restore the code first.")
            promo.is_active = True
        elif action == "delete":
            promo.is_active = False
            promo.deleted_at = promo.deleted_at or timezone.now()
        elif action == "restore":
            promo.deleted_at = None  # stays disabled until staff enable it
        promo.save()
        after = {"is_active": promo.is_active, "deleted_at": promo.deleted_at}
        audit.record(
            request.user, f"promo_code_{action}", "PromoCode", object_id=str(promo.pk),
            object_repr=promo.code,
            changes={"before": _jsonable(before), "after": _jsonable(after)}, request=request,
        )
    return Response(_row(promo))


class PromoCodeDetailView(APIView):
    """GET one, PATCH edit, DELETE soft-delete (the row stays)."""

    permission_classes = [CanEditPricing]

    def get(self, request, pk):
        if not promo_batch.enabled():
            return _off()
        promo = PromoCode.objects.filter(pk=pk).first()
        return _off() if promo is None else Response(_row(promo))

    def patch(self, request, pk):
        if not promo_batch.enabled():
            return _off()
        try:
            with transaction.atomic():
                promo = PromoCode.objects.select_for_update().filter(pk=pk).first()
                if promo is None:
                    return _off()
                if promo.deleted_at is not None:
                    raise promo_batch.BatchError("Restore the code before editing it.")
                changes = _clean_fields(request.data, _base(promo))
                used = promo.uses_count > 0 or PromoRedemption.objects.filter(promo=promo).exists()
                if used and any(k in changes and changes[k] != getattr(promo, k) for k in _MONEY_FIELDS):
                    raise promo_batch.BatchError("This code was used. Make a new code for a new discount.")
                if changes.get("max_uses") is not None and changes["max_uses"] < promo.uses_count:
                    raise promo_batch.BatchError("max_uses cannot be below the uses already counted.")
                before = {k: getattr(promo, k) for k in changes}
                for k, v in changes.items():
                    setattr(promo, k, v)
                promo.save()
                audit.record(
                    request.user, "promo_code_update", "PromoCode", object_id=str(promo.pk),
                    object_repr=promo.code,
                    changes={"before": _jsonable(before), "after": _jsonable(changes)}, request=request,
                )
        except promo_batch.BatchError as exc:
            return _bad(exc)
        return Response(_row(promo))

    def delete(self, request, pk):
        if not promo_batch.enabled():
            return _off()
        return _toggle(request, pk, "delete")


class PromoCodeActionView(APIView):
    """POST /payments/admin/promo/codes/<id>/<disable|enable|restore|duplicate>/"""

    permission_classes = [CanEditPricing]

    def post(self, request, pk, action):
        if not promo_batch.enabled():
            return _off()
        if action in ("disable", "enable", "restore"):
            return _toggle(request, pk, action)
        if action != "duplicate":
            return _off()
        try:
            code = _code_from(request.data)
            with transaction.atomic():
                src = PromoCode.objects.filter(pk=pk).first()
                if src is None:
                    return _off()
                _check_code_free(code)
                # Settings may be changed in the same call (the edit screen sends them).
                values = {**_base(src), **_clean_fields(request.data, _base(src))}
                # A copy starts disabled; staff turn it on after a look.
                copy = PromoCode.objects.create(
                    code=code, currency=src.currency, is_active=False, **values
                )
                audit.record(
                    request.user, "promo_code_duplicate", "PromoCode", object_id=str(copy.pk),
                    object_repr=copy.code, changes={"from": src.code, "from_id": src.pk}, request=request,
                )
        except promo_batch.BatchError as exc:
            return _bad(exc)
        except IntegrityError:
            return _bad("That code already exists.")
        return Response(_row(copy), status=status.HTTP_201_CREATED)
