"""P16 slice 2 T3: per-concept asset quota (input to Quality Bar gate 5).

Rule (ADR-P16-005 context): every concept a course covers needs at least
KB_ASSET_MISCONCEPTION_MIN (default 2) approved misconception assets.
Concepts reach a course through CourseConceptMap. Draft and retired assets
never count, so an AI draft cannot satisfy the quota.

Read-only. Nothing here publishes or changes content.
"""

from __future__ import annotations

from typing import Any, Dict, Iterable, List, Optional

from django.conf import settings
from django.db.models import Count, Q


def quota_enabled() -> bool:
    return bool(getattr(settings, "KB_ASSET_QUOTA_ENABLED", False))


def quota_min() -> int:
    try:
        return max(1, int(getattr(settings, "KB_ASSET_MISCONCEPTION_MIN", 2)))
    except (TypeError, ValueError):
        return 2


def concept_shortfalls(concept_ids: Optional[Iterable[int]] = None, limit: int = 50) -> List[Dict[str, Any]]:
    """Concepts with fewer approved misconceptions than the minimum, worst first."""
    from api.knowledge.models import Concept

    need = quota_min()
    qs = Concept.objects.all()
    if concept_ids is not None:
        qs = qs.filter(pk__in=list(concept_ids))
    qs = qs.annotate(
        have=Count("assets", filter=Q(assets__kind="misconception", assets__status="approved"))
    ).filter(have__lt=need).order_by("have", "name_en", "id")[:limit]
    return [
        {"concept": c.pk, "name_en": c.name_en, "name_ar": c.name_ar, "have": c.have, "need": need}
        for c in qs
    ]


def course_quota(course) -> Dict[str, Any]:
    """{status: pass|fail|not_run, concepts, shortfalls, need}. not_run when the course maps no concept."""
    from django.contrib.contenttypes.models import ContentType

    from api.knowledge.models import CourseConceptMap

    need = quota_min()
    ids = list(
        CourseConceptMap.objects.filter(
            content_type=ContentType.objects.get_for_model(course), object_id=course.pk
        ).values_list("concept_id", flat=True).distinct()
    )
    if not ids:
        return {"status": "not_run", "concepts": 0, "shortfalls": [], "need": need}
    short = concept_shortfalls(ids, limit=len(ids))
    return {
        "status": "fail" if short else "pass",
        "concepts": len(ids),
        "shortfalls": short,
        "need": need,
    }
