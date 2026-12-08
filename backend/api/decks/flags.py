"""Feature flag for lecture decks (ADR-P21-001). Off unless turned on.

Reads settings.DECKS_ENABLED when set, else the DECKS_ENABLED env var.
Rollback: unset the variable.
"""
import os

from django.conf import settings

_TRUE = ("1", "true", "yes", "on")


def decks_enabled() -> bool:
    value = getattr(settings, "DECKS_ENABLED", None)
    if value is None:
        value = os.getenv("DECKS_ENABLED", "")
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in _TRUE
