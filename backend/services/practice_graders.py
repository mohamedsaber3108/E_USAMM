"""P14 T4: deterministic practice graders (ADR-P14-003).

Pure Python: no LLM, no network, no Django models. Four families:
``mcq_param``, ``multi_select``, ``numeric_calc`` and ``code_trace`` (T15).

Every grader returns ``{correct, score, per_part, feedback_key}``. It never
returns the key: no expected value, no correct option, no tolerance, no
distractor tag. ``score`` is an int from 0 to 100. A bad learner submission
never raises; it returns ``feedback_key`` ``bad_shape``, ``empty`` or
``too_large``. A bad template spec (server side fault) raises GraderSpecError.

The ``mcq_param`` shuffle seed stays server-side. It is never sent to the
learner: the caller sends only ``build_mcq_options`` output (shown position and
text) and keeps the seed with the attempt record.

``multi_select`` hides per-option correctness by default (``per_part`` is
``{}``). A caller must pass ``include_per_part=True`` to get it, and that must
only be for staff or after a reveal, because per-option marks over retries
reveal the whole key.

Integer inputs over MAX_INT_BITS bits (about 100 digits) are refused with
``too_large`` before any conversion to text, because Python raises ValueError
when it converts a 4300 digit int to text.

shortcut: numeric text parsing guesses one comma as a decimal comma ("1,5" is
1.5). Upgrade to a locale-aware parser if thousands-only input is needed.
"""

from __future__ import annotations

import random
import re
from decimal import Decimal, InvalidOperation

from services.practice_generator import (
    ExpressionError,
    SchemaError,
    evaluate_expression,
    render_stem,
)

MAX_INPUT_CHARS = 64
MAX_SELECTED = 50
MAX_OPTIONS = 50
MAX_TEXT = 500
MAX_INT_BITS = 332  # about 100 decimal digits

_ARABIC_DIGITS = {ord(c): str(i) for i, c in enumerate("٠١٢٣٤٥٦٧٨٩")}
_ARABIC_DIGITS.update({ord(c): str(i) for i, c in enumerate("۰۱۲۳۴۵۶۷۸۹")})
_NUM_RE = re.compile(r"^[+-]?(\d+(\.\d*)?|\.\d+)$")


class GraderSpecError(ValueError):
    """The template answer_spec is malformed (a server side fault)."""


def _result(correct, score, per_part, feedback_key) -> dict:
    return {
        "correct": bool(correct),
        "score": int(score),
        "per_part": per_part,
        "feedback_key": feedback_key,
    }


def _bad(feedback_key="bad_shape") -> dict:
    return _result(False, 0, {}, feedback_key)


def _is_int(v) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def _huge_int(v) -> bool:
    return _is_int(v) and v.bit_length() > MAX_INT_BITS


# ---------------------------------------------------------------- mcq_param


def _mcq_texts(spec, params) -> list:
    """Rendered texts, correct one first. Raises GraderSpecError on a bad spec."""
    if not isinstance(spec, dict) or not isinstance(params, dict):
        raise GraderSpecError("spec and params must be objects")
    correct = spec.get("correct")
    distractors = spec.get("distractors")
    if not isinstance(distractors, list) or not 1 <= len(distractors) < MAX_OPTIONS:
        raise GraderSpecError("distractors must be a short non-empty list")
    shown = {k: str(v) for k, v in params.items()}
    raw = [correct] + [d.get("text") if isinstance(d, dict) else d for d in distractors]
    try:
        texts = [render_stem(t, shown, "option") for t in raw]
    except SchemaError as exc:
        raise GraderSpecError(str(exc)) from None
    if any(len(t) > MAX_TEXT for t in texts):
        raise GraderSpecError("option text too long")
    if len({t.strip() for t in texts}) != len(texts):
        raise GraderSpecError("two options render to the same text")
    return texts


def _mcq_order(n, seed) -> list:
    """Shuffled positions of option indexes 0..n-1 (0 is the correct one)."""
    order = list(range(n))
    if not isinstance(seed, int) or isinstance(seed, bool):
        raise GraderSpecError("seed must be an integer")
    random.Random(seed).shuffle(order)
    return order


def build_mcq_options(spec, params, seed) -> list:
    """Options to show: ``[{"id": 0, "text": ...}, ...]`` in seeded order.

    The list does not say which option is right. ``id`` is the shown position.
    """
    texts = _mcq_texts(spec, params)
    return [{"id": pos, "text": texts[idx]} for pos, idx in enumerate(_mcq_order(len(texts), seed))]


def grade_mcq_param(spec, params, seed, submission) -> dict:
    """``submission`` is ``{"choice": <option id>}``."""
    texts = _mcq_texts(spec, params)
    order = _mcq_order(len(texts), seed)
    if not isinstance(submission, dict):
        return _bad()
    choice = submission.get("choice")
    if choice is None or choice == "":
        return _bad("empty")
    if isinstance(choice, str):
        if len(choice) > 6:
            return _bad("too_large")
        if not choice.strip().isdigit():
            return _bad()
        choice = int(choice.strip())
    if _huge_int(choice):
        return _bad("too_large")
    if not _is_int(choice) or not 0 <= choice < len(order):
        return _bad()
    ok = order[choice] == 0
    return _result(ok, 100 if ok else 0, {"choice": ok}, "correct" if ok else "incorrect")


# ---------------------------------------------------------------- multi_select


def _ids(value, what) -> list:
    if not isinstance(value, list) or not 1 <= len(value) <= MAX_OPTIONS:
        raise GraderSpecError("%s must be a short non-empty list" % what)
    for v in value:
        if not isinstance(v, (str, int)) or isinstance(v, bool) or len(str(v)) > MAX_INPUT_CHARS:
            raise GraderSpecError("%s holds a bad id" % what)
    out = [str(v) for v in value]
    if len(set(out)) != len(out):
        raise GraderSpecError("%s holds a duplicate id" % what)
    return out


def grade_multi_select(spec, submission, include_per_part=False) -> dict:
    """``spec``: ``{"options": [ids], "correct": [ids]}``.

    ``submission``: ``{"selected": [ids]}``. Score is full only for an exact
    match. Otherwise score = (right picks - wrong picks) / right total, floor 0,
    and ``correct`` is False.

    ``per_part`` is ``{}`` by default so the learner result carries no
    per-option correctness (it would reveal the key over retries). With
    ``include_per_part=True`` it maps each option id to True when the learner
    handled it right. Use that only for staff or after a reveal.
    """
    if not isinstance(spec, dict):
        raise GraderSpecError("spec must be an object")
    options = _ids(spec.get("options"), "options")
    right = set(_ids(spec.get("correct"), "correct"))
    if not right <= set(options):
        raise GraderSpecError("correct ids must be options")
    if not isinstance(submission, dict):
        return _bad()
    selected = submission.get("selected")
    if not isinstance(selected, list):
        return _bad()
    if len(selected) > MAX_SELECTED:
        return _bad("too_large")
    if not selected:
        return _bad("empty")
    picked = set()
    for v in selected:
        if not isinstance(v, (str, int)) or isinstance(v, bool):
            return _bad()
        if _huge_int(v) or len(str(v)) > MAX_INPUT_CHARS:
            return _bad("too_large")
        picked.add(str(v))
    if not picked <= set(options):
        return _bad()
    per_part = {o: ((o in picked) == (o in right)) for o in options} if include_per_part else {}
    if picked == right:
        return _result(True, 100, per_part, "correct")
    hits = len(picked & right)
    misses = len(picked - right)
    score = max(0, hits - misses) * 100 // len(right)
    return _result(False, score, per_part, "partial" if score > 0 else "incorrect")


# ---------------------------------------------------------------- numeric_calc


def parse_number(text):
    """Text or number to Decimal, or None. Accepts Arabic-Indic digits and a decimal comma."""
    if isinstance(text, bool):
        return None
    if _huge_int(text):
        return None
    if isinstance(text, (int, float)):
        try:
            d = Decimal(str(text))
        except InvalidOperation:
            return None
        return d if d.is_finite() else None
    if not isinstance(text, str) or len(text) > MAX_INPUT_CHARS:
        return None
    s = text.translate(_ARABIC_DIGITS).replace("٫", ".").replace("٬", ",").replace("−", "-")
    s = re.sub(r"[\s\u00a0\u202f']", "", s)
    if "," in s and "." in s:
        # the separator that comes last is the decimal mark
        if s.rfind(",") > s.rfind("."):
            s = s.replace(".", "").replace(",", ".")
        else:
            s = s.replace(",", "")
    elif s.count(",") == 1:
        s = s.replace(",", ".")
    else:
        s = s.replace(",", "")
    if not _NUM_RE.match(s):
        return None
    try:
        return Decimal(s)
    except InvalidOperation:
        return None


def _tol(spec, name) -> Decimal:
    v = spec.get(name, 0)
    if isinstance(v, bool) or not isinstance(v, (int, float, str)):
        raise GraderSpecError("tolerance.%s must be a number" % name)
    d = parse_number(v)
    if d is None or d < 0:
        raise GraderSpecError("tolerance.%s must be a number of 0 or more" % name)
    return d


def _norm_unit(u) -> str:
    return re.sub(r"\s+", "", str(u)).casefold()


def grade_numeric_calc(spec, params, submission) -> dict:
    """``spec``: ``{"expression", "tolerance": {"abs", "rel"}, "unit"}``.

    ``submission``: ``{"value": text or number, "unit": text}``. The value is
    right when it is within the absolute OR the relative tolerance (both default
    to 0, so exact). If the spec has a unit, a missing or wrong unit gives a
    score of 50 and ``correct`` False.
    """
    if not isinstance(spec, dict) or not isinstance(params, dict):
        raise GraderSpecError("spec and params must be objects")
    tol = spec.get("tolerance") or {}
    if not isinstance(tol, dict):
        raise GraderSpecError("tolerance must be an object")
    tol_abs, tol_rel = _tol(tol, "abs"), _tol(tol, "rel")
    unit = spec.get("unit")
    if unit is not None and (not isinstance(unit, str) or not unit.strip() or len(unit) > 32):
        raise GraderSpecError("unit must be short text")
    try:
        expected = evaluate_expression(spec.get("expression"), params)
    except ExpressionError as exc:
        raise GraderSpecError("expression: %s" % exc) from None
    expected = parse_number(expected)
    if expected is None:
        raise GraderSpecError("expression must give a number")

    if not isinstance(submission, dict):
        return _bad()
    raw = submission.get("value")
    if raw is None or (isinstance(raw, str) and not raw.strip()):
        return _bad("empty")
    if _huge_int(raw) or (isinstance(raw, str) and len(raw) > MAX_INPUT_CHARS):
        return _bad("too_large")
    got = parse_number(raw)
    if got is None:
        return _bad()
    value_ok = abs(got - expected) <= max(tol_abs, tol_rel * abs(expected))
    per_part = {"value": value_ok}
    unit_ok = True
    if unit is not None:
        sub_unit = submission.get("unit")
        if sub_unit is not None and not isinstance(sub_unit, str):
            return _bad()
        if isinstance(sub_unit, str) and len(sub_unit) > MAX_INPUT_CHARS:
            return _bad("too_large")
        unit_ok = sub_unit is not None and _norm_unit(sub_unit) == _norm_unit(unit)
        per_part["unit"] = unit_ok
    if value_ok and unit_ok:
        return _result(True, 100, per_part, "correct")
    if value_ok:
        return _result(False, 50, per_part, "unit_wrong")
    return _result(False, 0, per_part, "incorrect")


# ---------------------------------------------------------------- code_trace (P14 T15)

MAX_TRACE_CHARS = 2000


def normalize_trace(text, mode="lines") -> str:
    """Whitespace rules for a typed program output (ADR-P14-001, plan T15).

    ``lines`` (default): line endings become ``\\n``; trailing spaces and tabs on
    each line are dropped; blank lines at the start and end are dropped. Spaces
    inside a line, leading indentation, blank lines in the middle, and letter
    case all stay significant.
    ``collapse``: every run of whitespace becomes one space and the ends are
    trimmed, for answers where only the words matter.
    """
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    if mode == "collapse":
        return " ".join(text.split())
    return "\n".join(line.rstrip(" \t") for line in text.split("\n")).strip("\n")


def grade_code_trace(spec, params, submission) -> dict:
    """``spec``: ``{"expected": text with {slots}, "whitespace": "lines" | "collapse"}``.

    ``submission``: ``{"output": text}``. Exact match after ``normalize_trace``.
    The expected text is never returned. No code is run: the learner types what
    the program prints, and the server compares text.

    shortcut: the expected output can fill ``{slots}`` from the params but cannot
    compute values. Add an expression list when a pilot needs a computed trace.
    """
    if not isinstance(spec, dict) or not isinstance(params, dict):
        raise GraderSpecError("spec and params must be objects")
    mode = spec.get("whitespace", "lines")
    if mode not in ("lines", "collapse"):
        raise GraderSpecError("whitespace must be lines or collapse")
    raw = spec.get("expected")
    if not isinstance(raw, str) or not raw.strip():
        raise GraderSpecError("expected must be non-empty text")
    try:
        expected = render_stem(raw, {k: str(v) for k, v in params.items()}, "expected")
    except SchemaError as exc:
        raise GraderSpecError(str(exc)) from None
    if len(expected) > MAX_TRACE_CHARS:
        raise GraderSpecError("expected output too long")
    if not isinstance(submission, dict):
        return _bad()
    out = submission.get("output")
    if out is None:
        return _bad()
    if not isinstance(out, str):
        return _bad()
    if len(out) > MAX_TRACE_CHARS:
        return _bad("too_large")
    if not out.strip():
        return _bad("empty")
    ok = normalize_trace(out, mode) == normalize_trace(expected, mode)
    return _result(ok, 100 if ok else 0, {"output": ok}, "correct" if ok else "incorrect")
