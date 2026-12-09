"""
Course price write operations — the single, validated, audited write path.

Every API/command that changes a course price goes through this module so the
rules cannot be bypassed:

  * the RESULTING state (pricing type + price + currency) must satisfy
    `api.payments.pricing.evaluate_course_pricing` — checked server-side, per
    course, before anything is written;
  * all-or-nothing: one invalid course aborts the whole batch (atomic);
  * writes use QuerySet.update() (no Course.save() side effects such as the
    translation-scaffolding check or auto-translation queue) with `updated_at`
    set explicitly, and an AdminAuditLog row is written per changed course;
  * price caches are invalidated afterwards (bulk update() bypasses signals).

Existing orders, enrollments and transactions are never touched: an Order
snapshots its own amount at creation.

Entry points
  apply_course_pricing(ids, price=..., pricing_type=...)   one price -> many courses
  apply_price_map({id: (pricing_type, price)})             per-course targets
  restore_pricing_snapshot(rows)                           raw rollback (no validation)
"""

from __future__ import annotations

import logging
from decimal import Decimal
from typing import Iterable, Optional

from django.db import transaction
from django.utils import timezone

from api.payments.money import BASE_CURRENCY
from api.payments.pricing import (
    PricingError,
    evaluate_course_pricing,
    invalidate_price_caches,
    record_price_change,
    normalize_pricing_type,
    normalize_whole_price,
    validate_course_base_price,
)
from .models import Course

logger = logging.getLogger(__name__)

_UNSET = object()
MAX_BATCH = 500


def _client_ip(request) -> Optional[str]:
    from api.core.audit import audit_client_ip

    return audit_client_ip(request)


def write_pricing_audit(user, action: str, course: Course, changes: dict, request=None) -> None:
    """Best-effort AdminAuditLog row; an audit outage must not block a price fix."""
    try:
        from api.core.models import AdminAuditLog

        AdminAuditLog.objects.create(
            user=user if getattr(user, "is_authenticated", False) else None,
            action=action,
            model_name="Course",
            object_id=str(course.pk),
            object_repr=(course.title or "")[:200],
            changes=changes,
            ip_address=_client_ip(request),
        )
    except Exception as exc:  # pragma: no cover - defensive
        logger.error("Pricing audit write failed: %s", exc)


def resolve_target_state(course: Course, price=_UNSET, pricing_type: Optional[str] = None):
    """
    Work out the (pricing_type, price) a course WOULD have after the change and
    validate it. Returns (new_type, new_price_int). Raises PricingError.
    """
    new_type = normalize_pricing_type(pricing_type) if pricing_type else normalize_pricing_type(course.pricing_type)

    if new_type == "free":
        if price is not _UNSET and normalize_whole_price(price) != 0:
            raise PricingError("A free course must have a price of 0.", "free_with_price")
        return new_type, 0

    if new_type == "subscription":
        # priced via subscription plan — Course.price is not used
        return new_type, int(Decimal(str(course.price or 0)))

    # purchasable
    if price is _UNSET:
        new_price = validate_course_base_price(course.price)  # keep existing, but it must be valid
    else:
        new_price = validate_course_base_price(price)
    return new_type, new_price


def _load(ids: list[int]) -> dict[int, Course]:
    courses = {c.pk: c for c in Course.objects.select_for_update().filter(pk__in=ids)}
    missing = [i for i in ids if i not in courses]
    if missing:
        raise PricingError(f"Course(s) not found: {missing}", "not_found")
    return courses


def _validate_and_write(courses: dict[int, Course], targets: dict[int, tuple], user, request, source,
                        reason: str = "") -> list[dict]:
    """Validate every target first (abort before any write), then write + audit."""
    plan = []
    for cid, (new_type, new_price) in targets.items():
        course = courses[cid]
        problems = evaluate_course_pricing(new_type, new_price, BASE_CURRENCY)
        blocking = [p for p in problems if p["code"] != "legacy_pricing_type"]
        if blocking:
            raise PricingError(
                f"'{course.title}': " + "; ".join(p["message"] for p in blocking),
                blocking[0]["code"],
            )
        plan.append((course, new_type, new_price))

    now = timezone.now()
    results: list[dict] = []
    for course, new_type, new_price in plan:
        before = {
            "pricing_type": course.pricing_type,
            "price": str(course.price),
            "currency": course.currency,
        }
        after = {
            "pricing_type": new_type,
            "price": str(Decimal(new_price)),
            "currency": BASE_CURRENCY,
        }
        changed = before != after
        if changed:
            Course.objects.filter(pk=course.pk).update(
                pricing_type=new_type,
                price=Decimal(new_price),
                currency=BASE_CURRENCY,
                updated_at=now,
            )
            write_pricing_audit(
                user, "update", course,
                {"source": source, "before": before, "after": after},
                request,
            )
            if Decimal(before["price"]) != Decimal(new_price) or before["pricing_type"] != new_type:
                record_price_change(
                    "course", course.pk, course.price, Decimal(new_price),
                    actor=user, reason=reason or source, label=course.title,
                )
        results.append({
            "id": course.pk, "slug": course.slug, "title": course.title,
            "changed": changed, "before": before, "after": after,
        })
    return results


def apply_course_pricing(
    course_ids: Iterable[int],
    *,
    price=_UNSET,
    pricing_type: Optional[str] = None,
    user=None,
    request=None,
    source: str = "admin_pricing",
    reason: str = "",
) -> list[dict]:
    """
    Validate and apply ONE price/pricing-type change to many courses.

    Returns one result dict per course:
        {id, slug, title, changed, before:{...}, after:{...}}
    Raises PricingError (nothing written) if any course is missing or the
    resulting state is invalid.
    """
    ids = list(dict.fromkeys(int(i) for i in course_ids))
    if not ids:
        raise PricingError("No courses selected.", "empty_selection")
    if len(ids) > MAX_BATCH:
        raise PricingError(f"At most {MAX_BATCH} courses can be updated at once.", "batch_too_large")

    with transaction.atomic():
        courses = _load(ids)
        targets = {cid: resolve_target_state(courses[cid], price, pricing_type) for cid in ids}
        results = _validate_and_write(courses, targets, user, request, source, reason)

    if any(r["changed"] for r in results):
        invalidate_price_caches()
    return results


def apply_price_map(
    targets: dict[int, tuple],
    *,
    user=None,
    request=None,
    source: str = "price_map",
) -> list[dict]:
    """
    Apply per-course targets `{course_id: (pricing_type, whole_price)}`. Used by
    the tier-assignment command. Same validation/atomicity/audit guarantees.
    """
    if not targets:
        return []
    ids = list(targets)
    with transaction.atomic():
        courses = _load(ids)
        normalized = {
            cid: (normalize_pricing_type(t), normalize_whole_price(p)) for cid, (t, p) in targets.items()
        }
        results = _validate_and_write(courses, normalized, user, request, source)
    if any(r["changed"] for r in results):
        invalidate_price_caches()
    return results


def restore_pricing_snapshot(rows: Iterable[dict], *, user=None, source: str = "rollback") -> int:
    """
    RAW restore of a previously saved pricing snapshot
    `[{id, pricing_type, price, currency}]`. Intentionally does NOT validate:
    a rollback must be able to put back whatever legacy values existed.
    Returns the number of courses restored.
    """
    rows = list(rows)
    restored = 0
    now = timezone.now()
    with transaction.atomic():
        for row in rows:
            try:
                course = Course.objects.select_for_update().get(pk=row["id"])
            except Course.DoesNotExist:
                logger.warning("Rollback: course %s no longer exists, skipped", row.get("id"))
                continue
            before = {"pricing_type": course.pricing_type, "price": str(course.price), "currency": course.currency}
            after = {"pricing_type": row["pricing_type"], "price": str(row["price"]), "currency": row["currency"]}
            if before == after:
                continue
            Course.objects.filter(pk=course.pk).update(
                pricing_type=row["pricing_type"],
                price=Decimal(str(row["price"])),
                currency=row["currency"],
                updated_at=now,
            )
            write_pricing_audit(user, "update", course, {"source": source, "before": before, "after": after})
            if Decimal(before["price"]) != Decimal(after["price"]):
                record_price_change(
                    "course", course.pk, course.price, Decimal(str(row["price"])),
                    actor=user, reason=source, label=course.title,
                )
            restored += 1
    if restored:
        invalidate_price_caches()
    return restored


# ── read-only catalog audit (shared by the command, the dashboard and tests) ──

def audit_catalog() -> dict:
    """
    Audit EVERY course against the pricing rules. Read-only.

    Returns totals, the distribution across the approved price points and the
    list of courses violating a rule (with reasons).
    """
    from collections import Counter

    from api.payments.pricing import approved_price_points, is_free_course

    points = approved_price_points()
    courses = list(Course.objects.select_related("category").order_by("id"))
    by_type = Counter(c.pricing_type for c in courses)
    by_status = Counter(c.status for c in courses)
    distribution = {p: 0 for p in points}
    invalid, free = [], 0

    for c in courses:
        issues = evaluate_course_pricing(c.pricing_type, c.price, c.currency)
        if issues:
            invalid.append({
                "id": c.pk, "slug": c.slug, "title": c.title,
                "pricing_type": c.pricing_type, "price": str(c.price), "currency": c.currency,
                "issues": [{"code": i["code"], "message": i["message"]} for i in issues],
            })
        if issues:
            continue  # invalid rows are reported above, never counted as clean
        if is_free_course(c.pricing_type, c.price):
            free += 1
        else:
            distribution[int(c.price)] += 1

    return {
        "total": len(courses),
        "free": free,
        "paid_valid": sum(distribution.values()),
        "invalid_count": len(invalid),
        "by_pricing_type": dict(by_type),
        "by_status": dict(by_status),
        "approved_price_points": list(points),
        "distribution": distribution,
        "invalid": invalid,
    }
