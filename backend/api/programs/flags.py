"""Feature flag for programs (ADR-P10-006). Off unless turned on.

Reads settings.PROGRAMS_ENABLED when set, else the PROGRAMS_ENABLED env var.
Rollback: unset the variable.
"""
import os

from django.conf import settings

_TRUE = ("1", "true", "yes", "on")


def programs_enabled() -> bool:
    value = getattr(settings, "PROGRAMS_ENABLED", None)
    if value is None:
        value = os.getenv("PROGRAMS_ENABLED", "")
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in _TRUE
