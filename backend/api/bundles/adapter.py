"""
BundleAdapter (P07 T9, ADR-P07-003): one read shape over both bundle systems.

Read-only. It never saves, never creates an order and applies NO discount:
the price is the stored price. The promo engine applies a discount once, later.

Systems:
- courses.CourseBundle (source "course_bundle"), curated rows only (user is null).
- bundles.Bundle (source "bundle").

Ids overlap between the two tables, so a bundle is addressed by (source, id).
"""

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
from typing import List, Optional, Tuple

SOURCE_COURSE_BUNDLE = "course_bundle"
SOURCE_BUNDLE = "bundle"
SOURCES = (SOURCE_COURSE_BUNDLE, SOURCE_BUNDLE)

# shortcut: every supported currency (EGP, USD) has 2 decimals; add a per-currency
# exponent here before supporting a 0 or 3 decimal currency.
MINOR_PER_UNIT = Decimal(100)


@dataclass(frozen=True)
class BundleView:
    id: int
    source: str
    title: str
    title_ar: str
    courses: Tuple[int, ...]
    extra_items: Tuple[Tuple[str, int], ...]  # ("simulation" | "career_journey", id)
    price_minor: int
    currency: str
    is_purchasable: bool


def to_minor_units(price) -> int:
    """Decimal price to integer minor units, half up. None or negative gives 0."""
    if price is None:
        return 0
    value = Decimal(str(price))
    if value <= 0:
        return 0
    return int((value * MINOR_PER_UNIT).quantize(Decimal(1), rounding=ROUND_HALF_UP))


def _build(source, obj, title, title_ar, extra, active) -> BundleView:
    # Uses prefetched .all(), so no query per bundle.
    courses = list(obj.courses.all())
    purchasable = (
        bool(active)
        and (len(courses) + len(extra)) > 0
        and all(c.status == "published" for c in courses)
    )
    return BundleView(
        id=obj.pk,
        source=source,
        title=title,
        title_ar=title_ar or title,
        courses=tuple(sorted(c.pk for c in courses)),
        extra_items=tuple(extra),
        price_minor=to_minor_units(obj.price),
        currency=obj.currency,
        is_purchasable=purchasable,
    )


def _from_course_bundle(cb) -> BundleView:
    return _build(
        SOURCE_COURSE_BUNDLE, cb, cb.title, cb.title_ar, [],
        cb.is_active and cb.is_official,
    )


def _from_bundle(b) -> BundleView:
    extra = sorted(("simulation", s.pk) for s in b.simulations.all())
    extra += sorted(("career_journey", j.pk) for j in b.career_journeys.all())
    # A subscription-only bundle cannot be bought as a one-time order.
    return _build(
        SOURCE_BUNDLE, b, b.name, b.name_ar, extra,
        b.is_active and b.pricing_type != "subscription",
    )


def _course_bundles():
    from api.courses.models import CourseBundle

    return CourseBundle.objects.filter(user__isnull=True).prefetch_related("courses").order_by("id")


def _bundles():
    from api.bundles.models import Bundle

    return Bundle.objects.prefetch_related("courses", "simulations", "career_journeys").order_by("id")


def list_bundles(source: Optional[str] = None) -> List[BundleView]:
    """All bundles in one shape, or one system if source is given. 6 queries at most."""
    if source is not None and source not in SOURCES:
        raise ValueError(f"unknown source: {source!r}")
    out: List[BundleView] = []
    if source in (None, SOURCE_COURSE_BUNDLE):
        out += [_from_course_bundle(cb) for cb in _course_bundles()]
    if source in (None, SOURCE_BUNDLE):
        out += [_from_bundle(b) for b in _bundles()]
    return out


def get_bundle(source: str, bundle_id: int) -> Optional[BundleView]:
    """One bundle, or None when it does not exist (or is a personal CourseBundle)."""
    if source not in SOURCES:
        raise ValueError(f"unknown source: {source!r}")
    qs = _course_bundles() if source == SOURCE_COURSE_BUNDLE else _bundles()
    obj = qs.filter(pk=bundle_id).first()
    if obj is None:
        return None
    return _from_course_bundle(obj) if source == SOURCE_COURSE_BUNDLE else _from_bundle(obj)
