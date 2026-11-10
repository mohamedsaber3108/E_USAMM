"""
Deterministic, explainable assignment of the approved EGP price points to courses.

How a course gets its price
---------------------------
1. Each purchasable course gets a COMPLEXITY / VALUE SCORE from real catalog data:

     difficulty   beginner 0 / intermediate 1 / advanced 2           x 3.0   (0 - 6)
     duration     course hours, capped at 20h                        x 4.0   (0 - 4)
     content      number of cards, capped at 200                     x 3.0   (0 - 3)
     category     market-value weight of the category (0 - 2)        x 2.0   (0 - 4)

   Courses with the same characteristics get the same score, hence the same
   price. Duration/content are continuous, so scores rarely tie by accident.

2. Courses are ranked by score and spread over the approved price ladder using a
   target share per price point (default 15/20/20/20/15/10 %, cheapest to
   dearest) — a balanced, varied distribution with a premium top tier rather
   than "everything the same price". Courses with an identical score always land
   on the same price point.

The result depends only on course data (never on the current price), so it is
reproducible: re-running on unchanged data yields the same prices.

Free courses are left free (see `plan_course_prices`); subscription-only courses
are priced by plan and left alone.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Iterable, Optional

from api.payments.money import BASE_CURRENCY
from api.payments.pricing import (
    FREE_TYPE,
    SUBSCRIPTION_TYPE,
    approved_price_points,
    evaluate_course_pricing,
    normalize_pricing_type,
)

# ── scoring configuration ────────────────────────────────────────────────────

DIFFICULTY_POINTS = {"beginner": 0.0, "intermediate": 1.0, "advanced": 2.0}
W_DIFFICULTY = 3.0
W_DURATION = 4.0
W_CONTENT = 3.0
W_CATEGORY = 2.0
DURATION_CAP_HOURS = 20.0
CONTENT_CAP_CARDS = 200.0
DEFAULT_CATEGORY_WEIGHT = 1.0

# Market-value weight per category family (0 = low, 2 = high). Matched against
# the course category's name/slug, its parent and its domain, first rule wins.
CATEGORY_WEIGHT_RULES: list[tuple[tuple[str, ...], float]] = [
    (("artificial-intelligence", "machine-learning", "ai-", "data-science", "data science",
      "cyber", "cloud", "devops", "software", "programming", "web-development",
      "web development", "mobile", "technology", "engineering", "blockchain"), 2.0),
    (("business", "finance", "entrepreneur", "marketing", "freelanc", "sales", "product",
      "management", "analytics", "ui-ux", "ui/ux", "design", "ecommerce", "e-commerce"), 1.5),
    (("soft-skills", "soft skills", "communication", "leadership", "personal",
      "productivity", "career", "language", "wellness", "education"), 0.5),
]

# Target share of paid courses per price point, cheapest -> dearest (6 points).
DEFAULT_TIER_SHARES = (0.15, 0.20, 0.20, 0.20, 0.15, 0.10)


@dataclass
class PlanRow:
    course_id: int
    slug: str
    title: str
    category: str
    current_type: str
    current_price: Decimal
    current_currency: str
    target_type: str
    target_price: int
    score: Optional[float]
    action: str  # 'update' | 'keep' | 'skip'
    note: str = ""
    components: dict = field(default_factory=dict)


# ── scoring ──────────────────────────────────────────────────────────────────

def category_weight(course) -> float:
    cat = getattr(course, "category", None)
    parts: list[str] = []
    if cat is not None:
        parts += [cat.name or "", cat.slug or ""]
        parent = getattr(cat, "parent", None)
        if parent is not None:
            parts += [parent.name or "", parent.slug or ""]
        domain = getattr(cat, "domain", None)
        if domain is not None:
            parts += [getattr(domain, "name", "") or "", getattr(domain, "slug", "") or ""]
    haystack = " ".join(parts).lower()
    for keywords, weight in CATEGORY_WEIGHT_RULES:
        if any(k in haystack for k in keywords):
            return weight
    return DEFAULT_CATEGORY_WEIGHT


def complexity_components(course) -> dict:
    hours = max(float(course.duration_hours or 0), float(course.estimated_hours or 0))
    return {
        "difficulty": DIFFICULTY_POINTS.get(course.difficulty, 1.0) * W_DIFFICULTY,
        "duration": min(hours, DURATION_CAP_HOURS) / DURATION_CAP_HOURS * W_DURATION,
        "content": min(float(course.total_cards or 0), CONTENT_CAP_CARDS) / CONTENT_CAP_CARDS * W_CONTENT,
        "category": category_weight(course) * W_CATEGORY,
    }


def complexity_score(course) -> float:
    return round(sum(complexity_components(course).values()), 6)


# ── quantile spread over the ladder ──────────────────────────────────────────

def _shares_for(n_points: int) -> tuple[float, ...]:
    if n_points == len(DEFAULT_TIER_SHARES):
        return DEFAULT_TIER_SHARES
    return tuple(1.0 / n_points for _ in range(n_points))


def spread_over_ladder(scored: list[tuple[int, float]]) -> dict[int, int]:
    """
    Map `[(course_id, score)]` onto the approved price points by rank, giving
    equal scores the same price. Returns `{course_id: price_egp}`.
    """
    points = approved_price_points()
    shares = _shares_for(len(points))
    cumulative: list[float] = []
    running = 0.0
    for s in shares:
        running += s
        cumulative.append(running)
    cumulative[-1] = 1.0 + 1e-9

    n = len(scored)
    result: dict[int, int] = {}
    if n == 0:
        return result

    ordered = sorted(scored, key=lambda x: (x[1], x[0]))
    i = 0
    while i < n:
        j = i
        while j < n and ordered[j][1] == ordered[i][1]:
            j += 1
        # Position of this score-group in the ranking (its midpoint, 0..1).
        position = (i + (j - i) / 2.0) / n
        tier = next(idx for idx, edge in enumerate(cumulative) if position < edge)
        for k in range(i, j):
            result[ordered[k][0]] = points[tier]
        i = j
    return result


# ── planning ─────────────────────────────────────────────────────────────────

def plan_course_prices(courses: Iterable, *, only_invalid: bool = False, include_free: bool = False) -> list[PlanRow]:
    """
    Build the price plan for `courses` WITHOUT writing anything.

    * purchasable (or unknown/legacy-typed) courses are ranked and mapped to the
      approved ladder; with `only_invalid=True` already-valid prices are kept;
    * free courses stay free (price forced to 0 only if they carry a stray
      price) unless `include_free=True` (an explicit business decision);
    * subscription-only courses are left untouched.
    """
    courses = list(courses)
    rows: dict[int, PlanRow] = {}
    to_rank: list = []

    for c in courses:
        raw_type = (c.pricing_type or "").strip().lower()
        try:
            ctype = normalize_pricing_type(raw_type)
        except Exception:
            ctype = "one_time"  # unknown/blank type with a price slot: treat as purchasable
        cat = c.category.name if getattr(c, "category", None) else ""
        base = dict(
            course_id=c.pk, slug=c.slug, title=c.title, category=cat,
            current_type=c.pricing_type, current_price=c.price, current_currency=c.currency,
        )
        if ctype == SUBSCRIPTION_TYPE:
            rows[c.pk] = PlanRow(**base, target_type=c.pricing_type, target_price=int(c.price or 0),
                                 score=None, action="skip", note="subscription-only: priced by plan")
            continue
        if ctype == FREE_TYPE and not include_free:
            stray = (c.price or 0) != 0 or (c.currency or "").upper() != BASE_CURRENCY
            rows[c.pk] = PlanRow(**base, target_type=FREE_TYPE, target_price=0, score=None,
                                 action="update" if stray or raw_type != FREE_TYPE else "keep",
                                 note="free course kept free" + (" (stray price/currency normalised)" if stray else ""))
            continue
        to_rank.append((c, ctype))

    scored = [(c.pk, complexity_score(c)) for c, _ in to_rank]
    spread = spread_over_ladder(scored)

    for c, ctype in to_rank:
        cat = c.category.name if getattr(c, "category", None) else ""
        comps = complexity_components(c)
        issues = evaluate_course_pricing(c.pricing_type, c.price, c.currency)
        invalid = (
            any(i["code"] != "legacy_pricing_type" for i in issues)
            or ctype != raw_type_of(c)
            or ctype == FREE_TYPE  # only reachable with include_free: must now be priced
        )
        target_price = spread[c.pk]
        if only_invalid and not invalid:
            target_price = int(Decimal(str(c.price)))
            note = "valid price kept (--only-invalid)"
            action = "keep"
        else:
            note = "assigned from complexity score"
            action = "update"
        target_type = "both" if ctype == "both" else "one_time"
        unchanged = (
            c.pricing_type == target_type
            and Decimal(str(c.price)) == Decimal(target_price)
            and (c.currency or "").upper() == BASE_CURRENCY
        )
        if unchanged:
            action = "keep"
        rows[c.pk] = PlanRow(
            course_id=c.pk, slug=c.slug, title=c.title, category=cat,
            current_type=c.pricing_type, current_price=c.price, current_currency=c.currency,
            target_type=target_type, target_price=target_price,
            score=round(sum(comps.values()), 3), action=action, note=note,
            components={k: round(v, 3) for k, v in comps.items()},
        )

    return [rows[c.pk] for c in courses]


def raw_type_of(course) -> str:
    return (course.pricing_type or "").strip().lower()


def distribution(rows: Iterable[PlanRow]) -> dict[int, int]:
    """Count of courses per approved price point after the plan is applied."""
    counts = {p: 0 for p in approved_price_points()}
    for r in rows:
        if r.target_type != FREE_TYPE and r.action != "skip" and r.target_price in counts:
            counts[r.target_price] += 1
    return counts
