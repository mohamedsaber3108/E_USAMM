"""Element Kit v2 registry (P23 A2). Pure data and pure validation, no Django, no I/O.

Extends the P17 block contract (services/scene_spec.py). It adds no engine. Each element
is JSON data only (the AI writes data, never code) and must carry EN and AR alt text and a
static fallback caption, so a card still reads when the renderer is missing.

P17_BLOCKS are the 14 blocks of the P17 spec. ELEMENTS_V2 are the new types. Only blocks in
scene_spec.BLOCKS render today. The v2 types are registered here for validation and for the
richness score; the frontend renderers and adding the names to scene_spec.BLOCKS come in a
later PR (no frontend in this one).

shortcut: list items are checked for count only, not item by item; upgrade when each
renderer fixes its item schema. Library names are notes, licences are verified at adoption.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Tuple

from services.scene_spec import _text_pair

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
        elif kind == PAIR:
            _text_pair(value, path, MAX_PAIR_LEN, errors)
        elif not isinstance(value, str) or not value.strip() or len(value) > MAX_STR_LEN:
            errors.append(f"{path}: short text required (up to {MAX_STR_LEN} characters)")
    _text_pair(params.get("alt"), f"{element_id}.alt", MAX_PAIR_LEN, errors)
    _text_pair(params.get("fallback"), f"{element_id}.fallback", MAX_PAIR_LEN, errors)
    return errors
