"""FSRS scheduling (J02 / P27-02). The only module that imports `fsrs` (py-fsrs, MIT, no optimizer extra).

Pure functions. The caller passes `now`; nothing here reads the clock, the database or a setting.
Fuzzing is off so the same input always gives the same date. Default FSRS-6 weights; fitting is out of scope.
A card state is a plain dict: state, step, stability, difficulty, due, last_review.
"""

from datetime import timezone

from fsrs import Card, Rating, Scheduler, State

RATINGS = (1, 2, 3, 4)  # again, hard, good, easy

_SCHEDULER = Scheduler(enable_fuzzing=False)


def _aware(value):
    return value if value is None or value.tzinfo else value.replace(tzinfo=timezone.utc)


def new_state(now):
    """State of a card that was never reviewed: learning, due now."""
    return {
        "state": int(State.Learning), "step": 0, "stability": None, "difficulty": None,
        "due": now, "last_review": None,
    }


def review(card_state, rating, now):
    """Apply one rating (1 to 4) at `now`. Returns the new state dict. Raises ValueError for a bad rating."""
    if isinstance(rating, bool) or rating not in RATINGS:
        raise ValueError("rating must be 1, 2, 3 or 4")
    card = Card(
        state=State(card_state["state"]), step=card_state.get("step"),
        stability=card_state.get("stability"), difficulty=card_state.get("difficulty"),
        due=_aware(card_state["due"]), last_review=_aware(card_state.get("last_review")),
    )
    updated, _log = _SCHEDULER.review_card(card, Rating(rating), review_datetime=_aware(now))
    return {
        "state": int(updated.state), "step": updated.step, "stability": updated.stability,
        "difficulty": updated.difficulty, "due": updated.due, "last_review": updated.last_review,
    }
