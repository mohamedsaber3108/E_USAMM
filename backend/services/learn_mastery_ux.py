"""P02 slice 2 helpers for the guided player (flag LEARN_MASTERY_UX_ENABLED, off by default).

No answer keys here: only card ids and a yes/no list. Used by the journey views.
"""

from django.conf import settings

SKIP_P = 0.85  # ADR: concepts at or above this p let the learner skip worked examples


def enabled():
    return bool(getattr(settings, "LEARN_MASTERY_UX_ENABLED", False))


def review_card_id(card):
    """Id of the teaching (knowledge) card for the same concept, in the same course. None if there is none."""
    if not enabled() or card.concept_id is None:
        return None
    from api.courses.models import Card

    qs = Card.objects.filter(
        course_id=card.course_id, concept_id=card.concept_id, card_type="knowledge", is_active=True
    ).exclude(pk=card.pk)
    if card.lesson_id:
        same_lesson = qs.filter(lesson_id=card.lesson_id).order_by("order", "id").values_list("id", flat=True).first()
        if same_lesson:
            return same_lesson
    return qs.order_by("order", "id").values_list("id", flat=True).first()


def optional_card_ids(user, course):
    """Ids of worked-example cards whose concept the learner already knows (p >= SKIP_P)."""
    if not enabled():
        return []
    from api.courses.models import Card
    from api.learning.models import ConceptMastery

    known = ConceptMastery.objects.filter(user=user, p_mastery__gte=SKIP_P, attempts__gt=0).values_list(
        "concept_id", flat=True
    )
    return list(
        Card.objects.filter(
            course=course, is_active=True, phase="worked_example", concept_id__in=list(known)
        ).values_list("id", flat=True)
    )
