"""P13C T3: read side of package prices for the public pricing page.

Read only. Prices are whole minor units (piastres). No price is invented here.
"""

from django.utils import timezone

from .models import Package, PackagePrice

PUBLIC_FLAG = "pricing.packages_public"


def current_price(package_code, interval, at=None):
    """The price row in force for the active version of a package at time `at`.

    A row counts when valid_from <= at (equal counts). The newest valid_from wins.
    Returns None when the package has no active version or no row is in force yet.
    """
    at = at or timezone.now()
    package = (
        Package.objects.filter(code=package_code, status="active").order_by("-version").first()
    )
    if package is None:
        return None
    return (
        PackagePrice.objects.filter(package=package, interval=interval, valid_from__lte=at)
        .order_by("-valid_from")
        .first()
    )


def _price_payload(row):
    return {
        "amount_minor": row.amount_minor,
        "student_amount_minor": row.student_amount_minor,
        "currency": "EGP",
        "valid_from": row.valid_from.isoformat(),
    }


def public_packages(at=None):
    """List of active packages, newest active version per code, with public features and prices in force."""
    at = at or timezone.now()
    newest = {}
    queryset = (
        Package.objects.filter(status="active")
        .prefetch_related("features__feature", "prices")
        .order_by("code", "-version")
    )
    for pkg in queryset:
        newest.setdefault(pkg.code, pkg)
    out = []
    for pkg in newest.values():
        features = [
            {
                "key": pf.feature.key,
                "name": pf.feature.name,
                "name_ar": pf.feature.name_ar,
                "description": pf.feature.description,
                "description_ar": pf.feature.description_ar,
                "value_type": pf.feature.value_type,
                "period": pf.feature.period,
                "value": pf.value,
            }
            for pf in pkg.features.all()
            if pf.feature.is_public and pf.feature.is_active
        ]
        features.sort(key=lambda f: f["key"])
        prices = {}
        for row in pkg.prices.all():  # prefetched; newest valid_from first per interval
            if row.valid_from > at:
                continue
            best = prices.get(row.interval)
            if best is None or row.valid_from > best.valid_from:
                prices[row.interval] = row
        out.append(
            {
                "code": pkg.code,
                "version": pkg.version,
                "name": pkg.name,
                "name_ar": pkg.name_ar,
                "description": pkg.description,
                "description_ar": pkg.description_ar,
                "kind": pkg.kind,
                "badge": pkg.badge,
                "sort_order": pkg.sort_order,
                "features": features,
                "prices": {k: _price_payload(v) for k, v in sorted(prices.items())},
            }
        )
    out.sort(key=lambda p: (p["sort_order"], p["code"]))
    return out
