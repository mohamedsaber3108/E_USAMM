"""Hint ladder reading and counting (P27-04a).

A ladder lives in Card.details: "hints" (a list of up to MAX_HINTS entries) and optional "worked_step".
Each entry is {"text", "text_ar", "status", "reviewed_by"}. Only entries with status "approved" AND a
reviewed_by value are ever served. Draft or unreviewed entries are skipped, so AI drafts stay private.

The level a learner is on is counted by the server: the number of HintUse rows for that user and card
newer than the learner's last CardAttempt on the card, capped at the ladder length.
"""

MAX_HINTS = 3


def _approved(entry):
    return (
        isinstance(entry, dict)
        and entry.get("status") == "approved"
        and bool(entry.get("reviewed_by"))
        and isinstance(entry.get("text"), str)
        and bool(entry["text"].strip())
    )


def _public(kind, entry):
    ar = entry.get("text_ar")
    if isinstance(ar, str) and ar.strip():
        return {"kind": kind, "text": entry["text"], "text_ar": ar, "text_ar_is_fallback": False}
    # Empty Arabic text: serve the EN text and say so, so the page never shows a blank hint.
    return {"kind": kind, "text": entry["text"], "text_ar": entry["text"], "text_ar_is_fallback": True}


def ladder(card):
    """Served steps in order: up to MAX_HINTS approved hints, then the approved worked step, if any."""
    details = card.details if isinstance(card.details, dict) else {}
    hints = details.get("hints")
    steps = []
    if isinstance(hints, list):
        steps = [_public("hint", h) for h in hints[: MAX_HINTS * 3] if _approved(h)][:MAX_HINTS]
    worked = details.get("worked_step")
    if _approved(worked):
        steps.append(_public("worked_step", worked))
    return steps


def used_count(user, card):
    """HintUse rows for this user and card since the last attempt on it (0 when never attempted before)."""
    from api.courses.models import CardAttempt
    from api.learning.models import HintUse

    last = (
        CardAttempt.objects.filter(enrollment__user=user, card=card)
        .order_by("-created_at", "-id").values_list("created_at", flat=True).first()
    )
    rows = HintUse.objects.filter(user=user, card=card)
    if last is not None:
        rows = rows.filter(created_at__gt=last)
    return rows.count()


def level_and_worked(user, card):
    """(level, worked) for an attempt made now: level 0 to len(ladder), worked True when it is the worked step."""
    steps = ladder(card)
    level = min(used_count(user, card), len(steps))
    return level, bool(level) and steps[level - 1]["kind"] == "worked_step"
