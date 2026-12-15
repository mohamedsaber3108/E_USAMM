"""Link governance for admin-entered public links (P07-S2-T10).

A link is allowed when it is
  - a site path: one leading slash, no second slash or backslash, or
  - an https URL whose host is on settings.LINK_ALLOWED_HOSTS (default: none).
Everything else is refused: javascript:, data:, vbscript:, http:, protocol-relative
(//host), control characters, user-info in the URL, and open-redirect shapes
(a query value that is itself a URL or a //host).
"""

from urllib.parse import parse_qsl, urlsplit

from django.conf import settings
from django.core.exceptions import ValidationError

MAX_LINK_LENGTH = 500


def _open_redirect_shape(query):
    for _name, value in parse_qsl(query, keep_blank_values=True):
        v = value.strip().lower()
        if v.startswith(("//", "\\\\", "http:", "https:", "javascript:", "data:")):
            return True
    return False


def validate_public_link(value):
    """Raise ValidationError unless value is an allowed link. An empty value is allowed."""
    if value in (None, ""):
        return
    if not isinstance(value, str) or len(value) > MAX_LINK_LENGTH:
        raise ValidationError("Link is too long or not text.")
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in value) or value != value.strip() or "\\" in value:
        raise ValidationError("Link has control characters, spaces at the ends or a backslash.")
    parts = urlsplit(value)
    if parts.scheme == "" and parts.netloc == "":
        if not value.startswith("/") or value.startswith("//"):
            raise ValidationError("A site link must start with one slash.")
    elif parts.scheme == "https" and parts.netloc:
        allowed = {h.lower() for h in getattr(settings, "LINK_ALLOWED_HOSTS", [])}
        if parts.username or parts.password or (parts.hostname or "").lower() not in allowed:
            raise ValidationError("This host is not on the allowed list.")
    else:
        raise ValidationError("Only site paths and allowed https links are accepted.")
    if _open_redirect_shape(parts.query):
        raise ValidationError("A link may not carry another URL in its query.")
