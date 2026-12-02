"""Guided learning mode (order 019, O19-3.2b).

Browse mode: every card is open. Guided mode: cards open in order; a card opens
once every earlier active card is completed. The first open card that is not
completed is the learner's "next" card. Staff are never locked (they review content).
"""

from dataclasses import dataclass, field

BROWSE = "browse"
GUIDED = "guided"
MODE_CHOICES = [(BROWSE, "Browse"), (GUIDED, "Guided")]


@dataclass
class GuidedState:
    mode: str
    locked: set = field(default_factory=set)
    next_card_id: int | None = None
    completed: int = 0
    total: int = 0


def guided_state(course, enrollment, user=None):
    """Lock state for one learner. One query for cards, one for progress."""
    from .models import CardProgress

    card_ids = list(course.cards.filter(is_active=True).order_by("order", "id").values_list("id", flat=True))
    done = set()
    if enrollment is not None:
        done = set(
            CardProgress.objects.filter(enrollment=enrollment, is_completed=True, card_id__in=card_ids)
            .values_list("card_id", flat=True)
        )
    state = GuidedState(mode=getattr(course, "learning_mode", BROWSE) or BROWSE,
                        completed=len(done), total=len(card_ids))
    first_open = next((cid for cid in card_ids if cid not in done), None)
    state.next_card_id = first_open
    if state.mode != GUIDED or (user is not None and user.is_staff):
        return state
    blocked = False
    for cid in card_ids:
        if cid in done:
            continue  # a card already done stays open (e.g. the course switched to guided later)
        if blocked:
            state.locked.add(cid)
        else:
            blocked = True  # this one is open (the next card); later cards not done wait
    return state


def all_cards_done(course, enrollment):
    state = guided_state(course, enrollment)
    return state.completed >= state.total  # an empty course has nothing to wait for


def tutor_card(user, course, card_id):
    """The card an AI tutor session may use as context, or None.

    The card must belong to the course, and in guided mode it must not be locked
    for this learner, so the tutor cannot be used to read a locked card.
    """
    from .models import Card, CourseEnrollment

    if not card_id:
        return None
    card = Card.objects.filter(id=card_id, course=course, is_active=True).first()
    if card is None:
        return None
    enrollment = CourseEnrollment.objects.filter(user=user, course=course).first()
    if card.id in guided_state(course, enrollment, user).locked:
        return None
    return card


def is_locked(card, enrollment, user):
    return card.id in guided_state(card.course, enrollment, user).locked
