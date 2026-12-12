"""P13B slice 1 T3 and T4: entitlement resolver and usage counting.

Nothing in the app calls this yet (ADR-P13B-003, flag entitlements.enforce).
Deny by default: an unknown key, an anonymous user, a malformed stored value
or any internal error means "not entitled". No cache.

PRECEDENCE (the one place it is written down; ADR-P13B-002). Highest first:
  1. EntitlementOverride for the user, newest row inside its window. If that
     row holds a malformed value, the feature is DENIED (None) and a warning
     is logged. It never falls through to a package or the default.
  2. segment override: stored, ignored until segments exist
  3. UserPackage grants (active or grace, inside their window), then
  4. legacy payments.Subscription mapped through Package.legacy_plan
     (newest active version per package code). Rows from 3 and 4 are
     combined by the feature's rule:
       bool: any True wins. int: "sum" adds, any other rule takes the highest.
       enum: the first valid value wins, in this order: user-package rows by
       PackageFeature id (oldest first), then legacy rows.
     A malformed package value is skipped.
  5. one-time grants: course access only, see can_access_course
  6. org seat: empty slot
  7. FeatureDefinition.default_value (denied if malformed)
So for any type: override > package (3, 4) > free default (7).

Value rules: bool is True or False. int is a whole number >= 0, and -1
means unlimited (value() returns math.inf, remaining() returns None). enum is a non-empty string.

Usage (T4): consume() and refund_usage() count int features in UsageCounter
rows keyed by period_key in Africa/Cairo time (ADR-P13B-006).
"""

import logging
import math
from dataclasses import dataclass, field
from datetime import datetime, time, timedelta, timezone as dt_timezone
from zoneinfo import ZoneInfo

from django.db import IntegrityError, transaction
from django.db.models import F, Q
from django.db.models.functions import Greatest
from django.utils import timezone

logger = logging.getLogger(__name__)

UNLIMITED = math.inf
CAIRO = ZoneInfo("Africa/Cairo")

# Feature key that lets a package unlock subscription courses.
# RQ-104: the registry seed (seed_registry.py) has courses.paid_access, not the earlier placeholder
# courses.subscription_access, which no seed created (so no package could ever unlock a course).
COURSE_PACKAGE_FEATURE = "courses.paid_access"


def _clean(value_type, value):
    """Return (ok, value). A malformed stored value is not ok."""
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


def _resolve_many(user, keys):
    """Return {key: value or None} for every valid key. Exactly 4 queries however many keys (1 if none are known)."""
    from api.billing.models import EntitlementOverride, FeatureDefinition, PackageFeature, UserPackage
    from api.payments.models import Subscription

    if user is None or not getattr(user, "is_authenticated", False) or not getattr(user, "pk", None):
        return {}
    keys = {k for k in keys if isinstance(k, str) and k}
    if not keys:
        return {}
    features = {f.id: f for f in FeatureDefinition.objects.filter(key__in=keys)}  # query 1
    if not features:
        return {}
    now = timezone.now()

    newest_override = {}
    for feature_id, raw in (  # query 2
        EntitlementOverride.objects.filter(user=user, feature_id__in=features)
        .filter(_window("starts_at", "ends_at", now))
        .order_by("-id")
        .values_list("feature_id", "value")
    ):
        newest_override.setdefault(feature_id, raw)

    grants = UserPackage.objects.filter(user=user, status__in=("active", "grace"), starts_at__lte=now).filter(
        Q(ends_at__isnull=True) | Q(ends_at__gt=now)
    ).exclude(package__status="draft")
    package_rows = list(  # query 3
        PackageFeature.objects.filter(feature_id__in=features, package__user_packages__in=grants)
        .order_by("id")
        .values_list("feature_id", "value")
    )

    # Same test as Subscription.is_current, as a query. Past the period end only grace counts.
    current = Subscription.objects.filter(user=user).filter(
        Q(status__in=("active", "trialing")) & (Q(current_period_end__isnull=True) | Q(current_period_end__gte=now))
        | Q(status="grace")
    )
    legacy_rows = list(  # query 4
        PackageFeature.objects.filter(
            feature_id__in=features, package__status="active", package__legacy_plan__in=current.values("plan_id")
        )
        .exclude(package_id__in=grants.values("package_id"))
        .order_by("package__code", "-package__version", "id")
        .values_list("feature_id", "package__code", "value")
    )

    values = {fid: [] for fid in features}
    for fid, raw in package_rows:
        ok, value = _clean(features[fid].value_type, raw)
        if ok:
            values[fid].append(value)
    seen = set()  # newest active version per package code only
    for fid, code, raw in legacy_rows:
        if (fid, code) in seen:
            continue
        seen.add((fid, code))
        ok, value = _clean(features[fid].value_type, raw)
        if ok:
            values[fid].append(value)

    result = {}
    for fid, feature in features.items():
        if fid in newest_override:
            ok, value = _clean(feature.value_type, newest_override[fid])
            if not ok:  # M2: a bad override denies, it never grants through a package
                logger.warning("malformed entitlement override for key %r: denied", feature.key)
            result[feature.key] = value if ok else None
        elif values[fid]:
            result[feature.key] = _combine(feature, values[fid])
        else:
            ok, value = _clean(feature.value_type, feature.default_value)
            result[feature.key] = value if ok else None
    return result


def _safe_resolve_many(user, keys):
    try:
        found = _resolve_many(user, keys)
    except Exception:  # deny by default, never fail open
        logger.exception("entitlement resolve failed for keys %r", keys)
        found = {}
    return {k: found.get(k) for k in keys if isinstance(k, str)}


def _safe_resolve(user, key):
    return _safe_resolve_many(user, [key]).get(key)


def value(user, key):
    """The entitled value, math.inf for unlimited, or None when denied or unknown."""
    return _safe_resolve(user, key)


def resolve_many(user, keys):
    """{key: value} for list views, in 4 queries however many keys. Denied or unknown keys map to None."""
    return _safe_resolve_many(user, list(keys))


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

    shortcut: usage is not subtracted yet, the read endpoint (T7) will combine this with UsageCounter.
    """
    v = _safe_resolve(user, key)
    if v is None or isinstance(v, (bool, str)):
        return 0
    return None if v == UNLIMITED else v


# ---- T4: usage counting -------------------------------------------------


def _now():
    return timezone.now()


def period_key(period, now=None):
    """The counter key for `period` at `now`, in Cairo time. 'none' and 'lifetime' never reset."""
    local = (now or _now()).astimezone(CAIRO)
    if period == "day":
        return local.date().isoformat()
    if period == "week":
        iso = local.isocalendar()
        return f"{iso.year}-W{iso.week:02d}"
    if period == "month":
        return f"{local.year}-{local.month:02d}"
    if period in ("none", "lifetime"):
        return "all"
    raise ValueError(f"unknown period {period!r}")


def next_reset(period, now=None):
    """The next boundary as an aware UTC datetime, or None when the period never resets."""
    local = (now or _now()).astimezone(CAIRO)
    today = local.date()
    if period == "day":
        target = today + timedelta(days=1)
    elif period == "week":
        target = today + timedelta(days=7 - today.weekday())  # next Monday
    elif period == "month":
        target = today.replace(day=28) + timedelta(days=4)
        target = target.replace(day=1)
    elif period in ("none", "lifetime"):
        return None
    else:
        raise ValueError(f"unknown period {period!r}")
    # A midnight that does not exist (clocks jump at 00:00) maps to the jump instant, which is the right boundary.
    return datetime.combine(target, time.min, tzinfo=CAIRO).astimezone(dt_timezone.utc)


def upsell_for(key):
    """Packages that would grant feature `key`: [{package, name, version, value}], from the registry.

    Newest active version per package code. No prices: price rows do not exist yet (ADR-P13B-003).
    Never raises; an error gives [].
    """
    from api.billing.models import PackageFeature

    try:
        rows = PackageFeature.objects.filter(feature__key=key, package__status="active").select_related(
            "package", "feature"
        ).order_by("package__code", "-package__version")
        out, seen = [], set()
        for pf in rows:
            if pf.package.code in seen:
                continue
            seen.add(pf.package.code)
            ok, v = _clean(pf.feature.value_type, pf.value)
            if not ok or v is False or v == 0:
                continue
            out.append({"package": pf.package.code, "name": pf.package.name, "version": pf.package.version, "value": pf.value})
        return out
    except Exception:
        logger.exception("upsell lookup failed for %r", key)
        return []


def _denied(code, key, limit, used, reset):
    from api.billing.errors import EntitlementDenied

    return EntitlementDenied(code, key, limit, used, reset, upsell_for(key))


def enforcing(user):
    """True when the flag entitlements.enforce is on for this user. Off by default; an error means off (today's behaviour)."""
    from api.admin_ai.flags import is_enabled

    try:
        return is_enabled("entitlements.enforce", user)
    except Exception:
        logger.exception("entitlements.enforce flag read failed; not enforcing")
        return False


def enforce(user, key, *, units=None, idempotency_key=None):
    """The one call views make. Flag off: does nothing, returns None.

    Flag on: raises EntitlementDenied (HTTP 402 with code, feature, limit, used, resets_at, upsell)
    when `key` is not granted. With `units` it also counts them through consume() and returns the used total.
    """
    if not enforcing(user):
        return None
    if units is not None:
        return consume(user, key, units, idempotency_key=idempotency_key)
    if not has(user, key):
        raise _denied("feature_locked", key, 0, 0, None)
    return None


def consume(user, key, n=1, *, idempotency_key):
    """Count `n` units of an int feature for the user. Returns the used total after this call.

    The same idempotency_key counts once: a retry returns the first result.
    Raises EntitlementDenied (402 body) when the feature is not granted or the limit would be passed.
    A bool or enum feature that is granted is not counted (returns None).
    Raises ValueError for a bad n or key, or when a key is reused for another user or feature.
    """
    from api.billing.models import FeatureDefinition, UsageCounter, UsageEvent

    if isinstance(n, bool) or not isinstance(n, int) or n < 1:
        raise ValueError("n must be a whole number of at least 1")
    if not isinstance(idempotency_key, str) or not 1 <= len(idempotency_key) <= 200:
        raise ValueError("idempotency_key must be a string of 1 to 200 characters")

    feature = None
    limit = None
    if user is not None and getattr(user, "is_authenticated", False) and getattr(user, "pk", None):
        feature = FeatureDefinition.objects.filter(key=key).first() if isinstance(key, str) else None
    if feature is None:
        raise _denied("feature_locked", key, 0, 0, None)

    first = UsageEvent.objects.filter(idempotency_key=idempotency_key).first()
    if first is not None:
        return _replay(first, user, feature)

    limit = _safe_resolve(user, key)
    reset = next_reset(feature.period)
    if limit is None or limit is False or limit == 0:
        raise _denied("feature_locked", key, 0, 0, None)
    if isinstance(limit, (bool, str)):
        return None  # granted, but not a count

    with transaction.atomic():
        counter, _ = UsageCounter.objects.get_or_create(
            user=user, feature=feature, period_key=period_key(feature.period)
        )
        try:
            with transaction.atomic():
                event = UsageEvent.objects.create(
                    user=user, feature=feature, counter=counter, idempotency_key=idempotency_key, units=n
                )
        except IntegrityError:  # the same key arrived at the same time and won
            return _replay(UsageEvent.objects.get(idempotency_key=idempotency_key), user, feature)
        rows = UsageCounter.objects.filter(pk=counter.pk)
        if limit != UNLIMITED:
            rows = rows.filter(used__lte=limit - n)
        if rows.update(used=F("used") + n) == 0:
            used = UsageCounter.objects.values_list("used", flat=True).get(pk=counter.pk)
            raise _denied("entitlement_exceeded", key, limit, used, reset)  # rolls the event back
        used = UsageCounter.objects.values_list("used", flat=True).get(pk=counter.pk)
        UsageEvent.objects.filter(pk=event.pk).update(used_after=used)
        return used


def _replay(event, user, feature):
    if event.user_id != user.pk or event.feature_id != feature.pk:
        raise ValueError("idempotency_key was already used for another user or feature")
    return event.used_after


def refund_usage(idempotency_key):
    """Give back the units of one consume call, once. True if refunded now, False if unknown or already refunded."""
    from api.billing.models import UsageCounter, UsageEvent

    if not isinstance(idempotency_key, str) or not idempotency_key:
        return False
    with transaction.atomic():
        event = UsageEvent.objects.select_for_update().filter(idempotency_key=idempotency_key).first()
        if event is None or event.refunded_at is not None:
            return False
        UsageEvent.objects.filter(pk=event.pk, refunded_at__isnull=True).update(refunded_at=timezone.now())
        UsageCounter.objects.filter(pk=event.counter_id).update(used=Greatest(F("used") - event.units, 0))
        return True


@dataclass(frozen=True)
class AccessDecision:
    reason: str  # free, purchased, package or locked
    upsell: list = field(default_factory=list)

    @property
    def allowed(self):
        return self.reason != "locked"


BUNDLE_PAID_STATUSES = ("paid", "partially_refunded")  # a full refund or a failed order does not count
BUNDLE_ACTIVE_STATUSES = ("active", "completed")  # bundles.UserBundle


def owns_course_via_bundle(user, course):
    """RQ-104c: True when the user bought or was granted a bundle that holds this course.

    - courses.CourseBundle order paid: the bundle's live course list (no snapshot exists).
    - bundles.Bundle (v2) order paid: the course ids saved at checkout (metadata
      bundle_v2_course_ids, the same list grant_entitlement uses), so a course removed from the
      bundle later stays readable for people who paid while it was inside.
    - bundles.UserBundle active or completed and not expired: the bundle's live course list.
    Uses the existing bundle->course relations; no pricing logic.
    """
    from django.db.models import Q
    from django.utils import timezone

    from api.bundles.models import UserBundle
    from api.payments.models import Order

    if Order.objects.filter(
        user=user, item_type="bundle", status__in=BUNDLE_PAID_STATUSES, bundle__courses=course
    ).exists():
        return True
    for meta in Order.objects.filter(
        user=user, item_type="bundle_v2", status__in=BUNDLE_PAID_STATUSES
    ).values_list("metadata", flat=True):
        ids = (meta or {}).get("bundle_v2_course_ids") or []
        if course.pk in ids or str(course.pk) in ids:
            return True
    return only_granted_user_bundles(UserBundle.objects.filter(
        Q(expiry_date__isnull=True) | Q(expiry_date__gt=timezone.now()),
        user=user, status__in=BUNDLE_ACTIVE_STATUSES, bundle__courses=course,
    )).exists()


def only_granted_user_bundles(qs):
    """RQ-104c r2: keep only UserBundle rows that were really granted.

    A row counts when staff granted it (granted_by is set) or the same user has a paid
    bundle_v2 order for the same bundle. A row a learner made through the API (old data) has
    neither, so it grants nothing.
    """
    from django.db.models import Exists, OuterRef, Q

    from api.payments.models import Order

    paid = Order.objects.filter(
        user_id=OuterRef("user_id"), item_type="bundle_v2", bundle_v2_id=OuterRef("bundle_id"),
        status__in=BUNDLE_PAID_STATUSES,
    )
    return qs.annotate(_has_paid_order=Exists(paid)).filter(Q(granted_by__isnull=False) | Q(_has_paid_order=True))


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
        if owns_course_via_bundle(user, course):
            return AccessDecision("purchased")
        if pricing in ("subscription", "both") and has(user, COURSE_PACKAGE_FEATURE):
            return AccessDecision("package")
    except Exception:
        logger.exception("can_access_course failed")
    return locked
