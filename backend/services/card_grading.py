"""Deterministic card grader (P02 task 2). No LLM, no I/O, no Django.

``grade(card_details, variant, answer)`` returns the A2 feedback shape
without ``mastery_delta``::

    {
      "correct": bool,
      "score": float 0..1,
      "per_option_feedback": [...],   # per-item verdicts, never the key
      "explanation": str | None,      # the card's explanation text
      "next_step": {"type": "continue"|"retry", "target_id": None, "hint": str},
    }

The output never carries an answer key (correct index, order, pairs,
mapping, accepted blanks or error lines). The only author text returned is
``explanation`` and, for ``mcq``, the feedback text of the option the
learner picked.

Errors: ``InvalidCardDetails`` (card fails its schema) and ``InvalidAnswer``
(answer has the wrong shape). Both are ``ValueError``; a view maps
``InvalidAnswer`` to HTTP 400.

shortcut: ``short_answer`` (AI rubric) and ``code_challenge`` are not graded
here; ``predict`` is ungraded by design.
"""

from __future__ import annotations

import unicodedata
from typing import Optional

from services import card_variants as cv

FAMILY = "quiz"
GRADED = ("mcq", "order_steps", "match", "categorize", "fill_blank", "spot_the_error")


class InvalidCardDetails(ValueError):
    pass


class InvalidAnswer(ValueError):
    pass


def _norm_text(s: str, case_sensitive: bool) -> str:
    s = unicodedata.normalize("NFKC", s)
    # drop combining marks (Arabic tashkeel, accents) so typing is forgiving
    s = "".join(ch for ch in unicodedata.normalize("NFD", s) if unicodedata.category(ch) != "Mn")
    s = " ".join(s.split())
    return s if case_sensitive else s.casefold()


def _result(score: float, per_item: list, explanation: Optional[str], hint: str = "") -> dict:
    score = round(max(0.0, min(1.0, score)), 4)
    correct = score >= 1.0
    return {
        "correct": correct,
        "score": score,
        "per_option_feedback": per_item,
        "explanation": explanation if isinstance(explanation, str) and explanation else None,
        "next_step": {
            "type": "continue" if correct else "retry",
            "target_id": None,
            "hint": "" if correct else (hint or "Look at the card again, then try once more."),
        },
    }


def _id_map_answer(answer, ids_from, ids_to, what: str) -> dict:
    if not isinstance(answer, dict):
        raise InvalidAnswer(f"{what} answer must be an object")
    for k, v in answer.items():
        if k not in ids_from or not isinstance(v, str) or v not in ids_to:
            raise InvalidAnswer(f"{what} answer has an unknown id")
    return answer


def _grade_mcq(d, answer):
    if not isinstance(answer, int) or isinstance(answer, bool):
        raise InvalidAnswer("mcq answer must be an option index")
    n = len(d["options"])
    if not 0 <= answer < n:
        raise InvalidAnswer("mcq answer is out of range")
    ok = answer == d["correctAnswer"]
    feedback = cv.normalize_options_feedback(d)[answer]
    # Only the picked option gets text; other entries stay empty so the
    # response does not point at the right option.
    per = [
        {"option": i, "selected": i == answer, "feedback": feedback if i == answer else None}
        for i in range(n)
    ]
    return _result(1.0 if ok else 0.0, per, d.get("explanation"),
                   "Read why your choice does not fit, then pick again.")


def _grade_order_steps(d, answer):
    ids = [it["id"] for it in d["items"]]
    if not isinstance(answer, list) or sorted(map(str, answer)) != sorted(ids) \
            or not all(isinstance(a, str) for a in answer):
        raise InvalidAnswer("order answer must list every item id exactly once")
    key = d["correctOrder"]
    per = [{"id": a, "in_place": a == key[i]} for i, a in enumerate(answer)]
    score = sum(p["in_place"] for p in per) / len(key)
    return _result(score, per, d.get("explanation"),
                   "Check which step must happen before the next one.")


def _grade_map(d, answer, left_ids, right_ids, key, id_name, what):
    given = _id_map_answer(answer, left_ids, right_ids, what)
    per = [{id_name: i, "correct": given.get(i) == key[i]} for i in left_ids if i in given]
    score = sum(p["correct"] for p in per) / len(left_ids)
    return _result(score, per, d.get("explanation"), "Fix the marked items and try again.")


def _grade_match(d, answer):
    return _grade_map(d, answer, [x["id"] for x in d["left"]], [x["id"] for x in d["right"]],
                      d["correctPairs"], "left_id", "match")


def _grade_categorize(d, answer):
    return _grade_map(d, answer, [x["id"] for x in d["items"]],
                      [x["id"] for x in d["categories"]], d["correctMapping"], "item_id",
                      "categorize")


def _grade_fill_blank(d, answer):
    if not isinstance(answer, dict):
        raise InvalidAnswer("fill_blank answer must be an object")
    for k, v in answer.items():
        if k not in d["answers"] or not isinstance(v, str):
            raise InvalidAnswer("fill_blank answer has an unknown blank or a non-text value")
    cs = bool(d.get("caseSensitive", False))
    per = []
    for blank, accepted in d["answers"].items():
        if blank not in answer:
            continue
        got = _norm_text(answer[blank], cs)
        per.append({"blank_id": blank, "correct": any(got == _norm_text(a, cs) for a in accepted)})
    score = sum(p["correct"] for p in per) / len(d["answers"])
    return _result(score, per, d.get("explanation"), "Check the spelling of the marked blanks.")


def _grade_spot_the_error(d, answer):
    n = len(d["lines"])
    if (not isinstance(answer, list)
            or not all(isinstance(i, int) and not isinstance(i, bool) and 0 <= i < n
                       for i in answer)
            or len(set(answer)) != len(answer)):
        raise InvalidAnswer("spot_the_error answer must be unique line indexes")
    errors = set(d["errorIndexes"])
    picked = set(answer)
    hits = len(picked & errors)
    wrong = len(picked - errors)
    score = max(0, hits - wrong) / len(errors)
    per = [{"index": i, "selected": True, "correct": i in errors} for i in sorted(picked)]
    return _result(score, per, d.get("explanation"),
                   "Read each line slowly and ask what it really does.")


_GRADERS = {
    "mcq": _grade_mcq,
    "order_steps": _grade_order_steps,
    "match": _grade_match,
    "categorize": _grade_categorize,
    "fill_blank": _grade_fill_blank,
    "spot_the_error": _grade_spot_the_error,
}


def grade(card_details, variant: Optional[str], answer) -> dict:
    """Grade one answer for a quiz card. ``variant`` blank means ``mcq``."""
    try:
        name = cv.resolve_variant(FAMILY, variant)
    except ValueError as exc:
        raise InvalidCardDetails(str(exc)) from exc
    if name not in _GRADERS:
        raise InvalidCardDetails(f"variant {name!r} is not graded by the server grader")
    errors = cv.validate_details(FAMILY, name, card_details)
    if errors:
        raise InvalidCardDetails("; ".join(errors))
    return _GRADERS[name](card_details, answer)
