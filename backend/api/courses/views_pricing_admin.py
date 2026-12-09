"""
Admin pricing dashboard API  (mounted under /api/v1/pricing/admin/).

    GET   pricing/admin/courses/            every course + base price, validity, derived quotes (filter/sort/page)
    PATCH pricing/admin/courses/<id>/       change one course (approved price points only)
    POST  pricing/admin/bulk/               change many courses at once (atomic)
    GET   pricing/admin/summary/            distribution, per-category stats, invalid/outdated rows, rates health
    GET   pricing/admin/rates/              exchange-rate configuration + ladder preview in each currency
    PUT   pricing/admin/rates/<CODE>/       set a (manual) exchange rate

Security model
  * reads need a staff account;
  * price writes need the `payments.pricing_edit` permission (superusers pass);
  * rate writes need `payments.currency_manage`.
Enforcement is server-side: the frontend only mirrors these rules for UX.
EGP is never changed by a rate edit — rates only drive derived display prices.
"""

from __future__ import annotations

import logging
from decimal import Decimal, InvalidOperation

from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView

from api.core.audit import audit_client_ip
from api.core.models import AdminAuditLog
from api.payments.fx import CurrencyConversionService
from api.payments.fx import FxSyncError, sync_rates_from_provider
from api.payments.models import ExchangeRate, PricingSettings, PromoFieldOverride
from api.payments.money import BASE_CURRENCY
from api.payments.permissions import CanEditPricing, CanManageCurrency
from api.payments.pricing import (
    PricingError,
    approved_price_points,
    course_price_payload,
    course_pricing_warnings,
    evaluate_course_pricing,
    invalidate_price_caches,
    price_decimals,
    quote,
)
from .models import Course
from .pricing_ops import _UNSET, apply_course_pricing, audit_catalog
from .serializers_pricing import CoursePricingUpdateSerializer

logger = logging.getLogger(__name__)

DEFAULT_PAGE_SIZE = 100
MAX_PAGE_SIZE = 500
ORDERINGS = {
    "price": "price", "-price": "-price", "title": "title", "-title": "-title",
    "category": "category__name", "-category": "-category__name",
    "updated": "updated_at", "-updated": "-updated_at", "id": "id", "-id": "-id",
}


# ── row builder ──────────────────────────────────────────────────────────────

def course_row(course: Course) -> dict:
    """One dashboard row: base price, validity, issues and derived quotes."""
    issues = evaluate_course_pricing(course.pricing_type, course.price, course.currency)
    payload = course_price_payload(course)
    return {
        "id": course.pk,
        "slug": course.slug,
        "title": course.title,
        "category_id": course.category_id,
        "category_name": course.category.name if course.category_id else "",
        "status": course.status,
        "pricing_type": course.pricing_type,
        "price": str(course.price),
        "base_price_egp": payload["base_price_egp"],
        "currency": course.currency,
        "is_free": payload["is_free"],
        "is_valid": not issues,
        "issues": issues,
        "warnings": course_pricing_warnings(course.pricing_type, course.price),
        "price_quotes": payload["price_quotes"] if not issues else {},
        "enrollment_count": course.enrollment_count,
        "updated_at": course.updated_at,
    }


def _audit(user, action, model_name, obj_id, repr_, changes, request):
    try:
        ip = audit_client_ip(request)
        AdminAuditLog.objects.create(
            user=user, action=action, model_name=model_name, object_id=str(obj_id),
            object_repr=str(repr_)[:200], changes=changes, ip_address=ip or None,
        )
    except Exception as exc:  # pragma: no cover
        logger.error("Pricing audit write failed: %s", exc)


# ── courses ──────────────────────────────────────────────────────────────────

class AdminPricingCourseListView(APIView):
    permission_classes = [IsAdminUser]

    def get(self, request):
        p = request.query_params
        qs = Course.objects.select_related("category").all()

        if p.get("category"):
            try:
                cid = int(p["category"])
            except ValueError:
                return Response({"detail": "category must be an integer id."}, status=400)
            qs = qs.filter(Q(category_id=cid) | Q(category__parent_id=cid))
        if p.get("status"):
            qs = qs.filter(status=p["status"])
        if p.get("pricing_type"):
            qs = qs.filter(pricing_type=p["pricing_type"])
        if p.get("search"):
            qs = qs.filter(Q(title__icontains=p["search"]) | Q(slug__icontains=p["search"]))
        if p.get("price"):
            if p["price"] == "free":
                qs = qs.filter(Q(pricing_type="free") | Q(price=0))
            else:
                try:
                    qs = qs.filter(price=Decimal(p["price"]))
                except InvalidOperation:
                    return Response({"detail": "price must be a number or 'free'."}, status=400)
        try:
            if p.get("min_price"):
                qs = qs.filter(price__gte=Decimal(p["min_price"]))
            if p.get("max_price"):
                qs = qs.filter(price__lte=Decimal(p["max_price"]))
        except InvalidOperation:
            return Response({"detail": "min_price/max_price must be numbers."}, status=400)

        qs = qs.order_by(ORDERINGS.get(p.get("ordering", ""), "id"), "id")
        rows = [course_row(c) for c in qs]

        validity = p.get("validity")
        if validity == "valid":
            rows = [r for r in rows if r["is_valid"]]
        elif validity == "invalid":
            rows = [r for r in rows if not r["is_valid"]]

        try:
            page_size = max(1, min(int(p.get("page_size", DEFAULT_PAGE_SIZE)), MAX_PAGE_SIZE))
            page = max(1, int(p.get("page", 1)))
        except ValueError:
            return Response({"detail": "page and page_size must be integers."}, status=400)
        total = len(rows)
        start = (page - 1) * page_size
        return Response({
            "count": total,
            "page": page,
            "page_size": page_size,
            "approved_price_points": list(approved_price_points()),
            "results": rows[start:start + page_size],
        })


class AdminPricingCourseDetailView(APIView):
    permission_classes = [CanEditPricing]

    def patch(self, request, pk):
        if not Course.objects.filter(pk=pk).exists():
            return Response({"detail": "Course not found."}, status=status.HTTP_404_NOT_FOUND)
        serializer = CoursePricingUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        try:
            apply_course_pricing(
                [pk],
                price=data.get("price", _UNSET),
                pricing_type=data.get("pricing_type"),
                user=request.user, request=request, source="admin_dashboard",
                reason=str(request.data.get("reason") or "")[:255],
            )
        except PricingError as exc:
            return Response({"detail": exc.message, "code": exc.code}, status=status.HTTP_400_BAD_REQUEST)
        course = Course.objects.select_related("category").get(pk=pk)
        return Response(course_row(course))


class AdminPricingBulkView(APIView):
    permission_classes = [CanEditPricing]

    def post(self, request):
        ids = request.data.get("course_ids")
        if not isinstance(ids, list) or not ids:
            return Response({"detail": "course_ids must be a non-empty list."}, status=400)
        try:
            ids = [int(i) for i in ids]
        except (TypeError, ValueError):
            return Response({"detail": "course_ids must contain integers."}, status=400)

        serializer = CoursePricingUpdateSerializer(data={
            k: v for k, v in request.data.items() if k in ("price", "pricing_type")
        })
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        try:
            results = apply_course_pricing(
                ids,
                price=data.get("price", _UNSET),
                pricing_type=data.get("pricing_type"),
                user=request.user, request=request, source="admin_dashboard_bulk",
            )
        except PricingError as exc:
            return Response({"detail": exc.message, "code": exc.code}, status=status.HTTP_400_BAD_REQUEST)
        return Response({
            "success": True,
            "requested": len(ids),
            "updated_count": sum(1 for r in results if r["changed"]),
            "results": results,
        })


# ── summary ──────────────────────────────────────────────────────────────────

class AdminPricingSummaryView(APIView):
    permission_classes = [IsAdminUser]

    def get(self, request):
        report = audit_catalog()
        paid_valid = report["paid_valid"]
        distribution = [
            {
                "price": price, "count": count,
                "percent": round(count / paid_valid * 100, 1) if paid_valid else 0.0,
            }
            for price, count in report["distribution"].items()
        ]

        # Per-category aggregates over valid paid courses.
        cats: dict[int, dict] = {}
        for c in Course.objects.select_related("category"):
            issues = evaluate_course_pricing(c.pricing_type, c.price, c.currency)
            row = cats.setdefault(c.category_id, {
                "category_id": c.category_id, "category_name": c.category.name,
                "courses": 0, "paid": 0, "free": 0, "invalid": 0, "_prices": [],
            })
            row["courses"] += 1
            if issues:
                row["invalid"] += 1
            elif course_price_payload(c)["is_free"]:
                row["free"] += 1
            else:
                row["paid"] += 1
                row["_prices"].append(int(c.price))
        by_category = []
        for row in sorted(cats.values(), key=lambda r: r["category_name"]):
            prices = row.pop("_prices")
            row["min_price"] = min(prices) if prices else None
            row["max_price"] = max(prices) if prices else None
            row["avg_price"] = round(sum(prices) / len(prices), 1) if prices else None
            by_category.append(row)

        issue_counts: dict[str, int] = {}
        for bad in report["invalid"]:
            for i in bad["issues"]:
                issue_counts[i["code"]] = issue_counts.get(i["code"], 0) + 1

        all_prices = [p for p, n in report["distribution"].items() for _ in range(n)]
        return Response({
            "total": report["total"],
            "free": report["free"],
            "paid_valid": paid_valid,
            "invalid_count": report["invalid_count"],
            "invalid": report["invalid"],
            "invalid_by_issue": issue_counts,
            "approved_price_points": report["approved_price_points"],
            "distribution": distribution,
            "average_price": round(sum(all_prices) / len(all_prices), 1) if all_prices else None,
            "min_price": min(all_prices) if all_prices else None,
            "max_price": max(all_prices) if all_prices else None,
            "by_category": by_category,
            "rates": _rates_payload()["rates"],
        })


# ── exchange rates ───────────────────────────────────────────────────────────

def _rates_payload() -> dict:
    """Current rate configuration + a preview of the whole ladder in each currency."""
    from django.conf import settings as dj_settings

    rates = []
    for cur in CurrencyConversionService.display_currencies():
        if cur == BASE_CURRENCY:
            continue
        row = (ExchangeRate.objects.filter(quote_currency=cur, is_active=True)
               .order_by("-fetched_at").first())
        resolved = CurrencyConversionService.get_rate(cur)
        rates.append({
            "currency": cur,
            "rate": str(row.rate) if row else None,
            "source": row.source if row else None,
            "fetched_at": row.fetched_at if row else None,
            "note": row.note if row else "",
            "is_stale": row.is_stale() if row else None,
            "available": bool(resolved),
        })
    ladder = [{"price": p, "quotes": quote(p)} for p in approved_price_points()]
    ps = PricingSettings.load()
    return {
        "base_currency": BASE_CURRENCY,
        "provider": getattr(dj_settings, "FX_PROVIDER", "manual"),
        "stale_after_hours": getattr(dj_settings, "FX_RATE_STALE_HOURS", 48),
        "rates": rates,
        "ladder_preview": ladder,
        "usd_surcharge": f"{Decimal(str(ps.usd_surcharge)):.2f}",
        "usd_surcharge_updated_at": ps.updated_at,
        "enforce_price_points": ps.enforce_price_points,
        "promo_field_visible": ps.promo_field_visible,
        "promo_field_overrides": [
            {"item_type": o.item_type, "item_id": o.item_id, "visible": o.visible}
            for o in PromoFieldOverride.objects.order_by("item_type", "item_id")
        ],
        "rounding": "ceiling",
        "price_decimals": {c: price_decimals(c) for c in CurrencyConversionService.display_currencies()
                           if c != BASE_CURRENCY},
        "rate_sync_enabled": bool(getattr(dj_settings, "FX_RATES_SYNC_URL", "")),
        "rate_sync_source": getattr(dj_settings, "FX_RATES_SYNC_URL", ""),
    }


class AdminPricingRatesView(APIView):
    permission_classes = [IsAdminUser]

    def get(self, request):
        return Response(_rates_payload())


class AdminPricingRateUpdateView(APIView):
    permission_classes = [CanManageCurrency]

    def put(self, request, code):
        code = (code or "").upper()
        allowed = [c for c in CurrencyConversionService.display_currencies() if c != BASE_CURRENCY]
        if code == BASE_CURRENCY:
            return Response({"detail": "EGP is the base currency; it has no exchange rate."}, status=400)
        if code not in allowed:
            return Response({"detail": f"{code} is not an enabled display currency. Allowed: {', '.join(allowed)}."},
                            status=400)
        raw = request.data.get("rate")
        try:
            rate = Decimal(str(raw))
        except (InvalidOperation, ValueError, TypeError):
            return Response({"detail": "rate must be a number."}, status=400)
        if not rate.is_finite() or rate <= 0:
            return Response({"detail": "rate must be greater than 0."}, status=400)
        if rate.as_tuple().exponent < -8:
            return Response({"detail": "rate supports at most 8 decimal places."}, status=400)
        if rate >= Decimal("1000000"):
            return Response({"detail": "rate is implausibly large (1 EGP = rate × currency)."}, status=400)

        with transaction.atomic():
            previous = list(ExchangeRate.objects.filter(quote_currency=code, is_active=True))
            ExchangeRate.objects.filter(pk__in=[r.pk for r in previous]).update(is_active=False)
            new = ExchangeRate.objects.create(
                quote_currency=code, rate=rate, source="manual",
                fetched_at=timezone.now(), is_active=True,
                note=str(request.data.get("note", ""))[:255],
            )
            _audit(request.user, "update", "ExchangeRate", new.pk, f"1 EGP = {rate} {code}",
                   {"before": str(previous[0].rate) if previous else None, "after": str(rate), "currency": code},
                   request)
        invalidate_price_caches()  # (the post_save signal also does this; explicit for clarity)
        return Response(_rates_payload())


# ── fixed USD surcharge (single setting) ─────────────────────────────────────

MAX_USD_SURCHARGE = Decimal("1000")


class AdminPricingSettingsView(APIView):
    """GET/PUT the fixed USD surcharge added to every converted course price."""

    def get_permissions(self):
        return [IsAdminUser()] if self.request.method == "GET" else [CanEditPricing()]

    def get(self, request):
        return Response(_rates_payload())

    SWITCHES = ("enforce_price_points", "promo_field_visible")

    def put(self, request):
        """Body may carry any of: usd_surcharge, enforce_price_points, promo_field_visible."""
        data = request.data
        has_surcharge = "usd_surcharge" in data
        switches = {k: data[k] for k in self.SWITCHES if k in data}
        if not has_surcharge and not switches:
            return Response({"detail": "usd_surcharge must be a number."}, status=400)
        for k, v in switches.items():
            if not isinstance(v, bool):
                return Response({"detail": f"{k} must be true or false."}, status=400)

        value = None
        if has_surcharge:
            try:
                value = Decimal(str(data.get("usd_surcharge")).strip())
            except (InvalidOperation, ValueError, TypeError):
                return Response({"detail": "usd_surcharge must be a number."}, status=400)
            if not value.is_finite() or value < 0:
                return Response({"detail": "usd_surcharge cannot be negative."}, status=400)
            if value > MAX_USD_SURCHARGE:
                return Response({"detail": f"usd_surcharge cannot exceed {MAX_USD_SURCHARGE} USD."}, status=400)
            if value.as_tuple().exponent < -2:
                return Response({"detail": "usd_surcharge supports at most 2 decimal places."}, status=400)

        with transaction.atomic():
            ps = PricingSettings.load()
            if value is not None:
                before = ps.usd_surcharge
                ps.usd_surcharge = value
                _audit(request.user, "update", "PricingSettings", ps.pk, f"USD surcharge {value:.2f}",
                       {"field": "usd_surcharge", "before": f"{Decimal(before):.2f}", "after": f"{value:.2f}"},
                       request)
            for k, v in switches.items():
                _audit(request.user, "update", "PricingSettings", ps.pk, f"{k} {v}",
                       {"field": k, "before": getattr(ps, k), "after": v}, request)
                setattr(ps, k, v)
            ps.updated_by = request.user
            ps.save()  # post_save signal clears every price cache
        invalidate_price_caches()
        return Response(_rates_payload())


ITEM_TYPES = ("course", "bundle", "package")


class AdminPromoFieldOverrideView(APIView):
    """
    PUT {item_type, item_id, visible: true|false|null}: show/hide the checkout promo
    field for ONE item. null removes the override (the item follows the global switch).
    """

    permission_classes = [CanEditPricing]

    def put(self, request):
        from api.payments.models import PromoFieldOverride

        item_type = request.data.get("item_type")
        visible = request.data.get("visible")
        try:
            item_id = int(request.data.get("item_id"))
        except (TypeError, ValueError):
            return Response({"detail": "item_id must be an integer."}, status=400)
        if item_type not in ITEM_TYPES:
            return Response({"detail": "item_type must be course, bundle or package."}, status=400)
        if visible is not None and not isinstance(visible, bool):
            return Response({"detail": "visible must be true, false or null."}, status=400)
        with transaction.atomic():
            existing = PromoFieldOverride.objects.filter(item_type=item_type, item_id=item_id).first()
            before = None if existing is None else existing.visible
            if visible is None:
                if existing:
                    existing.delete()
            else:
                PromoFieldOverride.objects.update_or_create(
                    item_type=item_type, item_id=item_id,
                    defaults={"visible": visible, "updated_by": request.user},
                )
            _audit(request.user, "update", "PromoFieldOverride", f"{item_type}:{item_id}",
                   f"promo field {item_type} {item_id}", {"before": before, "after": visible}, request)
        return Response(_rates_payload())


class AdminPriceChangeListView(APIView):
    """GET price change history (newest first). Filters: item_type, item_id, limit (max 200)."""

    permission_classes = [IsAdminUser]

    def get(self, request):
        from api.payments.models import PriceChange

        p = request.query_params
        qs = PriceChange.objects.select_related("actor")
        if p.get("item_type"):
            qs = qs.filter(item_type=p["item_type"])
        if p.get("item_id"):
            try:
                qs = qs.filter(item_id=int(p["item_id"]))
            except ValueError:
                return Response({"detail": "item_id must be an integer."}, status=400)
        try:
            limit = max(1, min(int(p.get("limit", 50)), 200))
        except ValueError:
            return Response({"detail": "limit must be an integer."}, status=400)
        return Response({"results": [
            {
                "id": c.pk, "item_type": c.item_type, "item_id": c.item_id, "item_label": c.item_label,
                "old_price": None if c.old_price is None else str(c.old_price),
                "new_price": None if c.new_price is None else str(c.new_price),
                "actor": c.actor.email if c.actor_id else None,
                "reason": c.reason, "at": c.at,
            }
            for c in qs[:limit]
        ]})


class AdminPricingRateSyncView(APIView):
    """POST: pull current rates from the live source now (same as the cron command)."""

    permission_classes = [CanManageCurrency]

    def post(self, request):
        try:
            summary = sync_rates_from_provider()
        except FxSyncError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_502_BAD_GATEWAY)
        _audit(request.user, "update", "ExchangeRate", "sync", "Live rate sync",
               {"updated": summary["updated"], "missing": summary["missing"]}, request)
        payload = _rates_payload()
        payload["sync"] = summary
        return Response(payload)
