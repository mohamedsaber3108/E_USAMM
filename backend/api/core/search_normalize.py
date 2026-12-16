"""WT-27a: one place that folds text for Arabic-tolerant search.

Reuses services.kb_retrieval.normalize_ar (tashkeel and tatweel removed, alef forms
to alef, ta marbuta to ha, alef maqsura to ya) and adds Arabic-Indic and Persian
digits to ASCII, lower case and single spaces. Not a second normaliser: the
spelling folds stay in one table.
"""

MAX_QUERY_CHARS = 100  # shortcut: fixed cap, raise only if long titles need it

_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")


def normalize_ar(text) -> str:
    """Folded search form of text. Non-strings give ''."""
    if not isinstance(text, str):
        return ""
    from services.kb_retrieval import normalize_ar as _fold  # lazy: avoids import cycles

    return " ".join(_fold(text).translate(_DIGITS).lower().split())


def course_search_text(course) -> str:
    """The text stored in Course.search_normalized (short fields only, so it stays indexable)."""
    parts = [
        getattr(course, name, "") or ""
        for name in ("title", "title_ar", "subtitle", "subtitle_ar")
    ]
    return normalize_ar(" ".join(parts))[:1000]
