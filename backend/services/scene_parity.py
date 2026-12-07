"""EN/AR parity checks on one scene spec (P17 T3). Pure Python, mode warn.

check_parity(spec, glossary=None) returns a list of results:
  {"check": str, "status": "pass" | "fail" | "not_run", "path": str, "detail": str}
A "not_run" result is never a pass: summarize() counts it apart and sets complete=False.
Meaning (does the Arabic say the same thing) needs a judge that does not exist yet, so it is always not_run.
"""
import re
import unicodedata
from decimal import Decimal, InvalidOperation

RATIO_MIN, RATIO_MAX = 0.8, 1.5

_DIGIT = "0-9\u0660-\u0669\u06f0-\u06f9"
_NUMBER_RE = re.compile(rf"[{_DIGIT}]+(?:[.,\u066b\u066c][{_DIGIT}]+)*")
_CODE_RE = re.compile(r"`([^`]+)`")
_UNIT_RE = re.compile(rf"[{_DIGIT}]\s*([A-Za-z%\u00b0\u00b5]+)")


def _result(check, status, path, detail=""):
    return {"check": check, "status": status, "path": path, "detail": detail}


def number_value(token):
    """Value of a numeral in Western or Arabic-Indic digits, so '٣٫٥' equals '3.5' and '1,000' equals '١٬٠٠٠'."""
    s = "".join(str(unicodedata.digit(c)) if c.isdigit() else c for c in token)
    s = s.replace("\u066c", ",").replace("\u066b", ".")
    if re.fullmatch(r"\d{1,3}(,\d{3})+", s):
        s = s.replace(",", "")
    s = s.replace(",", ".")
    try:
        return Decimal(s).normalize()
    except InvalidOperation:
        return None


def _numbers(text):
    return sorted(v for v in (number_value(m) for m in _NUMBER_RE.findall(_CODE_RE.sub(" ", text))) if v is not None)


def _codes(text):
    return sorted(_CODE_RE.findall(text))


def _units(text):
    return sorted(u.lower() for u in _UNIT_RE.findall(_CODE_RE.sub(" ", text)))


def _pairs(spec):
    """(path, en, ar) for every text pair in the scene."""
    out = []
    for i, el in enumerate(spec.get("elements") or []):
        out.append((f"elements[{i}].label", el.get("label")))
    for i, beat in enumerate(spec.get("beats") or []):
        out.append((f"beats[{i}].text", beat.get("text")))
        if isinstance(beat.get("check"), dict):
            out.append((f"beats[{i}].check.prompt", beat["check"].get("prompt")))
    return [(p, v.get("en") or "", v.get("ar") or "") for p, v in out if isinstance(v, dict)]


def _count_checks(spec, results):
    groups = {
        "beat_count": [b.get("text") for b in spec.get("beats") or []],
        "element_count": [e.get("label") for e in spec.get("elements") or []],
        "label_count": [e.get("label") for e in spec.get("elements") or []],
    }
    for name, vals in groups.items():
        en = sum(1 for v in vals if isinstance(v, dict) and str(v.get("en") or "").strip())
        ar = sum(1 for v in vals if isinstance(v, dict) and str(v.get("ar") or "").strip())
        total = len(vals)
        ok = en == ar == total
        results.append(_result(name, "pass" if ok else "fail", "spec", f"total {total}, en {en}, ar {ar}"))


def check_parity(spec, glossary=None):
    if not isinstance(spec, dict):
        return [_result("spec", "fail", "spec", "spec must be an object")]
    results = []
    _count_checks(spec, results)

    for i, beat in enumerate(spec.get("beats") or []):
        text = beat.get("text") if isinstance(beat, dict) else None
        if not isinstance(text, dict):
            continue
        en, ar = str(text.get("en") or "").strip(), str(text.get("ar") or "").strip()
        p = f"beats[{i}].text"
        if not en or not ar:
            results.append(_result("length_ratio", "fail", p, "one language is empty"))
            continue
        ratio = len(ar) / len(en)
        ok = RATIO_MIN <= ratio <= RATIO_MAX
        results.append(_result("length_ratio", "pass" if ok else "fail", p, f"ar/en = {ratio:.2f}, allowed {RATIO_MIN} to {RATIO_MAX}"))

    for path, en, ar in _pairs(spec):
        ne, na = _numbers(en), _numbers(ar)
        results.append(_result("numbers", "pass" if ne == na else "fail", path, f"en {[str(n) for n in ne]}, ar {[str(n) for n in na]}"))
        ce, ca = _codes(en), _codes(ar)
        results.append(_result("code_text", "pass" if ce == ca else "fail", path, f"en {ce}, ar {ca}"))
        # shortcut: a Latin unit after a number must also appear in the Arabic text; an Arabic-word unit is not compared.
        missing = [u for u in _units(en) if u not in ar.lower()]
        results.append(_result("units", "fail" if missing else "pass", path, f"missing in ar: {missing}" if missing else ""))

    if glossary is None:
        results.append(_result("glossary", "not_run", "spec", "no glossary given (TermBase is P17 T9)"))
    else:
        for i, beat in enumerate(spec.get("beats") or []):
            text = beat.get("text") if isinstance(beat, dict) else None
            if not isinstance(text, dict):
                continue
            for term in glossary:
                en_term = term.get("en") if isinstance(term, dict) else None
                if not en_term or not re.search(r"(?<!\w)" + re.escape(en_term) + r"(?!\w)", str(text.get("en") or ""), re.I):
                    continue
                forms = [f for f in [term.get("ar"), *(term.get("ar_variants") or [])] if isinstance(f, str) and f]
                ar_text = str(text.get("ar") or "")
                ok = any(f in ar_text for f in forms)
                detail = f"term '{en_term}'"
                if ok and term.get("keep_english_in_parentheses") and f"({en_term})".lower() not in ar_text.lower():
                    ok, detail = False, f"term '{en_term}' must be followed by ({en_term})"
                results.append(_result("glossary", "pass" if ok else "fail", f"beats[{i}].text.ar", detail))

    results.append(_result("meaning", "not_run", "spec", "no meaning judge yet (slice 2)"))
    return results


def termbase_glossary(domain=None):
    """Glossary list from the knowledge.Term table (P17 T9): global terms plus the domain's own.

    A domain term replaces a global term with the same English text. Reads the database.
    """
    from django.db.models import Q

    from api.knowledge.models import Term

    q = Q(domain__isnull=True) | Q(domain=domain) if domain is not None else Q(domain__isnull=True)
    chosen = {}
    for t in Term.objects.filter(q).order_by("en"):
        key = t.en.lower()
        if key not in chosen or t.domain_id is not None:
            chosen[key] = t
    return [
        {"en": t.en, "ar": t.ar, "ar_variants": list(t.ar_variants or []),
         "keep_english_in_parentheses": t.keep_english_in_parentheses}
        for t in chosen.values()
    ]


def check_parity_with_termbase(spec, domain=None):
    """check_parity with the glossary read from the termbase. An empty termbase gives glossary not_run."""
    return check_parity(spec, glossary=termbase_glossary(domain) or None)


def summarize(results):
    """Counts by status. complete is True only when nothing is not_run and nothing failed."""
    counts = {"pass": 0, "fail": 0, "not_run": 0}
    for r in results:
        counts[r["status"]] += 1
    counts["complete"] = counts["fail"] == 0 and counts["not_run"] == 0
    return counts
