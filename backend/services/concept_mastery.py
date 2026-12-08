"""ADR-P02-003: concept mastery rule.

`compute` is a pure function: same input, same output, no database, no model call.
`record_attempt` is the only part that touches the database. It lives here so the
courses app calls a service and never imports `api.learning` at module level.

Rule: last N graded attempts (newest first), weight DECAY**i, p = sum(w*s)/sum(w).
Confidence (ADR-P02-002): wrong with confidence >= HIGH_CONFIDENCE counts 1.5x and sets
the misconception flag; right with confidence 1 counts 0.5x; no confidence counts 1.0x.
Mastered when p >= MASTERED_P and at least MIN_ATTEMPTS attempts are in the window.
A score below 0.5 is "wrong", 0.5 or above is "right".
"""

from django.conf import settings

DEFAULTS = {
    "CONCEPT_MASTERY_WINDOW": 8,
    "CONCEPT_MASTERY_DECAY": 0.8,
    "CONCEPT_MASTERY_THRESHOLD": 0.8,
    "CONCEPT_MASTERY_MIN_ATTEMPTS": 3,
    "CONCEPT_MASTERY_WRONG_CONFIDENT_WEIGHT": 1.5,
    "CONCEPT_MASTERY_RIGHT_UNSURE_WEIGHT": 0.5,
    "CONCEPT_MASTERY_HIGH_CONFIDENCE": 3,
}


def config():
    return {k: getattr(settings, k, v) for k, v in DEFAULTS.items()}


def compute(history_newest_first, cfg=None):
    """history: list of {"id", "score" (0..1), "confidence" (1..4 or None)}, newest first.

    Duplicate ids count once (the newest copy wins). Returns p, mastered, misconception, n.
    """
    cfg = cfg or config()
    seen, window = set(), []
    for item in history_newest_first:
        if item["id"] in seen:
            continue
        seen.add(item["id"])
        window.append(item)
        if len(window) >= cfg["CONCEPT_MASTERY_WINDOW"]:
            break
    if not window:
        return {"p": 0.0, "mastered": False, "misconception": False, "n": 0}
    num = den = 0.0
    misconception = False
    for i, item in enumerate(window):
        score = min(1.0, max(0.0, float(item["score"])))
        conf = item.get("confidence")
        weight = cfg["CONCEPT_MASTERY_DECAY"] ** i
        # Optional per-attempt weight (P14 practice counts less than a graded card). Absent = 1.0.
        weight *= min(1.0, max(0.01, float(item.get("weight", 1.0))))
        if conf is not None:
            if score < 0.5 and conf >= cfg["CONCEPT_MASTERY_HIGH_CONFIDENCE"]:
                weight *= cfg["CONCEPT_MASTERY_WRONG_CONFIDENT_WEIGHT"]
                misconception = True
            elif score >= 0.5 and conf == 1:
                weight *= cfg["CONCEPT_MASTERY_RIGHT_UNSURE_WEIGHT"]
        num += weight * score
        den += weight
    p = num / den
    mastered = p >= cfg["CONCEPT_MASTERY_THRESHOLD"] and len(window) >= cfg["CONCEPT_MASTERY_MIN_ATTEMPTS"]
    return {"p": p, "mastered": mastered, "misconception": misconception, "n": len(window)}


def record_attempt(user, concept, attempt_id, score, confidence=None, weight=1.0):
    """Apply one graded attempt. Returns the mastery_delta dict for the API response.

    Call inside a transaction. A repeated attempt_id changes nothing (delta 0).
    """
    from django.utils import timezone

    from api.learning.models import ConceptMastery

    cfg = config()
    row, _ = ConceptMastery.objects.select_for_update().get_or_create(user=user, concept=concept)
    before = row.p_mastery
    recent = list(row.recent or [])
    if any(item["id"] == attempt_id for item in recent):
        return _delta(concept, before, row, compute(list(reversed(recent)), cfg))
    entry = {"id": attempt_id, "score": float(score), "confidence": confidence}
    if weight != 1.0:
        entry["weight"] = float(weight)
    recent.append(entry)
    recent = recent[-cfg["CONCEPT_MASTERY_WINDOW"]:]  # the 9th attempt drops the oldest
    result = compute(list(reversed(recent)), cfg)
    row.recent = recent
    row.p_mastery = result["p"]
    row.attempts += 1
    row.misconception_flag = result["misconception"]
    row.last_seen = timezone.now()
    row.save()
    return _delta(concept, before, row, result)


def _delta(concept, before, row, result):
    return {
        "concept_id": concept.id,
        "p_before": round(before, 4),
        "p_after": round(row.p_mastery, 4),
        "delta": round(row.p_mastery - before, 4),
        "mastered": result["mastered"],
        "misconception": row.misconception_flag,
        "attempts": row.attempts,
    }
