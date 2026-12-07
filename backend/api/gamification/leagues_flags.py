"""Kill switch for weekly leagues. Off unless turned on.

Reads settings.LEAGUES_ENABLED when set, else the LEAGUES_ENABLED env var.
Rollback: unset the variable.
"""
import os

from django.conf import settings

_TRUE = ("1", "true", "yes", "on")


def leagues_enabled() -> bool:
    value = getattr(settings, "LEAGUES_ENABLED", None)
    if value is None:
        value = os.getenv("LEAGUES_ENABLED", "")
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in _TRUE
