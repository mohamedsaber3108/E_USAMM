"""Shadow write of hint-weighted mastery (P27-04a). Used only while HINT_WEIGHTS_MODE is "shadow".

The real ConceptMastery row is never changed here. The weighted value is rebuilt from the real row's
`recent` list with each attempt's hint weight multiplied in, and stored in ConceptMasteryShadow.
Nothing reads the shadow table to decide anything.
"""

from services import concept_mastery


def weighted_p(recent, weights, cfg=None):
    """Mastery p from `recent` (oldest first) with weights {str(attempt id): hint weight} multiplied in."""
    entries = []
    for item in recent or []:
        entry = dict(item)
        w = weights.get(str(item["id"]), 1.0)
        entry["weight"] = float(entry.get("weight", 1.0)) * float(w)
        entries.append(entry)
    return concept_mastery.compute(list(reversed(entries)), cfg)


def write_shadow(user, concept, attempt_id, hint_weight):
    """Call inside the attempt transaction, after the real record_attempt. Returns the shadow row."""
    from api.learning.models import ConceptMastery, ConceptMasteryShadow

    real = ConceptMastery.objects.filter(user=user, concept=concept).first()
    if real is None:
        return None
    row, _ = ConceptMasteryShadow.objects.select_for_update().get_or_create(user=user, concept=concept)
    weights = dict(row.weights or {})
    weights.setdefault(str(attempt_id), float(hint_weight))
    keep = {str(i["id"]) for i in (real.recent or [])}
    row.weights = {k: v for k, v in weights.items() if k in keep}
    result = weighted_p(real.recent, row.weights)
    row.p_mastery_old = real.p_mastery
    row.p_mastery_weighted = result["p"]
    row.n = result["n"]
    row.save()
    return row
