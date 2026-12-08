"""Practice v2 flag (ADR-P14-005). Default off, fails closed."""

from django.conf import settings

_ON_VALUES = ("1", "true", "yes", "on")


def practice_v2_flag(raw):
    """Parse a raw env value. Only an explicit on value turns the flag on.

    None, empty, typos ("ture"), trailing junk ("TRUE;") and non-strings are off.
    Surrounding spaces and letter case are ignored.
    """
    if not isinstance(raw, str):
        return False
    return raw.strip().lower() in _ON_VALUES


def assess_v2_enabled():
    """True only when settings.ASSESS_V2_ENABLED is exactly True (P20-A6)."""
    return getattr(settings, "ASSESS_V2_ENABLED", False) is True


def practice_v2_enabled():
    """True only when settings.PRACTICE_V2_ENABLED is exactly True."""
    return getattr(settings, "PRACTICE_V2_ENABLED", False) is True
