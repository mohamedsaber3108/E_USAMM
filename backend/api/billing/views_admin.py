"""P13C T8: admin read API for features, packages, versions and version compare.

Read only. Every view needs the catalogue code pricing.view (staff only, role-only code).
Lists are not paginated: the catalogue is small (tens of rows). Upgrade to the project
paginator if it grows past a few hundred.
"""

from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from api.core.permission_classes import HasPermission

from .models import FeatureDefinition, Package
from .serializers import FeatureSerializer, PackageVersionSerializer

CanViewPricing = HasPermission.for_code("pricing.view")


def _versions_qs(code):
    return Package.objects.filter(code=code).prefetch_related("features__feature", "prices").order_by("-version")


class PricingReadView(APIView):
    permission_classes = [CanViewPricing]


class AdminFeatureListView(PricingReadView):
    def get(self, request):
        return Response(FeatureSerializer(FeatureDefinition.objects.all(), many=True).data)


class AdminPackageListView(PricingReadView):
    """One row per package code, newest display fields first. One query."""

    def get(self, request):
        rows = {}
        for p in Package.objects.order_by("code", "-version"):
            row = rows.get(p.code)
            if row is None:
                row = rows[p.code] = {
                    "code": p.code,
                    "name": p.name,
                    "name_ar": p.name_ar,
                    "kind": p.kind,
                    "badge": p.badge,
                    "sort_order": p.sort_order,
                    "latest_version": p.version,
                    "latest_status": p.status,
                    "active_version": None,
                    "versions": 0,
                }
            row["versions"] += 1
            if p.status == "active" and row["active_version"] is None:
                row["active_version"] = p.version
        return Response(sorted(rows.values(), key=lambda r: (r["sort_order"], r["code"])))


class AdminPackageVersionsView(PricingReadView):
    def get(self, request, code):
        versions = list(_versions_qs(code))
        if not versions:
            raise NotFound("Package not found.")
        return Response(PackageVersionSerializer(versions, many=True).data)


def _version_number(request, name):
    raw = request.query_params.get(name)
    try:
        value = int(raw)
    except (TypeError, ValueError):
        raise ValidationError({name: "A whole version number is required."})
    if value < 1:
        raise ValidationError({name: "A whole version number is required."})
    return value


def diff_versions(a, b):
    """Feature and price diff from version a to version b (both serialized dicts)."""
    fa = {f["key"]: f["value"] for f in a["features"]}
    fb = {f["key"]: f["value"] for f in b["features"]}
    features = {
        "added": [{"key": k, "value": fb[k]} for k in sorted(fb.keys() - fa.keys())],
        "removed": [{"key": k, "value": fa[k]} for k in sorted(fa.keys() - fb.keys())],
        "changed": [
            {"key": k, "from": fa[k], "to": fb[k]} for k in sorted(fa.keys() & fb.keys()) if fa[k] != fb[k]
        ],
    }

    def price_map(version):
        return {
            (p["interval"], str(p["valid_from"])): {
                "interval": p["interval"],
                "valid_from": p["valid_from"],
                "amount_minor": p["amount_minor"],
                "student_amount_minor": p["student_amount_minor"],
            }
            for p in version["prices"]
        }

    pa, pb = price_map(a), price_map(b)
    prices = {
        "added": [pb[k] for k in sorted(pb.keys() - pa.keys())],
        "removed": [pa[k] for k in sorted(pa.keys() - pb.keys())],
        "changed": [
            {"interval": pa[k]["interval"], "valid_from": pa[k]["valid_from"],
             "from": {"amount_minor": pa[k]["amount_minor"], "student_amount_minor": pa[k]["student_amount_minor"]},
             "to": {"amount_minor": pb[k]["amount_minor"], "student_amount_minor": pb[k]["student_amount_minor"]}}
            for k in sorted(pa.keys() & pb.keys())
            if (pa[k]["amount_minor"], pa[k]["student_amount_minor"]) != (pb[k]["amount_minor"], pb[k]["student_amount_minor"])
        ],
    }
    return {"features": features, "prices": prices}


class AdminPackageCompareView(PricingReadView):
    def get(self, request, code):
        va, vb = _version_number(request, "a"), _version_number(request, "b")
        found = {p.version: p for p in _versions_qs(code).filter(version__in={va, vb})}
        if va not in found or vb not in found:
            raise NotFound("Version not found.")
        a = PackageVersionSerializer(found[va]).data
        b = PackageVersionSerializer(found[vb]).data
        return Response({"code": code, "a": va, "b": vb, **diff_versions(a, b)})
