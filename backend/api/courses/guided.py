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
        if blocked:
            state.locked.add(cid)
        elif cid not in done:
            blocked = True  # this one is open (the next card); everything after it waits
    return state


def is_locked(card, enrollment, user):
    return card.id in guided_state(card.course, enrollment, user).locked
