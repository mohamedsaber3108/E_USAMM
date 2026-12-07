"""Arabic intent parsing for the admin AI agent (P08-S2-T24).

Rule-based, no model call, so it works with no AI key. It only names an
action and pulls simple arguments. The allow-list in
api.admin_ai.operator_policy still decides what may run, and every argument
is still cleaned by validate_params afterwards.
"""

import re

_ARABIC = re.compile(r"[\u0600-\u06FF]")
_MARKS = re.compile(r"[\u064B-\u065F\u0670\u0640]")  # tashkeel and tatweel
_TABLE = str.maketrans({"أ": "ا", "إ": "ا", "آ": "ا", "ى": "ي", "ة": "ه", "ؤ": "و", "ئ": "ي"})


def has_arabic(text):
    return bool(_ARABIC.search(text or ""))


def normalize(text):
    """Remove marks, unify letter shapes, collapse spaces."""
    return re.sub(r"\s+", " ", _MARKS.sub("", text or "").translate(_TABLE)).strip()


_CREATE = ("اعمل", "انشئ", "انشاء", "سوي", "اصنع", "صمم", "ولد", "ابني", "اضف كورس")
_COURSE = ("كورس", "دوره", "درس", "مادة")
_BUNDLE = ("حزمه", "باقه", "مسار", "برنامج", "مجموعه")
_CONFIRM = {"تاكيد", "اكد", "موافق", "نعم", "تمام", "نفذ", "كمل", "وافق"}
_WEAK = ("الضعيفه", "ضعيف", "اقل اداء", "نسبه اكمال منخفضه", "نسبه الاكمال المنخفضه", "التسرب")
_LIST = ("اعرض", "اظهر", "قائمه", "عرض", "وريني", "اعطني")
_STATS = ("احصائيات", "احصاءات", "تحليلات", "مقاييس", "لوحه")
_HELP = ("مساعده", "ساعدني", "ماذا تستطيع", "ايش تقدر", "اوامر", "الاوامر")
_EXPAND = ("وسع", "زود", "اضف بطاقات", "زياده بطاقات")
_IMPROVE = ("حسن", "تحسين", "فحص الجوده", "جوده")
_ROADMAP = ("خريطه", "مسار تعلم", "خطه تعلم", "منهج")
_BEGINNER = ("مبتدئ", "مبتدي", "اساسي", "مقدمه")
_ADVANCED = ("متقدم", "خبير", "محترف")
_TITLE_QUOTED = re.compile(r'["«“]([^"»”]+)["»”]')
_TITLE_AFTER = re.compile(r"(?:عن|حول|في|بعنوان|لتعليم)\s+(.+?)(?:\s+(?:مع|بمستوى|بمستوي|للمبتدئين|للمتقدمين)(?:\s|$)|$)")
_CARDS = re.compile(r"(\d+)\s*(?:بطاق|كرت)")


def _has(text, words):
    """Word lists are written in normal spelling; compare in normalized spelling."""
    return any(normalize(w) in text for w in words)


def _difficulty(text):
    if _has(text, _BEGINNER + ("للمبتدئين",)):
        return "beginner"
    if _has(text, _ADVANCED + ("للمتقدمين",)):
        return "advanced"
    return "intermediate"


def _title(original):
    """Keep the admin's own spelling: only remove marks, not letter shapes."""
    quoted = _TITLE_QUOTED.search(original)
    if quoted:
        return quoted.group(1).strip()
    found = _TITLE_AFTER.search(re.sub(r"\s+", " ", _MARKS.sub("", original)).strip())
    return found.group(1).strip() if found else ""


def _build(kind, original, text):
    params = {}
    title = _title(original)
    if title:
        params["title"] = title
        params["description"] = title
    params["difficulty"] = _difficulty(text)
    if kind == "create_course":
        cards = _CARDS.search(text)
        if cards:
            params["card_count"] = max(int(cards.group(1)), 30)
    return {"action": kind, "parameters": params}


def parse_arabic_intent(message):
    """Return {"action", "parameters"} for an Arabic message, or None to let the normal path run."""
    if not has_arabic(message):
        return None
    text = normalize(message)
    if text in _CONFIRM:
        return {"action": "confirm_latest", "parameters": {}}
    if _has(text, _WEAK):
        return {"action": "analyze_weak_courses", "parameters": {}}
    if _has(text, _CREATE):
        if _has(text, _BUNDLE):
            return _build("create_bundle", message, text)
        if _has(text, _COURSE):
            return _build("create_course", message, text)
    if _has(text, _EXPAND) and _has(text, _COURSE):
        return {"action": "expand_course", "parameters": {}}
    if _has(text, _IMPROVE) and _has(text, _COURSE):
        return {"action": "improve_course", "parameters": {}}
    if _has(text, _LIST) and _has(text, _COURSE + ("كورسات", "الدورات")):
        return {"action": "list_courses", "parameters": {}}
    if _has(text, _STATS):
        return {"action": "show_analytics", "parameters": {}}
    if _has(text, _ROADMAP):
        return {"action": "create_roadmap", "parameters": {}}
    if _has(text, _HELP):
        return {"action": "help", "parameters": {}}
    return None
