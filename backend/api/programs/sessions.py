"""P10-S2-T06: ProgramSession helpers (link list validation and output).

Link lists are JSON: [{"title_en": "...", "title_ar": "...", "url": "https://..."}].
Only http and https URLs are accepted, so a stored link can never run script.
"""
from urllib.parse import urlparse

from django.core.exceptions import ValidationError

MAX_LINKS = 20
LINK_KEYS = {"title_en", "title_ar", "url"}


def validate_link_list(value):
    if value in (None, ""):
        return
    if not isinstance(value, list):
        raise ValidationError("Must be a list of links.")
    if len(value) > MAX_LINKS:
        raise ValidationError(f"At most {MAX_LINKS} links.")
    for link in value:
        if not isinstance(link, dict):
            raise ValidationError("Each link must be an object.")
        extra = set(link) - LINK_KEYS
        if extra:
            raise ValidationError(f"Unknown link keys: {', '.join(sorted(map(str, extra)))}.")
        for key in LINK_KEYS:
            if key in link and not isinstance(link[key], str):
                raise ValidationError(f"{key} must be text.")
        if not (link.get("title_en") or "").strip():
            raise ValidationError("Each link needs title_en.")
        if len(link.get("title_en", "")) > 200 or len(link.get("title_ar", "")) > 200:
            raise ValidationError("Link titles are at most 200 characters.")
        url = (link.get("url") or "").strip()
        parsed = urlparse(url)
        if len(url) > 500 or parsed.scheme not in ("http", "https") or not parsed.netloc:
            raise ValidationError("Each link needs an http or https URL (500 characters at most).")


def validate_http_url(value):
    if not value:
        return
    parsed = urlparse(value)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValidationError("Enter an http or https URL.")


def safe_http_url(value):
    """Output guard: the URL when it is http(s), else an empty string."""
    try:
        validate_http_url(value)
    except ValidationError:
        return ""
    return value or ""


def link_payload(links, lang):
    """Public shape of a link list, titled in the asked language."""
    ar = (lang or "").lower().startswith("ar")
    return [
        {"title": (l.get("title_ar") if ar and l.get("title_ar") else l.get("title_en", "")), "url": safe_http_url(l.get("url", ""))}
        for l in (links or [])
    ]
