"""Explanation Pattern Library (P23 A1). Pure data and pure checks, no Django, no I/O.

24 patterns that decide how an idea is explained: id, EN and AR names, beat ids and the
elements the pattern needs (P17 blocks or Element Kit v2 ids from services/card_elements.py).
A card names its pattern in ``details["pattern"]`` (details is free JSON, no migration).

shortcut: no per-pattern generation prompts or domain examples yet (A1 asks for 2 EN/AR
examples each); they come with the generator work in a later PR.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from typing import Iterable, Tuple

from services.card_elements import INTERACTIVE_IDS, is_known

MIN_DISTINCT_PER_LESSON = 4
MAX_RUN = 2  # no pattern three times in a row


@dataclass(frozen=True)
class Pattern:
    id: str
    name_en: str
    name_ar: str
    beats: Tuple[str, ...]
    required: Tuple[str, ...]
    optional: Tuple[str, ...] = ()


def _p(id_, en, ar, beats, required, optional=""):
    return Pattern(id_, en, ar, tuple(beats.split()), tuple(required.split()), tuple(optional.split()))


_PATTERN_LIST = (
    _p("scale_up_story", "Scale-up story", "قصة التوسّع التدريجي",
       "simplest add_load what_breaks fix trade_off", "scale_stepper metric_panel",
       "failure_injector explainer_canvas"),
    _p("zoom_levels", "Zoom levels", "مستويات التقريب", "overview zoom_in detail back_out",
       "layered_zoom", "explainer_canvas"),
    _p("contrasting_cases", "Contrasting cases", "حالات متقابلة", "case_a case_b spot_difference name_principle",
       "compare_split micro_check"),
    _p("predict_observe_explain", "Predict, observe, explain", "توقّع ثم لاحظ ثم فسّر",
       "predict observe explain_gap", "predict_reveal", "what_if_slider"),
    _p("worked_faded", "Worked to faded example", "مثال محلول ثم تدريجي",
       "full_solution fade_one fade_more learner_completes", "step_diagram micro_check", "code_trace_stepper"),
    _p("concrete_representational_abstract", "Concrete, representational, abstract",
       "من المحسوس إلى المجرّد", "concrete diagram rule", "explainer_canvas equation_build"),
    _p("analogy_bridge", "Analogy bridge", "جسر التشبيه", "analogy mapping where_it_breaks",
       "analogy_bridge", "common_mistake"),
    _p("misconception_confrontation", "Misconception confrontation", "مواجهة المفهوم الخاطئ",
       "common_belief evidence correct_model", "predict_reveal common_mistake"),
    _p("systems_loop", "Systems loop", "حلقة النظام", "stocks_flows feedback intervene delayed_effect",
       "step_diagram what_if_slider", "metric_panel"),
    _p("flow_with_tokens", "Flow with tokens", "تدفّق الرموز", "tokens_enter travel bottleneck",
       "explainer_canvas metric_panel", "failure_injector"),
    _p("timeline_evolution", "Timeline and evolution", "التطوّر عبر الزمن", "origin step_change why_each_step",
       "timeline_scrub", "timeline"),
    _p("decision_tree_tradeoff", "Decision tree and trade-off matrix", "شجرة القرار ومصفوفة المفاضلة",
       "situation options criteria choose_when", "decision_tree tradeoff_matrix"),
    _p("find_the_error", "Find the error", "اعثر على الخطأ", "flawed_artefact find_fault expert_fix",
       "document_annotate micro_check", "code_trace_stepper"),
    _p("mini_case", "Mini case", "حالة مصغّرة", "situation dilemma choices consequences principle",
       "character_moment decision_tree"),
    _p("explorable_parameter", "Explorable parameter", "معامل قابل للتجربة", "change_number live_outcome find_threshold",
       "what_if_slider metric_panel"),
    _p("data_story", "Data story", "قصة البيانات", "chart_builds annotate so_what",
       "annotated_chart", "data_story"),
    _p("peer_instruction_cycle", "Peer instruction cycle", "دورة التعلّم بالأقران", "vote discuss revote explain",
       "micro_check confidence_slider"),
    _p("socratic_chain", "Socratic chain", "سلسلة سقراطية", "question reveal question reveal",
       "predict_reveal micro_check"),
    _p("persona_journey", "Persona journey", "رحلة الشخصية", "persona stages emotions tools",
       "persona_card step_diagram", "timeline_scrub"),
    _p("framework_builder", "Framework builder", "بناء الإطار", "piece example piece example assemble",
       "framework_builder"),
    _p("compare_three", "Compare three approaches", "مقارنة ثلاثة أساليب", "same_problem three_ways metrics",
       "compare_split metric_panel"),
    _p("anatomy_hotspot", "Anatomy and hotspots", "التشريح والنقاط التفاعلية", "labelled_parts explore_part",
       "hotspot_image"),
    _p("micro_simulation", "Micro-simulation", "محاكاة مصغّرة", "setup move_1 move_2 move_3 outcome",
       "what_if_slider metric_panel", "micro_check"),
    _p("recap_transfer", "Recap and transfer", "خلاصة ثم تطبيق", "recap use_it_here",
       "sketchnote_summary self_explanation"),
)

PATTERNS = {p.id: p for p in _PATTERN_LIST}

assert len(PATTERNS) == len(_PATTERN_LIST) == 24, "the library must hold 24 distinct patterns"
assert all(is_known(e) for p in _PATTERN_LIST for e in p.required + p.optional), "pattern uses an unknown element"


OBJECTIVE_TYPES = ("concept", "principle", "procedure", "decision", "fact", "skill", "attitude")
DEFAULT_OBJECTIVE_TYPE = "concept"

# A5 objective -> pattern table, best first (pack 05 section A5).
OBJECTIVE_PATTERNS = {
    "concept": ("contrasting_cases", "analogy_bridge", "zoom_levels"),
    "principle": ("predict_observe_explain", "systems_loop", "explorable_parameter"),
    "procedure": ("worked_faded", "flow_with_tokens", "scale_up_story"),
    "decision": ("decision_tree_tradeoff", "mini_case", "compare_three"),
    "fact": ("timeline_evolution", "anatomy_hotspot", "data_story"),
    "skill": ("find_the_error", "micro_simulation", "socratic_chain"),
    "attitude": ("persona_journey", "mini_case", "misconception_confrontation"),
}
assert all(p in PATTERNS for ps in OBJECTIVE_PATTERNS.values() for p in ps), "table names an unknown pattern"

# Rule-based classifier. The class with the longest matching keyword wins (ties: rule order).
# Keywords and input are both normalised (see _norm), so marks and alef forms do not matter.
# English stems and Arabic stems. No AI call (an AI judge is a later row).
# shortcut: keyword rules, not language understanding; an AI judge (RQ-030) can refine later.
_CLASSIFIER_RULES = (
    ("procedure", ("how to", "steps", "step by step", "calculate", "compute", "install", "configure",
                   "set up", "build a ", "implement", "write a ", "خطوات", "كيفية", "احسب", "طبّق", "نفّذ", "ثبّت")),
    ("decision", ("choose", "decide", "select", "compare", "trade-off", "tradeoff", "which to", "when to",
                  "evaluate options", "اختر", "قرر", "قارن", "المفاضلة", "متى")),
    ("skill", ("debug", "diagnose", "critique", "negotiate", "practice", "apply", "analyze", "analyse",
               "identify errors", "find the error", "شخّص", "تدرّب", "طبّق مهارة", "حلّل", "تفاوض")),
    ("attitude", ("appreciate", "value ", "attitude", "mindset", "habit", "empathy", "ethic", "motivation",
                  "يقدّر", "اتجاه", "عقلية", "عادة", "تعاطف", "أخلاق")),
    ("principle", ("principle", "law of", "why ", "cause ", "causes ", "effect of", "relationship between", "feedback",
                   "explain how", "مبدأ", "قانون", "لماذا", "سبب", "علاقة", "أثر")),
    ("fact", ("list ", "name the", "recall", "define the date", "history of", "identify the parts",
              "label", "when did", "state the", "اذكر", "سمِّ", "تاريخ", "عدّد", "تذكّر")),
    ("concept", ("define", "what is", "understand", "describe", "meaning of", "concept", "عرّف", "ما هو", "ما هي", "افهم", "صف", "مفهوم")),
)


_ALEF_FORMS = str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا", "ى": "ي", "ة": "ه"})


def _norm(text: str) -> str:
    """Compare form: NFKC, no tatweel, no combining marks (tashkeel, shadda), alef/ya/ta-marbuta unified,
    lower-case, single spaces."""
    s = unicodedata.normalize("NFKC", text).replace("\u0640", "")
    s = "".join(ch for ch in unicodedata.normalize("NFD", s) if unicodedata.category(ch) != "Mn")
    return " ".join(s.translate(_ALEF_FORMS).lower().split())


def _compile_rules():
    out = []
    for kind, words in _CLASSIFIER_RULES:
        for raw in words:
            kw = _norm(raw)
            # short keywords and keywords written with a trailing space match whole words only
            if raw.endswith(" ") or len(kw) <= 4:
                rx = re.compile(r"(?<!\w)" + re.escape(kw) + r"(?!\w)")
            else:
                rx = re.compile(re.escape(kw))
            out.append((kind, rx, len(kw)))
    return tuple(out)


_COMPILED_RULES = _compile_rules()


def classify_objective(text) -> str:
    """Map a learning objective (EN or AR) to one of OBJECTIVE_TYPES. Pure, deterministic.

    Unknown or empty text returns the default, ``concept``.
    """
    if not isinstance(text, str) or not text.strip():
        return DEFAULT_OBJECTIVE_TYPE
    low = _norm(text)
    best_kind, best_len = DEFAULT_OBJECTIVE_TYPE, 0
    for kind, pattern, length in _COMPILED_RULES:
        # the longest (most specific) keyword wins; a tie keeps the earlier rule
        if length > best_len and pattern.search(low):
            best_kind, best_len = kind, length
    return best_kind


def select_pattern(objective_type, domain=None, history: Iterable = ()) -> str:
    """Pick a pattern id for an objective type, keeping the lesson variety rule.

    history: pattern ids already used in the lesson, in card order (None allowed).
    Takes the first table pattern that does not make a run of three; prefers one not
    yet used in the lesson. Falls back to any pattern that keeps the run rule.
    shortcut: ``domain`` is accepted but ignored until domain packs (A3) exist.
    """
    kind = objective_type if objective_type in OBJECTIVE_PATTERNS else DEFAULT_OBJECTIVE_TYPE
    past = [p for p in history if p]
    seq = list(history)
    tail = seq[-MAX_RUN:]
    blocked = tail[-1] if len(tail) == MAX_RUN and tail[0] == tail[1] else None
    options = [p for p in OBJECTIVE_PATTERNS[kind] if p != blocked]
    for p in options:
        if p not in past:
            return p
    if options:
        return options[0]
    # every table entry is blocked (cannot happen with 3 per type); keep the rule anyway
    return next(p for p in PATTERNS if p != blocked)


def validate_pattern_use(pattern_id, element_ids: Iterable[str]) -> list:
    """Errors when a card claims a pattern but lacks the pattern's required elements."""
    pattern = PATTERNS.get(pattern_id) if isinstance(pattern_id, str) else None
    if pattern is None:
        return [f"pattern: unknown pattern '{pattern_id}'"]
    present = set(element_ids)
    return [f"{pattern_id}: missing required element '{e}'" for e in pattern.required if e not in present]


def check_variety(pattern_ids: Iterable, element_ids: Iterable = ()) -> list:
    """Lesson variety rule (A4). Returns warning strings, empty when the lesson passes.

    pattern_ids: one entry per card in order (None for a card with no pattern).
    element_ids: every element id used in the lesson.
    """
    seq = list(pattern_ids)
    named = [p for p in seq if p]
    warnings = []
    run = 0
    last = None
    for p in seq:
        run = run + 1 if p and p == last else 1
        last = p
        if p and run > MAX_RUN:
            warnings.append(f"pattern '{p}' is used {run} times in a row")
            break
    if named and len(set(named)) < MIN_DISTINCT_PER_LESSON:
        warnings.append(f"only {len(set(named))} different patterns; at least {MIN_DISTINCT_PER_LESSON} needed")
    if not any(e in INTERACTIVE_IDS for e in element_ids):
        warnings.append("no explorable or interactive element in the lesson")
    return warnings
