"""AI generation templates of the G1a card blocks (P23 A2). Pure data, no Django, no I/O.

Each template tells the generator what a block is for, how to fill its ``beat.data`` and gives one
example that passes ``card_elements.validate_element`` (a test checks this). The AI writes data only,
never code or markup. EN and AR text, ``alt`` and ``fallback`` are always required.

shortcut: only the six G1a blocks have a template; the other blocks join as their G1 family lands.
"""

from __future__ import annotations

from typing import Dict


def _p(en: str, ar: str) -> Dict[str, str]:
    return {"en": en, "ar": ar}


G1A_BLOCKS = ("metric_panel", "toggle_compare", "scale_stepper", "tradeoff_matrix", "layered_zoom", "timeline_scrub")

_ALT = {"alt": _p("Alt text for the figure", "نص بديل للشكل"), "fallback": _p("Static caption of the figure", "وصف ثابت للشكل")}

BLOCK_TEMPLATES: Dict[str, Dict[str, object]] = {
    "metric_panel": {
        "use_when": "Numbers change from beat to beat (latency, cost, conversion). One value per beat; the last value stays.",
        "rules": "1 to 12 metrics. Each has a label pair, 1 to 12 short string values and an optional short unit.",
        "example": {"metrics": [{"label": _p("Latency", "التأخير"), "values": ["200", "80"], "unit": "ms"}], **_ALT},
    },
    "toggle_compare": {
        "use_when": "The same thing with and without a change (no cache / cache). The learner switches between the two.",
        "rules": "2 to 4 variants, each a label pair and a text pair.",
        "example": {"variants": [{"label": _p("Without cache", "بدون ذاكرة"), "text": _p("Every request hits the database.", "كل طلب يصل إلى قاعدة البيانات.")},
                                 {"label": _p("With cache", "مع ذاكرة"), "text": _p("Most requests are answered at once.", "معظم الطلبات تُجاب فورا.")}], **_ALT},
    },
    "scale_stepper": {
        "use_when": "A story that grows by steps (1 user, 100, 10k, 1M). The learner moves one level at a time.",
        "rules": "2 to 6 levels, each a label pair and a text pair. Order from small to big.",
        "example": {"levels": [{"label": _p("1 user", "مستخدم واحد"), "text": _p("One server is enough.", "خادم واحد يكفي.")},
                               {"label": _p("1M users", "مليون مستخدم"), "text": _p("Many servers share the load.", "خوادم كثيرة تتقاسم الحمل.")}], **_ALT},
    },
    "tradeoff_matrix": {
        "use_when": "Options judged on several criteria. The learner changes the weights and sees the totals move.",
        "rules": "2 to 8 options, 2 to 6 criteria. Each option has one score (0 to 5) per criterion, in criteria order. Weights are 0 to 5.",
        "example": {"criteria": [{"label": _p("Cost", "التكلفة"), "weight": 2}, {"label": _p("Speed", "السرعة"), "weight": 3}],
                    "options": [{"label": _p("Plan A", "الخطة أ"), "scores": [4, 2]}, {"label": _p("Plan B", "الخطة ب"), "scores": [2, 5]}], **_ALT},
    },
    "layered_zoom": {
        "use_when": "A thing seen at deeper levels (company, team, person). The learner zooms in and out with breadcrumbs.",
        "rules": "1 to 24 levels from wide to narrow, each a title pair and a text pair.",
        "example": {"levels": [{"title": _p("Company", "الشركة"), "text": _p("The whole company.", "الشركة كلها.")},
                               {"title": _p("Team", "الفريق"), "text": _p("One team inside it.", "فريق واحد داخلها.")}], **_ALT},
    },
    "timeline_scrub": {
        "use_when": "Events in time order that the learner moves along with a slider.",
        "rules": "1 to 24 events in time order. 'when' is short plain text (up to 32 characters, a year or a date); title is a pair.",
        "example": {"events": [{"when": "1990", "title": _p("Start", "البداية")}, {"when": "2000", "title": _p("Growth", "النمو")}], **_ALT},
    },
}
