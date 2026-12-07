"""P02: Module Mastery Check. Builds the item set, grades it on the server, plans remediation.

Items are the module's active quiz cards that the server grader can grade (card_grading).
A scenario item is a quiz card whose details carry "scenario": true (server-side marker only;
the learner view gets a plain is_scenario flag). Interleaved: items are taken round-robin across
concepts (or across lessons when a card has no concept).

Retry rule: cards used by earlier checks of the same enrollment and module go to the back of the
queue, so a retry uses different items whenever the pool is big enough.
shortcut: when the pool has fewer than 2x MIN_ITEMS fresh cards, a retry reuses the least-used cards.
shortcut: passing is recorded on ModuleMasteryCheck only; it does not lock or unlock lessons yet.
"""

import random

from django.conf import settings

from services import card_grading, card_variants

# shortcut: only variants the learner player has a renderer for (components/cards/registry.ts);
# add a variant here when its renderer lands.
PLAYER_VARIANTS = frozenset({"mcq", "order_steps", "match"})
MIN_ITEMS = 8
MAX_ITEMS = 12
DEFAULT_ITEMS = 10
REMEDIATION_VARIANTS = 3
MAX_BODY_BYTES = 64 * 1024


class NotEnoughItems(Exception):
    """The module has too few gradable cards, or none is a scenario item."""

    def __init__(self, code):
        super().__init__(code)
        self.code = code


def enabled():
    return bool(getattr(settings, "MASTERY_CHECK_ENABLED", False))


def item_count():
    n = getattr(settings, "MASTERY_CHECK_ITEMS", DEFAULT_ITEMS)
    return max(MIN_ITEMS, min(MAX_ITEMS, int(n)))


def threshold_for(module, course):
    value = module.mastery_threshold
    return course.mastery_threshold if value is None else value


def is_scenario(card):
    return isinstance(card.details, dict) and card.details.get("scenario") is True


def group_key(card):
    return ("c", card.concept_id) if card.concept_id else ("l", card.lesson_id)


def is_gradable(card):
    if card.card_type != "quiz":
        return False
    try:
        name = card_variants.resolve_variant("quiz", card.variant)
    except ValueError:
        return False
    if name not in PLAYER_VARIANTS or name not in card_grading._GRADERS:
        return False
    return not card_variants.validate_details("quiz", name, card.details)


def module_pool(module):
    from api.courses.models import Card

    cards = (
        Card.objects.filter(is_active=True, lesson__module=module, lesson__active=True, card_type="quiz")
        .select_related("concept").order_by("order", "id")
    )
    return [c for c in cards if is_gradable(c)]


def _used_counts(enrollment, module):
    counts = {}
    for ids in enrollment.mastery_checks.filter(module=module).values_list("item_ids", flat=True):
        for cid in ids:
            counts[cid] = counts.get(cid, 0) + 1
    return counts


def pick_items(pool, used, rng=None):
    """Choose the cards for a new check. Raises NotEnoughItems."""
    rng = rng or random.Random()
    if len(pool) < MIN_ITEMS:
        raise NotEnoughItems("not_enough_items")
    if not any(is_scenario(c) for c in pool):
        raise NotEnoughItems("no_scenario_item")
    shuffled = pool[:]
    rng.shuffle(shuffled)
    ordered = sorted(shuffled, key=lambda c: used.get(c.id, 0))  # stable: least used first
    n = min(item_count(), len(ordered))
    first = next(c for c in ordered if is_scenario(c))
    chosen = [first]
    queues, spare_scenarios = {}, []
    for c in ordered:
        if c.id == first.id:
            continue
        if is_scenario(c):
            spare_scenarios.append(c)  # kept fresh for a retry; used only when nothing else is left
        else:
            queues.setdefault(group_key(c), []).append(c)
    keys = list(queues)
    rng.shuffle(keys)
    while len(chosen) < n:
        progressed = False
        for key in keys:
            if queues[key] and len(chosen) < n:
                chosen.append(queues[key].pop(0))
                progressed = True
        if not progressed:
            break
    chosen.extend(spare_scenarios[: n - len(chosen)])
    rng.shuffle(chosen)  # the scenario item is not always first
    return chosen


def public_item(card):
    from services.card_public import public_card

    data = public_card(card)
    data["is_scenario"] = is_scenario(card)
    return data


def grade_items(cards, answers):
    """answers: {str(card.id): answer}. Returns [(card, result)]. Raises card_grading.InvalidAnswer.

    A missing answer scores 0 (no result dict).
    """
    out = []
    for card in cards:
        key = str(card.id)
        if key not in answers:
            out.append((card, None))
            continue
        out.append((card, card_grading.grade(card.details, card.variant, answers[key])))
    return out


def weakest_group(graded, user):
    """The group (concept or lesson) with the lowest mean score. Ties: lower mastery, then key."""
    from api.learning.models import ConceptMastery

    sums = {}
    for card, result in graded:
        score = 0.0 if result is None else result["score"]
        s = sums.setdefault(group_key(card), [0.0, 0])
        s[0] += score
        s[1] += 1
    mastery = dict(
        ConceptMastery.objects.filter(
            user=user, concept_id__in=[k[1] for k in sums if k[0] == "c"]
        ).values_list("concept_id", "p_mastery")
    )

    def rank(item):
        key, (total, n) = item
        return (total / n, mastery.get(key[1], 0.0) if key[0] == "c" else 0.0, key[0], key[1] or 0)

    return min(sums.items(), key=rank)[0]


def _brief(card):
    return {"id": card.id, "title": card.title, "title_ar": card.title_ar, "type": card.card_type}


def plan_remediation(module, group, item_ids, used):
    """Cards for the weakest group: an alternative explanation, a worked example, 3 new variants.

    Only ids and titles. The learner opens them with the normal journey card endpoint.
    """
    from api.courses.models import Card

    kind, ident = group
    cards = Card.objects.filter(is_active=True, lesson__module=module, lesson__active=True)
    cards = cards.filter(concept_id=ident) if kind == "c" else cards.filter(lesson_id=ident)
    cards = list(cards.order_by("order", "id"))
    worked = [c for c in cards if c.card_type == "knowledge"
              and (c.variant == "worked_example" or c.phase in ("worked_example", "faded_example"))]
    explain = [c for c in cards if c.card_type == "knowledge" and c not in worked]
    explain.sort(key=lambda c: c.phase != "explain")  # stable: explain-phase cards first
    fresh = [c for c in cards if c.id not in item_ids and is_gradable(c)]
    fresh.sort(key=lambda c: used.get(c.id, 0))
    return {
        "explanation": _brief(explain[0]) if explain else None,
        "worked_example": _brief(worked[0]) if worked else None,
        "variants": [_brief(c) for c in fresh[:REMEDIATION_VARIANTS]],
    }
