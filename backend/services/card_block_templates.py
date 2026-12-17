"""AI generation templates of the G1a card blocks (P23 A2). Pure data, no Django, no I/O.

Each template tells the generator what a block is for, how to fill its ``beat.data`` and gives one
example that passes ``card_elements.validate_element`` (a test checks this). The AI writes data only,
never code or markup. EN and AR text, ``alt`` and ``fallback`` are always required.

shortcut: only the G1a, G1j and G1k blocks have a template; the other blocks join as their G1 family lands.
"""

from __future__ import annotations

from typing import Dict


def _p(en: str, ar: str) -> Dict[str, str]:
    return {"en": en, "ar": ar}


G1A_BLOCKS = ("metric_panel", "toggle_compare", "scale_stepper", "tradeoff_matrix", "layered_zoom", "timeline_scrub")

G1J_BLOCKS = ("document_annotate", "conversation_sim", "persona_card")

G1K_BLOCKS = ("self_explanation", "confidence_slider", "source_note", "expert_tip", "common_mistake")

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
    "document_annotate": {
        "use_when": "A short document (a clause, an email, a policy line) where phrases need a note each. The learner opens a note and sees its phrase marked.",
        "rules": "document is a text pair. 1 to 24 notes. Each mark must be a phrase copied exactly from the document, in EN and in AR. Plain text only.",
        "example": {"document": _p("Pay within 30 days of the invoice.", "ادفع خلال 30 يوما من تاريخ الفاتورة."),
                    "notes": [{"mark": _p("30 days", "30 يوما"), "text": _p("A short deadline. Late fees start after it.", "موعد قصير. تبدأ الغرامات بعده.")}], **_ALT},
    },
    "conversation_sim": {
        "use_when": "A scripted talk (customer call, interview). The learner reveals one message at a time. Fixed script: no AI runs while the learner reads.",
        "rules": "1 to 24 turns in order. who is 'you' or 'them'. text is a pair, up to 160 characters.",
        "example": {"turns": [{"who": "them", "text": _p("Your delivery is late.", "تسليمكم متأخر.")},
                              {"who": "you", "text": _p("I am sorry. Let me check it now.", "أعتذر. دعني أتحقق الآن.")}], **_ALT},
    },
    "persona_card": {
        "use_when": "Who the learner serves: one person with goals and pains. Shows no motion.",
        "rules": "persona is a text pair (name and role). 1 to 24 goals and 1 to 24 pains, each a text pair.",
        "example": {"persona": _p("Salma, online buyer", "سلمى، مشترية عبر الإنترنت"),
                    "goals": [_p("Pay in one tap", "الدفع بلمسة واحدة")], "pains": [_p("Slow checkout", "دفع بطيء")], **_ALT},
    },
    "self_explanation": {
        "use_when": "After an idea, the learner writes it in their own words. The box only counts words (5 or more to continue). No AI reads or grades the text.",
        "rules": "prompt is one question as a text pair, up to 240 characters. Plain text only. Do not write an answer key or a model answer.",
        "example": {"prompt": _p("Explain in your own words why a cache makes pages faster.", "اشرح بكلماتك لماذا تجعل الذاكرة المؤقتة الصفحات أسرع."), **_ALT},
    },
    "confidence_slider": {
        "use_when": "Before an answer is shown, the learner rates how sure they are (guess to certain). Not graded.",
        "rules": "prompt is one question as a text pair, up to 240 characters. Plain text only.",
        "example": {"prompt": _p("How sure are you about your answer?", "ما مدى ثقتك في إجابتك؟"), **_ALT},
    },
    "source_note": {
        "use_when": "A fact needs its source named (a report, a law, a paper). Real sources only. Never invent one.",
        "rules": "source is short plain text, up to 64 characters, no markup, no link.",
        "example": {"source": "WHO 2023", **_ALT},
    },
    "expert_tip": {
        "use_when": "One practical tip a professional would give. A callout, no motion.",
        "rules": "text is a text pair, up to 240 characters. Plain text only. One tip, not a list.",
        "example": {"text": _p("Measure first, then tune.", "قِس أولا ثم حسّن."), **_ALT},
    },
    "common_mistake": {
        "use_when": "A mistake learners often make, and what to do instead. A callout, no motion.",
        "rules": "text is a text pair, up to 240 characters. Plain text only. Name the mistake and the fix in the same text.",
        "example": {"text": _p("Tuning before measuring. Measure first.", "التحسين قبل القياس. ابدأ بالقياس."), **_ALT},
    },
}
