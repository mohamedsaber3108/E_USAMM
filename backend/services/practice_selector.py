"""P14 adaptive daily drill: pick templates by the learner's recent results (ADR-P14-004).

Pure Python: no Django, no database. The caller passes plain data.

The ADR wants a rating per learner and concept and a nearest-to-0.78 pick inside
the 0.70 to 0.85 band, with no repeat inside the last N items and an interleave
of related material. The Elo ratings (plan T13, ``services/practice_rating.py``) give the chance of
success when the learner has a rating on the template's concepts; ``select``
takes them as ``predicted``. Without a rating (no concept, or no attempts yet)
this module estimates it from the learner's own recent attempts, and applies
the same selection rule:

* ``predict``: recent success on the template, shrunk toward the learner's
  recent success on the same family, shrunk toward the target (0.78) when
  there is no history. A revealed solution counts as a miss.
* ``select``: greedy. Cost = distance of the predicted success from 0.78, so a
  pick inside the 0.70 to 0.85 band wins when one exists. Templates in
  ``recent_codes`` (the last N items) are skipped unless nothing else is left.
  A pick in the same family (+0.05) or sharing a concept (+0.03) with the
  previous pick costs more, which interleaves. Ties go to a template never seen,
  then the one seen longest ago (``last_seen`` is a number, e.g. epoch seconds),
  then a stable hash of ``seed_key``, so one learner and day give one list.

shortcut: no FSRS due items yet (P03). They join ``select`` when the scheduler ships.
"""

from __future__ import annotations

import hashlib

TARGET = 0.78
BAND_LOW = 0.70
BAND_HIGH = 0.85
PRIOR_WEIGHT = 2  # pseudo attempts that pull a small sample toward its prior
TEMPLATE_WINDOW = 5  # recent attempts used per template
FAMILY_WINDOW = 20  # recent attempts used per family
FAMILY_PENALTY = 0.05
CONCEPT_PENALTY = 0.03


def _shrunk(results, prior):
    """``results``: list of 1/0, newest first. Mean pulled toward ``prior``."""
    n = len(results)
    return (sum(results) + prior * PRIOR_WEIGHT) / (n + PRIOR_WEIGHT)


def predict(template_results, family_results):
    """Chance this learner succeeds on a template. Returns (p, known)."""
    family_p = _shrunk(family_results[:FAMILY_WINDOW], TARGET)
    own = template_results[:TEMPLATE_WINDOW]
    return _shrunk(own, family_p), bool(own)


def reason_for(p, known):
    if not known:
        return "new"
    if p < BAND_LOW:
        return "needs_practice"
    if p > BAND_HIGH:
        return "stretch"
    return "in_band"


def _tie(seed_key, code):
    return hashlib.sha256(("%s|%s" % (seed_key, code)).encode("utf-8")).hexdigest()


def select(candidates, template_results, family_results, recent_codes, size, seed_key, predicted=None):
    """Return up to ``size`` picks: ``[{"code", "reason", "p"}]``.

    ``predicted``: ``{code: p}`` from Elo ratings (plan T13). A code in it uses that
    chance of success; any other code uses the recent-attempts estimate (fallback).

    ``candidates``: ``[{"code", "family", "concepts": set, "last_seen": sortable or None}]``.
    ``template_results``: ``{code: [1/0 newest first]}``.
    ``family_results``: ``{family: [1/0 newest first]}``.
    ``recent_codes``: template codes served lately, newest first.
    """
    window = recent_codes
    picked = []
    left = list(candidates)
    while left and len(picked) < size:
        fresh = [c for c in left if c["code"] not in window] or left
        prev = picked[-1] if picked else None
        best = None
        for c in fresh:
            p, known = predict(template_results.get(c["code"], []), family_results.get(c["family"], []))
            if predicted and c["code"] in predicted:
                p = predicted[c["code"]]
            cost = abs(p - TARGET)
            if prev is not None:
                if prev["family"] == c["family"]:
                    cost += FAMILY_PENALTY
                if prev["concepts"] & c["concepts"]:
                    cost += CONCEPT_PENALTY
            order = (round(cost, 6), c["last_seen"] is not None, c["last_seen"] or 0, _tie(seed_key, c["code"]))
            if best is None or order < best[0]:
                best = (order, c, p, known)
        _, c, p, known = best
        picked.append({**c, "p": p, "known": known})
        left = [x for x in left if x["code"] != c["code"]]
        window = [c["code"]] + list(window)
    return [{"code": c["code"], "reason": reason_for(c["p"], c["known"]), "p": round(c["p"], 3)} for c in picked]
