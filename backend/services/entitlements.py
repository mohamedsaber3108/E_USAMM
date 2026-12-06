"""P13B slice 1 T3: read-only entitlement resolver.

Nothing in the app calls this yet (ADR-P13B-003, flag entitlements.enforce).
Deny by default: an unknown key, an anonymous user, a malformed stored value
or any internal error means "not entitled". No cache, no writes.

Resolution order (ADR-P13B-002), first source that has a valid value wins,
except packages, which are combined by the feature's combine rule:
  1. EntitlementOverride for the user (newest valid row)
  2. segment override: stored, ignored until segments exist
  3. UserPackage grants (active or grace, inside their window)
  4. legacy payments.Subscription mapped through Package.legacy_plan
  5. one-time grants: course access only, see can_access_course
  6. org seat: empty slot
  7. FeatureDefinition.default_value

Value rules: bool is True or False. int is a whole number >= 0, and -1
means unlimited (value() returns math.inf, remaining() returns None). enum is a non-empty string.
"""

import logging
import math
from dataclasses import dataclass, field

from django.db.models import Q
from django.utils import timezone

logger = logging.getLogger(__name__)

UNLIMITED = math.inf

# Feature key that lets a package unlock subscription courses.
# shortcut: the key is a constant here, the T2 registry seed must create it, upgrade when T2 lands.
COURSE_PACKAGE_FEATURE = "courses.subscription_access"


def _clean(value_type, value):
    """Return (ok, value). A malformed stored value is not ok and is ignored."""
    if value_type == "bool":
        return (True, value) if isinstance(value, bool) else (False, None)
    if value_type == "int":
        if isinstance(value, int) and not isinstance(value, bool) and value == -1:
            return True, UNLIMITED
        if isinstance(value, int) and not isinstance(value, bool) and value >= 0:
            return True, value
        return False, None
    if value_type == "enum":
        return (True, value) if isinstance(value, str) and value else (False, None)
    return False, None


def _combine(feature, values):
    if feature.value_type == "bool":
        return any(values)
    if feature.value_type == "enum":
        return values[0]
    # int: "sum" adds, every other rule takes the highest (override only matters for a user override).
    if feature.combine == "sum":
        return UNLIMITED if UNLIMITED in values else sum(values)
    return max(values)


def _window(prefix_start, prefix_end, now):
    return (Q(**{f"{prefix_start}__isnull": True}) | Q(**{f"{prefix_start}__lte": now})) & (
        Q(**{f"{prefix_end}__isnull": True}) | Q(**{f"{prefix_end}__gt": now})
    )


def _resolve(user, key):
    """Return the entitled value, or None when denied. Exactly 4 queries for a known key."""
    from api.billing.models import EntitlementOverride, FeatureDefinition, PackageFeature, UserPackage
    from api.payments.models import Subscription

    if user is None or not getattr(user, "is_authenticated", False) or not getattr(user, "pk", None):
        return None
    if not isinstance(key, str) or not key:
        return None
    feature = FeatureDefinition.objects.filter(key=key).first()  # query 1
    if feature is None:
        return None
    now = timezone.now()

    overrides = list(  # query 2
        EntitlementOverride.objects.filter(user=user, feature=feature)
        .filter(_window("starts_at", "ends_at", now))
        .order_by("-id")
        .values_list("value", flat=True)
    )

    grants = UserPackage.objects.filter(user=user, status__in=("active", "grace"), starts_at__lte=now).filter(
        Q(ends_at__isnull=True) | Q(ends_at__gt=now)
    ).exclude(package__status="draft")
    package_values = list(  # query 3
        PackageFeature.objects.filter(feature=feature, package__user_packages__in=grants)
        .order_by("id")
        .values_list("value", flat=True)
    )

    # Same test as Subscription.is_current, as a query. Past the period end only grace counts.
    current = Subscription.objects.filter(user=user).filter(
        Q(status__in=("active", "trialing")) & (Q(current_period_end__isnull=True) | Q(current_period_end__gte=now))
        | Q(status="grace")
    )
    legacy_rows = list(  # query 4
        PackageFeature.objects.filter(
            feature=feature, package__status="active", package__legacy_plan__in=current.values("plan_id")
        )
        .exclude(package_id__in=grants.values("package_id"))
        .order_by("package__code", "-package__version", "id")
        .values_list("package__code", "value")
    )

    for raw in overrides:
        ok, value = _clean(feature.value_type, raw)
        if ok:
            return value

    values = []
    for raw in package_values:
        ok, value = _clean(feature.value_type, raw)
        if ok:
            values.append(value)
    seen = set()  # newest active version per package code only
    for code, raw in legacy_rows:
        if code in seen:
            continue
        seen.add(code)
        ok, value = _clean(feature.value_type, raw)
        if ok:
            values.append(value)
    if values:
        return _combine(feature, values)

    ok, value = _clean(feature.value_type, feature.default_value)
    return value if ok else None


def _safe_resolve(user, key):
    try:
        return _resolve(user, key)
    except Exception:  # deny by default, never fail open
        logger.exception("entitlement resolve failed for key %r", key)
        return None


def value(user, key):
    """The entitled value, math.inf for unlimited, or None when denied or unknown."""
    return _safe_resolve(user, key)


def has(user, key):
    v = _safe_resolve(user, key)
    if v is None:
        return False
    if isinstance(v, bool):
        return v
    if isinstance(v, str):
        return True
    return v > 0


def remaining(user, key):
    """Units left for an int feature, None for unlimited (pack contract), 0 when denied or not a count.

    shortcut: no usage is subtracted yet, counters arrive in T4.
    """
    v = _safe_resolve(user, key)
    if v is None or isinstance(v, (bool, str)):
        return 0
    return None if v == UNLIMITED else v


@dataclass(frozen=True)
class AccessDecision:
    reason: str  # free, purchased, package or locked
    upsell: list = field(default_factory=list)

    @property
    def allowed(self):
        return self.reason != "locked"


def can_access_course(user, course):
    """Why a user may open a course. Staff bypass is the caller's job (as in courses.views.content)."""
    from api.courses.models import CourseEnrollment

    locked = AccessDecision("locked")
    try:
        if user is None or not getattr(user, "is_authenticated", False) or not getattr(user, "pk", None):
            return locked
        pricing = course.pricing_type
        # Same rule as enroll(): free when not priced. A subscription-only course
        # priced 0 is NOT free here (finding in ADR-P13B-004); it needs a package.
        if pricing == "free" or (pricing != "subscription" and (course.price or 0) <= 0):
            return AccessDecision("free")
        if CourseEnrollment.objects.filter(
            user=user, course=course, status__in=("active", "completed")
        ).exists():
            return AccessDecision("purchased")
        if pricing in ("subscription", "both") and has(user, COURSE_PACKAGE_FEATURE):
            return AccessDecision("package")
    except Exception:
        logger.exception("can_access_course failed")
    return locked
