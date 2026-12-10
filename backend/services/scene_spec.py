"""Scene spec validator (P17 T1, ADR-P17-002).

A scene spec is plain JSON data. validate_scene_spec(spec) returns a list of error
strings (empty list = valid), like card_variants.validate_details. Pure Python.

Shape:
  {"elements": [{"id", "kind", "x", "y", "style", "label": {"en", "ar"}}],
   "beats": [{"id", "block", "text": {"en", "ar"}, "ops": [{"op", "target"}],
              "reveal": "auto|click|after_check",
              "check": {"type", "prompt": {"en", "ar"}},      # optional
              "server": {"check_key": ...}}]}                 # server-only block

Answer-key boundary: the answer to a beat check lives only in beat["server"].
learner_view(spec) removes every "server" block. All other key names must avoid the
card_public strip list, so the strip never silently deletes part of a scene.
"""
import copy
import re

from services.card_public import SERVER_ONLY_KEYS, strip_server_only

GRID_W, GRID_H = 12, 8
MIN_BEATS, MAX_BEATS = 3, 9
MAX_ELEMENTS = 24
MAX_OPS = 8
MAX_LABEL_LEN = 40
MAX_TEXT_LEN = 240
LANGS = ("en", "ar")

ELEMENT_KINDS = frozenset({"box", "circle", "icon", "text", "arrow", "token", "group"})
STYLE_TOKENS = frozenset({"default", "primary", "accent", "success", "warning", "danger", "muted"})
BLOCKS = frozenset({"explainer_canvas", "step_diagram", "predict_reveal", "micro_check", "code_walkthrough", "math_plot", "data_story", "what_if_slider", "compare_split", "timeline", "hotspot_image", "analogy_bridge", "character_moment", "sketchnote_summary"})
# Element Kit v2 blocks with a renderer (RQ-028). Same names as card_elements.FIRST_BATCH (a test checks it).
# Their beat carries its params in beat["data"]. Kept as a literal here: card_elements imports this module.
DATA_BLOCKS = frozenset({
    "metric_panel", "toggle_compare", "layered_zoom", "timeline_scrub", "tradeoff_matrix",
    "annotated_chart", "persona_card", "conversation_sim", "document_annotate",
    "source_note", "expert_tip", "common_mistake",
    # Second batch (RQ-029), same names as card_elements.SECOND_BATCH.
    "scale_stepper", "failure_injector", "decision_tree", "framework_builder",
    "self_explanation", "confidence_slider", "code_trace_stepper",
    # Live blocks (RQ-063, P21-A3), same names as card_elements.LIVE_BATCH. The room's answers
    # never live in the spec: the spec holds the prompt and options only.
    "live_poll", "live_quiz", "live_word_cloud", "live_qa",
})
BLOCKS = BLOCKS | DATA_BLOCKS
OPS = frozenset({"add", "remove", "move", "highlight", "pulse", "label", "connect", "emitTokens"})
REVEAL_RULES = frozenset({"auto", "click", "after_check"})
CHECK_TYPES = frozenset({"predict", "mcq"})

SERVER_KEY = "server"
_ID_RE = re.compile(r"^[a-z][a-z0-9_]{0,31}$")
_MARKUP_RE = re.compile(r"<[a-zA-Z/!]|https?://|javascript:", re.I)

_ELEMENT_KEYS = {"id", "kind", "x", "y", "style", "label"}
_BEAT_KEYS = {"id", "block", "text", "ops", "reveal", "check", "data", SERVER_KEY}
_OP_KEYS = {"op", "target", "to"}
_CHECK_KEYS = {"type", "prompt"}


MAX_DEPTH = 12
MAX_NODES = 5000
MAX_ERRORS = 50
MAX_CHECK_KEY_LEN = 64


def _is_int(v):
    return isinstance(v, int) and not isinstance(v, bool)


def _in(value, allowed):
    """Set membership that is safe for unhashable values (list, dict): they are never members."""
    return isinstance(value, str) and value in allowed


def _too_big(spec):
    """Iterative depth and node count check. No recursion, so deep input cannot overflow."""
    stack = [(spec, 1)]
    nodes = 0
    while stack:
        value, depth = stack.pop()
        if isinstance(value, (dict, list)):
            nodes += 1
            if depth > MAX_DEPTH or nodes > MAX_NODES:
                return True
            children = value.values() if isinstance(value, dict) else value
            stack.extend((c, depth + 1) for c in children)
    return False


def _banned_names(value, path, errors):
    """Reject key names on the card_public strip list (outside the server block)."""
    if isinstance(value, dict):
        for k, v in value.items():
            if str(k).lower() in SERVER_ONLY_KEYS:
                errors.append(f"{path}: key '{k}' is reserved (server-only name)")
            if k != SERVER_KEY:
                _banned_names(v, f"{path}.{k}", errors)
    elif isinstance(value, list):
        for i, v in enumerate(value):
            _banned_names(v, f"{path}[{i}]", errors)


def _text_pair(value, path, cap, errors):
    if not isinstance(value, dict):
        errors.append(f"{path}: must be an object with en and ar")
        return
    for extra in sorted(set(value) - set(LANGS)):
        errors.append(f"{path}: unknown language '{extra}'")
    for lang in LANGS:
        t = value.get(lang)
        if not isinstance(t, str) or not t.strip():
            errors.append(f"{path}.{lang}: required, non-empty text")
        elif len(t) > cap:
            errors.append(f"{path}.{lang}: longer than {cap} characters")
        elif _MARKUP_RE.search(t):
            errors.append(f"{path}.{lang}: no HTML or URLs allowed")


def _check_id(value, path, seen, errors):
    if not isinstance(value, str) or not _ID_RE.match(value):
        errors.append(f"{path}.id: must match {_ID_RE.pattern}")
    elif value in seen:
        errors.append(f"{path}.id: duplicate id '{value}'")
    else:
        seen.add(value)


def _unknown_keys(obj, allowed, path, errors):
    for k in sorted(set(obj) - allowed, key=str):
        errors.append(f"{path}: unknown key '{k}'")


def _validate_elements(elements, errors):
    ids, cells = set(), {}
    if not isinstance(elements, list):
        errors.append("elements: must be a list")
        return ids
    if len(elements) > MAX_ELEMENTS:
        errors.append(f"elements: at most {MAX_ELEMENTS} allowed, got {len(elements)}")
    for i, el in enumerate(elements):
        p = f"elements[{i}]"
        if not isinstance(el, dict):
            errors.append(f"{p}: must be an object")
            continue
        _unknown_keys(el, _ELEMENT_KEYS, p, errors)
        _check_id(el.get("id"), p, ids, errors)
        if not _in(el.get("kind"), ELEMENT_KINDS):
            errors.append(f"{p}.kind: unknown kind '{el.get('kind')}'")
        x, y = el.get("x"), el.get("y")
        if not _is_int(x) or not 0 <= x < GRID_W:
            errors.append(f"{p}.x: integer 0-{GRID_W - 1} required")
        if not _is_int(y) or not 0 <= y < GRID_H:
            errors.append(f"{p}.y: integer 0-{GRID_H - 1} required")
        if _is_int(x) and _is_int(y) and el.get("kind") not in ("arrow", "group"):
            if (x, y) in cells:
                errors.append(f"{p}: overlaps {cells[(x, y)]} at grid ({x},{y})")
            else:
                cells[(x, y)] = f"elements[{i}]"
        if not _in(el.get("style"), STYLE_TOKENS):
            errors.append(f"{p}.style: unknown style token '{el.get('style')}'")
        _text_pair(el.get("label"), f"{p}.label", MAX_LABEL_LEN, errors)
    return ids


def _validate_beat(beat, p, element_ids, errors):
    _unknown_keys(beat, _BEAT_KEYS, p, errors)
    if not _in(beat.get("block"), BLOCKS):
        errors.append(f"{p}.block: unknown block '{beat.get('block')}'")
    if _in(beat.get("block"), DATA_BLOCKS):
        from services.card_elements import validate_element  # lazy: card_elements imports this module

        errors.extend(f"{p}.data: {e}" for e in validate_element(beat["block"], beat.get("data")))
    elif "data" in beat:
        errors.append(f"{p}.data: only element blocks take data")
    _text_pair(beat.get("text"), f"{p}.text", MAX_TEXT_LEN, errors)
    ops = beat.get("ops")
    if not isinstance(ops, list):
        errors.append(f"{p}.ops: must be a list")
    else:
        if len(ops) > MAX_OPS:
            errors.append(f"{p}.ops: at most {MAX_OPS} allowed, got {len(ops)}")
        for j, op in enumerate(ops):
            q = f"{p}.ops[{j}]"
            if not isinstance(op, dict):
                errors.append(f"{q}: must be an object")
                continue
            _unknown_keys(op, _OP_KEYS, q, errors)
            if not _in(op.get("op"), OPS):
                errors.append(f"{q}.op: unknown op '{op.get('op')}'")
            if not _in(op.get("target"), element_ids):
                errors.append(f"{q}.target: unknown element '{op.get('target')}'")
            if "to" in op and not _in(op["to"], element_ids):
                errors.append(f"{q}.to: unknown element '{op['to']}'")
    reveal = beat.get("reveal")
    if not _in(reveal, REVEAL_RULES):
        errors.append(f"{p}.reveal: must be one of {sorted(REVEAL_RULES)}")
    check = beat.get("check")
    server = beat.get(SERVER_KEY)
    if check is None:
        if beat.get("block") == "live_quiz":
            errors.append(f"{p}.check: live_quiz needs a check, its answer key lives in {SERVER_KEY}.check_key")
        if reveal == "after_check":
            errors.append(f"{p}.reveal: after_check needs a check")
        if server is not None:
            errors.append(f"{p}.{SERVER_KEY}: not allowed without a check")
        return
    if not isinstance(check, dict):
        errors.append(f"{p}.check: must be an object")
        return
    _unknown_keys(check, _CHECK_KEYS, f"{p}.check", errors)
    if not _in(check.get("type"), CHECK_TYPES):
        errors.append(f"{p}.check.type: must be one of {sorted(CHECK_TYPES)}")
    _text_pair(check.get("prompt"), f"{p}.check.prompt", MAX_TEXT_LEN, errors)
    if not isinstance(server, dict) or "check_key" not in server or server["check_key"] in (None, ""):
        errors.append(f"{p}.{SERVER_KEY}.check_key: required when a check exists")
    elif not isinstance(server["check_key"], (str, int)) or isinstance(server["check_key"], bool):
        errors.append(f"{p}.{SERVER_KEY}.check_key: must be text or a number")
    elif len(str(server["check_key"])) > MAX_CHECK_KEY_LEN:
        errors.append(f"{p}.{SERVER_KEY}.check_key: longer than {MAX_CHECK_KEY_LEN} characters")
    else:
        _unknown_keys(server, {"check_key"}, f"{p}.{SERVER_KEY}", errors)


def validate_scene_spec(spec):
    """Return a list of error strings. Empty list means the spec is valid."""
    if not isinstance(spec, dict):
        return ["spec: must be an object"]
    if _too_big(spec):
        return [f"spec: nesting deeper than {MAX_DEPTH} or more than {MAX_NODES} objects"]
    errors = _validate(spec)
    if len(errors) > MAX_ERRORS:
        errors = errors[: MAX_ERRORS - 1] + [f"spec: too many errors, {len(errors) - MAX_ERRORS + 1} more not shown"]
    return errors


def _validate(spec):
    errors = []
    _unknown_keys(spec, {"elements", "beats"}, "spec", errors)
    _banned_names(spec, "spec", errors)
    element_ids = _validate_elements(spec.get("elements"), errors)
    beats = spec.get("beats")
    if not isinstance(beats, list):
        errors.append("beats: must be a list")
        return errors
    if not MIN_BEATS <= len(beats) <= MAX_BEATS:
        errors.append(f"beats: {MIN_BEATS} to {MAX_BEATS} required, got {len(beats)}")
    seen = set()
    for i, beat in enumerate(beats):
        p = f"beats[{i}]"
        if not isinstance(beat, dict):
            errors.append(f"{p}: must be an object")
            continue
        _check_id(beat.get("id"), p, seen, errors)
        _validate_beat(beat, p, element_ids, errors)
    return errors


def learner_view(spec):
    """Copy of the spec with every server-only block removed. Never mutates the input."""
    if not isinstance(spec, dict):
        return {}
    out = copy.deepcopy(spec)
    out.pop(SERVER_KEY, None)
    for beat in out.get("beats") or []:
        if isinstance(beat, dict):
            beat.pop(SERVER_KEY, None)
    return strip_server_only(out)
