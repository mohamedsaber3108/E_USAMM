"""P14 S2 T04 and T06: what the learner sees for the visual practice families.

Pure Python, no Django models, no network. Three families:

* ``chart_read``: a chart drawn from the seeded params. The learner reads a
  number off it. Graded by ``grade_numeric_calc`` (same spec keys), so the
  expected value stays in ``answer_spec`` and is never sent.
* ``diagnosis_logs``: a log text filled from the seeded params. The learner
  picks the cause. Graded by ``grade_mcq_param`` (same spec keys).
* ``design_critique``: labelled boxes on a canvas. The learner marks the boxes
  that hold a flaw. Graded by ``grade_design_critique`` (multi_select rules).

Same seed gives the same chart, log and boxes, because params come from the
seeded generator. A bad spec (a server side fault) raises GraderSpecError.
Learner side builders return only what is safe to show: no expected value,
no ``flawed`` list, no distractor tags.
"""

from __future__ import annotations

from services.practice_generator import (
    ExpressionError,
    SchemaError,
    evaluate_expression,
    render_stem,
)
from services.practice_graders import GraderSpecError, grade_multi_select, parse_number

MAX_POINTS = 12
MAX_SERIES = 3
MAX_LABEL = 40
MAX_LOG_CHARS = 3000
MAX_REGIONS = 12


def _shown(params) -> dict:
    return {k: str(v) for k, v in params.items()}


def _text(raw, params, what, limit=MAX_LABEL) -> str:
    try:
        out = render_stem(raw, _shown(params), what)
    except SchemaError as exc:
        raise GraderSpecError(str(exc)) from None
    if len(out) > limit:
        raise GraderSpecError("%s too long" % what)
    return out


# ---------------------------------------------------------------- chart_read


def build_chart(spec, params) -> dict:
    """``spec["chart"]``: ``{"kind": "bar"|"line", "labels": [...], "series": [{"name", "values": [expr]}]}``.

    Returns ``{"kind", "labels", "series": [{"name", "values": [float]}]}``.
    Each value is a number or an expression over the params.
    """
    if not isinstance(spec, dict) or not isinstance(params, dict):
        raise GraderSpecError("spec and params must be objects")
    chart = spec.get("chart")
    if not isinstance(chart, dict):
        raise GraderSpecError("chart must be an object")
    kind = chart.get("kind", "bar")
    if kind not in ("bar", "line"):
        raise GraderSpecError("chart kind must be bar or line")
    labels = chart.get("labels")
    series = chart.get("series")
    if not isinstance(labels, list) or not 2 <= len(labels) <= MAX_POINTS:
        raise GraderSpecError("chart labels must be a list of 2 to %d" % MAX_POINTS)
    if not isinstance(series, list) or not 1 <= len(series) <= MAX_SERIES:
        raise GraderSpecError("chart series must be a list of 1 to %d" % MAX_SERIES)
    out_series = []
    for s in series:
        if not isinstance(s, dict) or not isinstance(s.get("values"), list) or len(s["values"]) != len(labels):
            raise GraderSpecError("each series needs one value per label")
        values = []
        for v in s["values"]:
            if isinstance(v, bool):
                raise GraderSpecError("chart value must be a number or expression")
            try:
                num = parse_number(v) if isinstance(v, (int, float)) else parse_number(evaluate_expression(v, params))
            except ExpressionError as exc:
                raise GraderSpecError("chart value: %s" % exc) from None
            if num is None:
                raise GraderSpecError("chart value must give a number")
            values.append(float(num))
        out_series.append({"name": _text(s.get("name", "series"), params, "series name"), "values": values})
    return {
        "kind": kind,
        "labels": [_text(str(label), params, "chart label") for label in labels],
        "series": out_series,
    }


# ---------------------------------------------------------------- diagnosis_logs


def build_log(spec, params) -> str:
    """``spec["log"]``: text, or a list of text lines, with ``{slots}``. Returns the filled text."""
    if not isinstance(spec, dict) or not isinstance(params, dict):
        raise GraderSpecError("spec and params must be objects")
    raw = spec.get("log")
    if isinstance(raw, list):
        if not raw or not all(isinstance(x, str) for x in raw):
            raise GraderSpecError("log lines must be text")
        raw = "\n".join(raw)
    if not isinstance(raw, str) or not raw.strip():
        raise GraderSpecError("log must be non-empty text")
    return _text(raw, params, "log", MAX_LOG_CHARS)


# ---------------------------------------------------------------- design_critique


def _regions(spec) -> list:
    if not isinstance(spec, dict):
        raise GraderSpecError("spec must be an object")
    regions = spec.get("regions")
    if not isinstance(regions, list) or not 2 <= len(regions) <= MAX_REGIONS:
        raise GraderSpecError("regions must be a list of 2 to %d" % MAX_REGIONS)
    seen = set()
    for r in regions:
        if not isinstance(r, dict):
            raise GraderSpecError("each region must be an object")
        rid = r.get("id")
        if not isinstance(rid, str) or not rid or len(rid) > 32 or rid in seen:
            raise GraderSpecError("region id must be unique short text")
        seen.add(rid)
        if not isinstance(r.get("label"), str) or not r["label"].strip() or len(r["label"]) > MAX_LABEL:
            raise GraderSpecError("region label must be short text")
        if r.get("label_ar") is not None and (not isinstance(r["label_ar"], str) or len(r["label_ar"]) > MAX_LABEL):
            raise GraderSpecError("region label_ar must be short text")
        box = []
        for name in ("x", "y", "w", "h"):
            v = r.get(name)
            if isinstance(v, bool) or not isinstance(v, (int, float)) or v < 0:
                raise GraderSpecError("region %s must be a number from 0 to 100" % name)
            box.append(v)
        if box[2] <= 0 or box[3] <= 0 or box[0] + box[2] > 100 or box[1] + box[3] > 100:
            raise GraderSpecError("region must sit inside the 100 by 100 canvas")
    flawed = spec.get("flawed")
    if not isinstance(flawed, list) or not flawed or not set(flawed) <= seen:
        raise GraderSpecError("flawed must list region ids")
    return regions


def build_regions(spec, arabic=False) -> list:
    """Boxes to draw: ``[{"id", "label", "x", "y", "w", "h"}]``. Says nothing about which are flawed."""
    return [
        {
            "id": r["id"],
            "label": (r.get("label_ar") if arabic and r.get("label_ar") else r["label"]),
            "x": r["x"], "y": r["y"], "w": r["w"], "h": r["h"],
        }
        for r in _regions(spec)
    ]


def grade_design_critique(spec, submission, include_per_part=False) -> dict:
    """Same rules as ``grade_multi_select``: exact match is full score, picks can be partial."""
    regions = _regions(spec)
    return grade_multi_select(
        {"options": [r["id"] for r in regions], "correct": spec["flawed"]}, submission, include_per_part,
    )
