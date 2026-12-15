"""E5 (A7-T3): PDF handout of a deck, built with the pinned reportlab (same library as certificate_service).

Arabic: reportlab has NO text shaping and NO bidi. This module does a small shaping step itself:
  1. letters become Arabic Presentation Forms-B (initial, medial, final, isolated, lam-alef ligatures),
     with the forms read from unicodedata, so no new dependency is needed;
  2. each wrapped line is put in visual order (right to left, Latin words and digits stay left to right);
  3. it is drawn with a real Arabic-capable TTF (DejaVu Sans). Helvetica has no Arabic glyphs.
shortcut: not full UAX#9 (no explicit embeddings, simple bracket mirroring only) and no tashkeel
(vowel marks are dropped, because reportlab cannot place marks). Upgrade to a real shaper
(arabic-reshaper + python-bidi, or WeasyPrint) if the owner accepts a new dependency.
If no Arabic font file is found, Arabic text is refused (HandoutFontMissing). It is never drawn broken.
"""
import io
import os
import re
import unicodedata

from django.conf import settings
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

MAX_CARDS = 300
MAX_TEXT = 5000  # characters of one card body

STRINGS = {
    "en": {"handout": "Handout", "options": "Options", "card": "Card"},
    "ar": {"handout": "ملزمة", "options": "الخيارات", "card": "البطاقة"},
}

FONT_NAME, FONT_BOLD_NAME = "UsamHandoutAr", "UsamHandoutArBold"
_FONT_DIRS = ("/usr/share/fonts/dejavu-sans-fonts", "/usr/share/fonts/truetype/dejavu", "/usr/share/fonts/dejavu")


class HandoutFontMissing(Exception):
    """Arabic text needs a TTF with Arabic glyphs and none was found."""


# ---- shaping -------------------------------------------------------------------------------------

_FORMS = {}  # base letter -> {"iso": ch, "init": ch, "med": ch, "fin": ch}
_LIGA = {}  # (lam, alef variant) -> {"iso": ch, "fin": ch}
_TAG = {"<isolated>": "iso", "<initial>": "init", "<medial>": "med", "<final>": "fin"}


def _build_tables():
    for code in range(0xFE70, 0xFEFD):
        ch = chr(code)
        dec = unicodedata.decomposition(ch).split()
        if len(dec) < 2 or dec[0] not in _TAG:
            continue
        base = [chr(int(x, 16)) for x in dec[1:]]
        if len(base) == 1:
            _FORMS.setdefault(base[0], {})[_TAG[dec[0]]] = ch
        elif len(base) == 2 and base[0] == "\u0644":
            _LIGA.setdefault((base[0], base[1]), {})[_TAG[dec[0]]] = ch


_build_tables()
_TATWEEL = "\u0640"
_MARKS = re.compile("[\u064B-\u065F\u0670]")


def _dual(ch):  # joins to the letter before and the letter after
    return ch == _TATWEEL or "init" in _FORMS.get(ch, ())


def _joins_prev(ch):  # can take a join from the letter before it
    return ch == _TATWEEL or "fin" in _FORMS.get(ch, ())


def shape(text):
    """Logical Arabic text -> presentation forms, still in logical order. Marks are dropped."""
    s = _MARKS.sub("", text)
    out = []
    n = len(s)
    for i, ch in enumerate(s):
        if ch not in _FORMS and ch != _TATWEEL:
            out.append(ch)
            continue
        if out and out[-1] == "":  # second half of a lam-alef pair, already drawn
            out.pop()
            continue
        prev_dual = i > 0 and _dual(s[i - 1])
        nxt = s[i + 1] if i + 1 < n else ""
        if ch == "\u0644" and (ch, nxt) in _LIGA:
            lig = _LIGA[(ch, nxt)]
            out.append(lig["fin"] if prev_dual and "fin" in lig else lig["iso"])
            out.append("")
            continue
        if ch == _TATWEEL:
            out.append(ch)
            continue
        f = _FORMS[ch]
        a = prev_dual and "fin" in f
        b = _dual(ch) and _joins_prev(nxt) if nxt else False
        key = "med" if (a and b) else "fin" if a else "init" if b else "iso"
        out.append(f.get(key) or f.get("iso") or ch)
    return "".join(c for c in out if c)


# ---- bidi (visual order of one line, paragraph direction right to left) ---------------------------

_MIRROR = str.maketrans("()[]{}<>", ")(][}{><")


def _cls(ch, prev=""):
    if ch in "%\u066A" and prev and _cls(prev) == "L" and prev.isdigit():
        return "L"  # a percent sign stays with the number before it
    if "\u0660" <= ch <= "\u0669" or "\u06F0" <= ch <= "\u06F9":
        return "L"  # Arabic-Indic digits read left to right, like 2024
    if "\u0600" <= ch <= "\u06FF" or "\uFB50" <= ch <= "\uFDFF" or "\uFE70" <= ch <= "\uFEFF":
        return "R"
    if ch.isalnum():
        return "L"
    return "N"


def visual_rtl(line):
    """Reorder one shaped line for drawing left to right in an RTL paragraph."""
    runs = []  # [class, text]
    for i, ch in enumerate(line):
        c = _cls(ch, line[i - 1] if i else "")
        if runs and runs[-1][0] == c:
            runs[-1][1] += ch
        else:
            runs.append([c, ch])
    # A neutral between two L runs joins them (1,000, 3.5, "Machine Learning"): spaces or one mark. Else it is R.
    for i, run in enumerate(runs):
        if run[0] == "N":
            left = runs[i - 1][0] if i > 0 else "R"
            right = runs[i + 1][0] if i + 1 < len(runs) else "R"
            run[0] = "L" if left == right == "L" and len(run[1].strip()) <= 1 else "R"
    merged = []
    for c, t in runs:
        if merged and merged[-1][0] == c:
            merged[-1][1] += t
        else:
            merged.append([c, t])
    return "".join(t if c == "L" else t[::-1].translate(_MIRROR) for c, t in reversed(merged))


# ---- fonts ---------------------------------------------------------------------------------------

def _font_file(bold):
    name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    explicit = getattr(settings, "DECK_HANDOUT_FONT_DIR", None) or os.getenv("DECK_HANDOUT_FONT_DIR", "")
    for d in ([explicit] if explicit else []) + list(_FONT_DIRS):
        path = os.path.join(d, name)
        if os.path.isfile(path):
            return path
    return None


def ensure_arabic_font():
    """Register the Arabic-capable fonts once. Returns (regular, bold) names or raises HandoutFontMissing."""
    names = pdfmetrics.getRegisteredFontNames()
    if FONT_NAME not in names:
        regular = _font_file(False)
        if not regular:
            raise HandoutFontMissing("no Arabic-capable TTF found")
        pdfmetrics.registerFont(TTFont(FONT_NAME, regular))
    if FONT_BOLD_NAME not in names:
        bold = _font_file(True)
        if bold:
            pdfmetrics.registerFont(TTFont(FONT_BOLD_NAME, bold))
        else:
            pdfmetrics.registerFont(TTFont(FONT_BOLD_NAME, _font_file(False)))
    return FONT_NAME, FONT_BOLD_NAME


def has_arabic(text):
    return any("\u0600" <= c <= "\u06FF" or "\uFB50" <= c <= "\uFEFF" for c in text or "")


# ---- document ------------------------------------------------------------------------------------

_TAGS = re.compile(r"<[^>]+>")


def _clean(text):
    return _TAGS.sub("", str(text or ""))[:MAX_TEXT].strip()


def _card_blocks(card, lang):
    """(kind, text) blocks of one card. Learner-safe: only fields public_card already exposes."""
    ar = lang == "ar"
    title = (card["title_ar"] if ar else "") or card["title"]
    body = (card["content_ar"] if ar else "") or card["content"]
    details = (card["details_ar"] if ar else {}) or card["details"]
    blocks = [("h", _clean(title)), ("p", _clean(body))]
    opts = details.get("options") if isinstance(details, dict) else None
    if isinstance(opts, list):
        texts = [_clean(o) for o in opts if isinstance(o, str)]
        if texts:
            blocks.append(("o", STRINGS[lang]["options"]))
            blocks += [("li", t) for t in texts]
    return [(k, t) for k, t in blocks if t]


def build_handout(deck_title, cards, lang):
    """PDF bytes. cards = list of public_card dicts (answer keys already removed). lang is en or ar."""
    cards = cards[:MAX_CARDS]
    s = STRINGS[lang]
    title = deck_title
    blocks = [("T", f"{s['handout']}: {title}")]
    for n, card in enumerate(cards, 1):
        blocks.append(("n", f"{s['card']} {n}"))
        blocks += _card_blocks(card, lang)
    needs_ar = any(has_arabic(t) for _k, t in blocks)
    if needs_ar:
        font, bold = ensure_arabic_font()
    else:
        font, bold = "Helvetica", "Helvetica-Bold"

    buf = io.BytesIO()
    page_w, page_h = A4
    margin = 20 * mm
    width = page_w - 2 * margin
    c = canvas.Canvas(buf, pagesize=A4, invariant=1)
    c.setTitle("Handout")
    y = page_h - margin

    sizes = {"T": 18, "n": 9, "h": 14, "p": 11, "o": 11, "li": 11}
    for kind, text in blocks:
        size = sizes[kind]
        face = bold if kind in ("T", "h", "o") else font
        lead = size * 1.45
        indent = 6 * mm if kind == "li" else 0
        rtl = has_arabic(text) or (lang == "ar" and kind in ("T", "n", "o"))
        lines = _wrap(text, face, size, width - indent)
        if y - lead * min(len(lines), 2) < margin:
            c.showPage()
            y = page_h - margin
        if kind in ("h", "T", "n"):
            y -= lead * 0.4
        for line in lines:
            if y - lead < margin:
                c.showPage()
                y = page_h - margin
            y -= lead
            c.setFont(face, size)
            if kind == "li":
                line = "- " + line if not rtl else line + " -"
            if rtl:
                c.drawRightString(page_w - margin - indent, y, visual_rtl(shape(line)))
            else:
                c.drawString(margin + indent, y, line)
    c.save()
    return buf.getvalue()


def _wrap(text, face, size, max_w):
    lines = []
    for para in text.splitlines() or [""]:
        cur = ""
        for word in para.split():
            trial = f"{cur} {word}".strip()
            if cur and pdfmetrics.stringWidth(shape(trial), face, size) > max_w:
                lines.append(cur)
                cur = word
            else:
                cur = trial
        lines.append(cur)
    return lines
