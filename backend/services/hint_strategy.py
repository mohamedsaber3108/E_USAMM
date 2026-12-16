"""Hint strategy seam (P27-04a). P27-15 (experiments) registers a provider here; nobody edits this file.

variant_for(user, kind) returns a variant id string. With no provider, or when a provider fails or
returns something that is not a known id, it returns "default". A variant may only change presentation
(wording or order of text styles). It never changes weights, mastery, gating or answer visibility.
"""

import logging
import re

logger = logging.getLogger(__name__)

DEFAULT = "default"
_PROVIDERS = {}
_VARIANT_ID = re.compile(r"^[a-z0-9_\-]{1,40}$")


def register_provider(kind, fn):
    """Set the function fn(user) -> variant id for this kind. A later call replaces the earlier one."""
    if not isinstance(kind, str) or not kind or not callable(fn):
        raise ValueError("kind must be a non-empty string and fn must be callable")
    _PROVIDERS[kind] = fn


def variant_for(user, kind):
    fn = _PROVIDERS.get(kind)
    if fn is None:
        return DEFAULT
    try:
        value = fn(user)
    except Exception:  # noqa: BLE001 - a provider fault never breaks a hint
        logger.warning("hint strategy provider failed: kind=%s", kind)
        return DEFAULT
    return value if isinstance(value, str) and _VARIANT_ID.match(value) else DEFAULT
