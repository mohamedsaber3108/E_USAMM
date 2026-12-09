"""Element Kit v2 registry (P23 A2). Pure data and pure validation, no Django, no I/O.

Extends the P17 block contract (services/scene_spec.py). It adds no engine. Each element
is JSON data only (the AI writes data, never code) and must carry EN and AR alt text and a
static fallback caption, so a card still reads when the renderer is missing.

P17_BLOCKS are the 14 blocks of the P17 spec. ELEMENTS_V2 are the new types. Only blocks in
scene_spec.BLOCKS render. FIRST_BATCH (12 elements) and SECOND_BATCH (7) are in BLOCKS and has a frontend renderer
(blocks/registry.json lists them; tests keep both sides equal). A beat of such a block carries
its params in beat["data"], checked by validate_element. The other v2 types are registered for
validation and the richness score only.

shortcut: list items are checked for count only, not item by item; upgrade when each
renderer fixes its item schema. Library names are notes, licences are verified at adoption.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Tuple

from services.scene_spec import _MARKUP_RE, _text_pair

P17_BLOCKS = frozenset({
    "explainer_canvas", "step_diagram", "code_walkthrough", "math_plot", "data_story",
    "what_if_slider", "predict_reveal", "compare_split", "timeline", "hotspot_image",
    "analogy_bridge", "character_moment", "micro_check", "sketchnote_summary",
})

MAX_LIST_ITEMS = 24
MAX_PAIR_LEN = 240
MAX_STR_LEN = 64

# Param kinds: "list" (1..MAX_LIST_ITEMS items), "pair" ({"en","ar"} text), "str" (short text).
LIST, PAIR, STR = "list", "pair", "str"


@dataclass(frozen=True)
class Element:
    id: str
    name_en: str
    name_ar: str
    params: Tuple[Tuple[str, str], ...]  # (param name, kind), all required
    library: str = "in-house"
    heavy: bool = False  # lazy-loaded, only on cards that use it
    interactive: bool = False  # counts as an explorable or interactive element


def _e(id_, en, ar, params, library="in-house", heavy=False, interactive=False):
    return Element(id_, en, ar, tuple(params), library, heavy, interactive)


_ELEMENT_LIST = (
    _e("metric_panel", "Metric panel", "لوحة المؤشرات", [("metrics", LIST)], "Motion"),
    _e("toggle_compare", "Toggle compare", "مقارنة بالتبديل", [("variants", LIST)], "Motion", interactive=True),
    _e("scale_stepper", "Scale stepper", "مُدرّج الحجم", [("levels", LIST)], "Motion + React Flow", interactive=True),
    _e("failure_injector", "Failure injector", "حاقن الأعطال", [("components", LIST)], "React Flow + Motion", interactive=True),
    _e("layered_zoom", "Layered zoom", "تقريب بطبقات", [("levels", LIST)], "Motion", interactive=True),
    _e("decision_tree", "Decision tree", "شجرة قرار", [("nodes", LIST)], "React Flow + dagre", interactive=True),
    _e("tradeoff_matrix", "Trade-off matrix", "مصفوفة المفاضلة", [("options", LIST), ("criteria", LIST)], interactive=True),
    _e("timeline_scrub", "Timeline scrub", "خط زمني قابل للسحب", [("events", LIST)], "Motion", interactive=True),
    _e("annotated_chart", "Annotated chart", "رسم بياني مشروح", [("data", LIST), ("annotations", LIST)], "Recharts"),
    _e("equation_build", "Equation build", "بناء المعادلة", [("terms", LIST)], "KaTeX"),
    _e("code_trace_stepper", "Code trace stepper", "تتبّع الشيفرة خطوة بخطوة", [("steps", LIST)], "Shiki", interactive=True),
    _e("terminal_sim", "Terminal simulation", "محاكاة الطرفية", [("lines", LIST)], "xterm.js", True, True),
    _e("network_graph", "Network graph", "رسم الشبكة", [("nodes", LIST), ("edges", LIST)], "Cytoscape.js", True),
    _e("map_layer", "Map layer", "طبقة الخريطة", [("markers", LIST)], "MapLibre GL", True),
    _e("physics_mini", "Physics mini", "فيزياء مصغّرة", [("bodies", LIST)], "Matter.js", True, True),
    _e("model_3d", "3D model", "نموذج ثلاثي الأبعاد", [("asset", STR)], "three.js", True),
    _e("document_annotate", "Document annotate", "تعليق على وثيقة", [("document", PAIR), ("notes", LIST)], interactive=True),
    _e("conversation_sim", "Conversation simulation", "محاكاة محادثة", [("turns", LIST)], interactive=True),
    _e("persona_card", "Persona card", "بطاقة شخصية", [("persona", PAIR), ("goals", LIST), ("pains", LIST)]),
    _e("framework_builder", "Framework builder", "بنّاء الإطار", [("pieces", LIST)], "dnd-kit", interactive=True),
    _e("self_explanation", "Self explanation", "اشرح بكلماتك", [("prompt", PAIR)], interactive=True),
    _e("confidence_slider", "Confidence slider", "مؤشر الثقة", [("prompt", PAIR)], interactive=True),
    _e("live_poll", "Live poll", "استطلاع مباشر", [("question", PAIR), ("options", LIST)], interactive=True),
    _e("live_quiz", "Live quiz", "اختبار مباشر", [("question", PAIR), ("options", LIST)], interactive=True),
    _e("live_word_cloud", "Live word cloud", "سحابة كلمات مباشرة", [("prompt", PAIR)], interactive=True),
    _e("live_qa", "Live questions", "أسئلة مباشرة", [("prompt", PAIR)], interactive=True),
    _e("source_note", "Source note", "ملاحظة المصدر", [("source", STR)]),
    _e("expert_tip", "Expert tip", "نصيحة خبير", [("text", PAIR)]),
    _e("common_mistake", "Common mistake", "خطأ شائع", [("text", PAIR)]),
)

ELEMENTS_V2: Dict[str, Element] = {e.id: e for e in _ELEMENT_LIST}

assert len(ELEMENTS_V2) == len(_ELEMENT_LIST), "duplicate element id"
assert not (set(ELEMENTS_V2) & P17_BLOCKS), "v2 element clashes with a P17 block"

ALL_ELEMENT_IDS = frozenset(ELEMENTS_V2) | P17_BLOCKS
# P17 blocks the learner acts on (the others only show).
INTERACTIVE_P17 = frozenset({"what_if_slider", "predict_reveal", "micro_check"})
INTERACTIVE_IDS = INTERACTIVE_P17 | {e.id for e in _ELEMENT_LIST if e.interactive}
# Elements that show change, cause, flow, comparison or structure. Callouts and notes do not.
NON_VISUAL_IDS = frozenset({"source_note", "expert_tip", "common_mistake", "confidence_slider",
                            "self_explanation", "persona_card"})


# Item schemas for the first batch of renderers (RQ-028, P23-A2-T2). Installed libraries only.
# An item is "pair" ({"en","ar"} text) or an object: field -> kind. Kinds: pair, str, num,
# strs (list of short text), nums (list of numbers). A trailing "?" marks an optional field.
# Elements not listed here keep the count-only check (see the shortcut note above).
# The names must match blocks/registry.json in the frontend (a test compares them).
MAX_ITEM_PAIR_LEN = 160
MAX_ITEM_STR_LEN = 32
MAX_ITEM_NUM = 1_000_000
MAX_SUBLIST = 12
FIRST_BATCH = (
    "metric_panel", "toggle_compare", "layered_zoom", "timeline_scrub", "tradeoff_matrix",
    "annotated_chart", "persona_card", "conversation_sim", "document_annotate",
    "source_note", "expert_tip", "common_mistake",
)
# Second batch (RQ-029, P23-A2-T3). All built in-house: the libraries named in the audit
# (dagre, dnd-kit, KaTeX, Shiki) are not installed, so no new package and no DEPENDENCIES.md row.
# equation_build (KaTeX) is not built.
SECOND_BATCH = (
    "scale_stepper", "failure_injector", "decision_tree", "framework_builder",
    "self_explanation", "confidence_slider", "code_trace_stepper",
)
# Live blocks (RQ-063, P21-A3-T1). Prompt and options only. Votes, answers and names come from the
# live layer (RQ-064/065) as props, never from the spec. live_quiz keeps its answer key in beat.server.check_key.
LIVE_BATCH = ("live_poll", "live_quiz", "live_word_cloud", "live_qa")
MAX_CODE_LEN = 120
ITEM_SPECS: Dict[Tuple[str, str], object] = {
    ("scale_stepper", "levels"): {"label": "pair", "text": "pair"},
    ("failure_injector", "components"): {"label": "pair", "effect": "pair"},
    ("decision_tree", "nodes"): {"id": "str", "text": "pair", "yes": "str?", "no": "str?"},
    ("framework_builder", "pieces"): {"label": "pair", "text": "pair"},
    ("code_trace_stepper", "steps"): {"code": "code", "note": "pair"},
    ("live_poll", "options"): "pair",
    ("live_quiz", "options"): "pair",
    ("metric_panel", "metrics"): {"label": "pair", "values": "strs", "unit": "str?"},
    ("toggle_compare", "variants"): {"label": "pair", "text": "pair"},
    ("layered_zoom", "levels"): {"title": "pair", "text": "pair"},
    ("timeline_scrub", "events"): {"when": "str", "title": "pair"},
    ("tradeoff_matrix", "options"): {"label": "pair", "scores": "nums"},
    ("tradeoff_matrix", "criteria"): {"label": "pair", "weight": "num"},
    ("annotated_chart", "data"): {"label": "pair", "value": "num"},
    ("annotated_chart", "annotations"): {"at": "num", "text": "pair"},
    ("persona_card", "goals"): "pair",
    ("persona_card", "pains"): "pair",
    ("conversation_sim", "turns"): {"who": "str", "text": "pair"},
    ("document_annotate", "notes"): {"mark": "pair", "text": "pair"},
}
LIST_BOUNDS = {("toggle_compare", "variants"): (2, 4), ("tradeoff_matrix", "options"): (2, 8),
               ("tradeoff_matrix", "criteria"): (2, 6),
               ("scale_stepper", "levels"): (2, 6), ("failure_injector", "components"): (2, 8),
               ("decision_tree", "nodes"): (3, 15), ("framework_builder", "pieces"): (3, 8),
               ("code_trace_stepper", "steps"): (2, 12),
               ("live_poll", "options"): (2, 6), ("live_quiz", "options"): (2, 6)}
_WHO = frozenset({"you", "them"})


def _is_num(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and abs(v) <= MAX_ITEM_NUM


def _field_ok(kind, value, path, errors) -> None:
    if kind == "pair":
        _text_pair(value, path, MAX_ITEM_PAIR_LEN, errors)
    elif kind == "str":
        if not isinstance(value, str) or not value.strip() or len(value) > MAX_ITEM_STR_LEN or _MARKUP_RE.search(value):
            errors.append(f"{path}: short plain text required (up to {MAX_ITEM_STR_LEN} characters)")
    elif kind == "code":
        # One line of code shown as plain text (React escapes it), so "<" is allowed here.
        if not isinstance(value, str) or not value.strip() or len(value) > MAX_CODE_LEN or "\n" in value or "\r" in value:
            errors.append(f"{path}: one line of code up to {MAX_CODE_LEN} characters required")
    elif kind == "num":
        if not _is_num(value):
            errors.append(f"{path}: a number is required")
    elif not isinstance(value, list) or not value or len(value) > MAX_SUBLIST:
        errors.append(f"{path}: a list of 1 to {MAX_SUBLIST} items is required")
    else:
        for i, v in enumerate(value):
            _field_ok("str" if kind == "strs" else "num", v, f"{path}[{i}]", errors)


def _check_items(element_id, name, items, errors) -> None:
    item_spec = ITEM_SPECS.get((element_id, name))
    if item_spec is None or not isinstance(items, list):
        return
    lo, hi = LIST_BOUNDS.get((element_id, name), (1, MAX_LIST_ITEMS))
    if not lo <= len(items) <= hi:
        errors.append(f"{element_id}.{name}: {lo} to {hi} items required")
    for i, item in enumerate(items[:MAX_LIST_ITEMS]):
        path = f"{element_id}.{name}[{i}]"
        if item_spec == "pair":
            _text_pair(item, path, MAX_ITEM_PAIR_LEN, errors)
            continue
        if not isinstance(item, dict):
            errors.append(f"{path}: must be an object")
            continue
        for extra in sorted(set(item) - set(item_spec), key=str):
            errors.append(f"{path}: unknown key '{extra}'")
        for field, kind in item_spec.items():
            optional = kind.endswith("?")
            if field in item or not optional:
                _field_ok(kind.rstrip("?"), item.get(field), f"{path}.{field}", errors)


def _check_cross(element_id, params, errors) -> None:
    """Rules that tie two params together. Runs only when the lists passed their own checks."""
    if errors:
        return
    if element_id == "tradeoff_matrix":
        n = len(params["criteria"])
        for i, o in enumerate(params["options"]):
            if len(o["scores"]) != n or any(not 0 <= s <= 5 for s in o["scores"]):
                errors.append(f"tradeoff_matrix.options[{i}].scores: {n} scores between 0 and 5 required")
        for i, c in enumerate(params["criteria"]):
            if not 0 <= c["weight"] <= 5:
                errors.append(f"tradeoff_matrix.criteria[{i}].weight: between 0 and 5 required")
    elif element_id == "annotated_chart":
        n = len(params["data"])
        for i, a in enumerate(params["annotations"]):
            if a["at"] != int(a["at"]) or not 0 <= a["at"] < n:
                errors.append(f"annotated_chart.annotations[{i}].at: a data index 0 to {n - 1} required")
    elif element_id == "conversation_sim":
        for i, t in enumerate(params["turns"]):
            if t["who"] not in _WHO:
                errors.append(f"conversation_sim.turns[{i}].who: must be 'you' or 'them'")
    elif element_id == "document_annotate":
        for i, n in enumerate(params["notes"]):
            for lang in ("en", "ar"):
                if n["mark"][lang] not in params["document"][lang]:
                    errors.append(f"document_annotate.notes[{i}].mark.{lang}: must be a phrase from the document")
    elif element_id == "decision_tree":
        nodes = params["nodes"]
        ids = [n["id"] for n in nodes]
        if len(set(ids)) != len(ids):
            errors.append("decision_tree.nodes: ids must be unique")
            return
        for i, n in enumerate(nodes):
            if ("yes" in n) != ("no" in n):
                errors.append(f"decision_tree.nodes[{i}]: yes and no must come together")
            for key in ("yes", "no"):
                # A branch must point to a LATER node, so the tree has no loop.
                if key in n and (n[key] not in ids or ids.index(n[key]) <= i):
                    errors.append(f"decision_tree.nodes[{i}].{key}: must be the id of a later node")
    elif element_id == "metric_panel":
        for i, m in enumerate(params["metrics"]):
            if not 1 <= len(m["values"]) <= MAX_SUBLIST:
                errors.append(f"metric_panel.metrics[{i}].values: 1 to {MAX_SUBLIST} values required")


def is_known(element_id) -> bool:
    return isinstance(element_id, str) and element_id in ALL_ELEMENT_IDS


def is_visual(element_id) -> bool:
    return is_known(element_id) and element_id not in NON_VISUAL_IDS


def validate_element(element_id, params) -> list:
    """Return error strings (empty = valid) for one v2 element and its params.

    params carries the element's own fields plus ``alt`` and ``fallback``, both {"en","ar"}.
    """
    spec = ELEMENTS_V2.get(element_id) if isinstance(element_id, str) else None
    if spec is None:
        return [f"element: unknown v2 element '{element_id}'"]
    if not isinstance(params, dict):
        return [f"{element_id}: params must be an object"]
    errors = []
    allowed = {name for name, _ in spec.params} | {"alt", "fallback"}
    for extra in sorted(set(params) - allowed, key=str):
        errors.append(f"{element_id}: unknown key '{extra}'")
    for name, kind in spec.params:
        value = params.get(name)
        path = f"{element_id}.{name}"
        if kind == LIST:
            if not isinstance(value, list) or not value:
                errors.append(f"{path}: a non-empty list is required")
            elif len(value) > MAX_LIST_ITEMS:
                errors.append(f"{path}: at most {MAX_LIST_ITEMS} items allowed")
            else:
                _check_items(element_id, name, value, errors)
        elif kind == PAIR:
            _text_pair(value, path, MAX_PAIR_LEN, errors)
        elif not isinstance(value, str) or not value.strip() or len(value) > MAX_STR_LEN or _MARKUP_RE.search(value):
            errors.append(f"{path}: short text required (up to {MAX_STR_LEN} characters)")
    _text_pair(params.get("alt"), f"{element_id}.alt", MAX_PAIR_LEN, errors)
    _text_pair(params.get("fallback"), f"{element_id}.fallback", MAX_PAIR_LEN, errors)
    if element_id in FIRST_BATCH or element_id in SECOND_BATCH:
        _check_cross(element_id, params, errors)
    return errors
