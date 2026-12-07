"""P14 T13: Elo rating of learners and items, and calibration stats (ADR-P14-004).

Pure functions first (``expected``, ``k_for``, ``new_rating``), then the DB
functions that use them.

* Learner rating: one per (user, concept). Item rating: one per template, in
  ``ItemStats``. Both start at 1000 (setting ``PRACTICE_ELO_START``).
* K is 32 and falls to 16 after 30 attempts (``PRACTICE_ELO_K``,
  ``PRACTICE_ELO_K_LATE``, ``PRACTICE_ELO_K_AFTER``).
* ``record_attempt`` is called for the FIRST graded attempt of an instance
  only (the caller checks), with success = correct and no revealed solution.
  A template with no concepts changes the item rating only: a learner rating
  needs a concept.
* ``learner_rating_for`` gives a template's learner rating: the mean over its
  concepts that the learner has a row for, or None.
* ``calibrate`` recomputes ``ItemStats`` numbers from the attempt rows. It is
  idempotent (same rows, same numbers). It flags ``needs_review`` and never
  retires anything.

Mastery is not written here (plan T14 and P02).

shortcut: the item rating starts at 1000 for every template, not from template
features (steps, concepts, bloom). Add a feature-based start when real attempts
show the 1000 start is far off.
"""

from __future__ import annotations

from django.conf import settings
from django.db import transaction
from django.utils import timezone

STATE_PREFIX = "state:"
P_LOW_FLAG = 0.15
P_HIGH_FLAG = 0.97
HINT_RATE_FLAG = 0.6


def _num(name, default, cast=float):
    try:
        return cast(getattr(settings, name, default))
    except (TypeError, ValueError):
        return default


def start_rating():
    return _num("PRACTICE_ELO_START", 1000.0)


def expected(r_learner, r_item):
    """Chance that the learner beats the item."""
    return 1.0 / (1.0 + 10 ** ((r_item - r_learner) / 400.0))


def k_for(attempts):
    if attempts >= _num("PRACTICE_ELO_K_AFTER", 30, int):
        return _num("PRACTICE_ELO_K_LATE", 16.0)
    return _num("PRACTICE_ELO_K", 32.0)


def new_rating(rating, attempts, exp, score):
    """``score`` is 1 for a win, 0 for a loss."""
    return rating + k_for(attempts) * (score - exp)


def adaptive_enabled():
    return str(getattr(settings, "PRACTICE_ADAPTIVE", "1")).strip().lower() not in ("0", "false", "off", "no", "")


def _item_stats(template):
    from api.practice.models import ItemStats

    stats, _ = ItemStats.objects.get_or_create(template=template, defaults={"rating": start_rating()})
    return ItemStats.objects.select_for_update().get(pk=stats.pk)


def record_attempt(user, template, success):
    """Update the item rating and the learner rating of each concept. Call inside a transaction.

    Does nothing when PRACTICE_ADAPTIVE is off. Returns the number of concept rows updated.
    """
    from api.practice.models import LearnerSkillRating

    if not adaptive_enabled():
        return 0
    score = 1.0 if success else 0.0
    stats = _item_stats(template)
    concept_ids = list(template.concepts.values_list("pk", flat=True))
    rows = []
    for cid in sorted(concept_ids):
        row, _ = LearnerSkillRating.objects.get_or_create(user=user, concept_id=cid, defaults={"rating": start_rating()})
        rows.append(LearnerSkillRating.objects.select_for_update().get(pk=row.pk))
    item_before = stats.rating
    learner_mean = sum(r.rating for r in rows) / len(rows) if rows else None
    for r in rows:
        r.rating = new_rating(r.rating, r.attempts, expected(r.rating, item_before), score)
        r.attempts += 1
        r.save(update_fields=["rating", "attempts", "updated_at"])
    if learner_mean is not None:
        # the item moves the opposite way: if the learner won, the item was easier than rated
        stats.rating = new_rating(item_before, stats.rating_attempts, expected(item_before, learner_mean), 1.0 - score)
        stats.rating_attempts += 1
        stats.save(update_fields=["rating", "rating_attempts", "updated_at"])
    return len(rows)


def learner_rating_for(ratings_by_concept, concept_ids):
    """Mean rating over the template's concepts the learner has, or None."""
    have = [ratings_by_concept[c] for c in concept_ids if c in ratings_by_concept]
    return sum(have) / len(have) if have else None


def predicted_success(learner_rating, item_rating):
    return expected(learner_rating, item_rating)


@transaction.atomic
def calibrate(min_attempts=None):
    """Recompute ItemStats numbers from attempt rows. Returns {"templates": n, "flagged": m}."""
    from api.practice.models import ItemTemplate, PracticeAttemptV2

    if min_attempts is None:
        min_attempts = _num("PRACTICE_CALIBRATE_MIN", 20, int)
    rows = (
        PracticeAttemptV2.objects.exclude(idempotency_key__startswith=STATE_PREFIX)
        .values_list("instance__template_id", "correct", "hints_used", "time_spent_ms")
    )
    agg = {}
    for tid, correct, hints, spent in rows:
        a = agg.setdefault(tid, [0, 0, 0, 0, 0])  # n, correct, hinted, time_sum, time_n
        a[0] += 1
        a[1] += 1 if correct else 0
        a[2] += 1 if hints else 0
        if spent:
            a[3] += spent
            a[4] += 1
    now = timezone.now()
    flagged = 0
    for t in ItemTemplate.objects.all():
        n, ok, hinted, tsum, tn = agg.get(t.pk, [0, 0, 0, 0, 0])
        stats = _item_stats(t)
        stats.attempts = n
        stats.p_correct = ok / n if n else 0.0
        stats.hint_rate = hinted / n if n else 0.0
        stats.avg_time_ms = tsum // tn if tn else 0
        stats.needs_review = bool(
            n >= min_attempts
            and (stats.p_correct < P_LOW_FLAG or stats.p_correct > P_HIGH_FLAG or stats.hint_rate > HINT_RATE_FLAG)
        )
        stats.last_calibrated = now
        stats.save()
        flagged += 1 if stats.needs_review else 0
    return {"templates": ItemTemplate.objects.count(), "flagged": flagged}
