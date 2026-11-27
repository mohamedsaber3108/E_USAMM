"""Mask e-mail addresses and phone numbers before text goes to an AI model or a log.

Regex only. It does not mask names or postal addresses. Add name masking
when ai_context passes the user's name in (T-05b follow-up).
"""

import os
import re

_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
# Phones, in three shapes (\d also matches Arabic-Indic digits):
#   international: + or 00, then 10-15 digits with single spaces, dashes or brackets between;
#   Egypt without +: 20 then 10 digits;
#   local: 0 then 9-10 more digits, with single spaces or dashes between groups.
# Dates such as 2026-11-27 and short numbers are not matched.
_PHONE = re.compile(
    r"(?<!\d)(?:\+|00)\d(?:[ ()-]{0,2}\d){9,14}(?!\d)"
    r"|(?<!\d)20\d{10}(?!\d)"
    r"|(?<!\d)[0\u0660]\d{2}(?:[ -]?\d){7,8}(?!\d)"
)


def masking_enabled() -> bool:
    return os.environ.get("AI_MASK_PII", "1").strip().lower() not in ("0", "false", "no", "off")


def mask_pii(text):
    """Return text with e-mails as [email] and phones as [phone]. Non-strings pass through."""
    if not isinstance(text, str) or not text or not masking_enabled():
        return text
    return _PHONE.sub("[phone]", _EMAIL.sub("[email]", text))
