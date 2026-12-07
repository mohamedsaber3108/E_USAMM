"""Kill switch for lesson discussions (P03 A4b). Off unless turned on.

Reads settings.DISCUSSIONS_ENABLED when set, else the DISCUSSIONS_ENABLED env var.
Rollback: unset the variable. Stored threads stay in the database.
"""
import os

from django.conf import settings

_TRUE = ("1", "true", "yes", "on")


def discussions_enabled() -> bool:
    value = getattr(settings, "DISCUSSIONS_ENABLED", None)
    if value is None:
        value = os.getenv("DISCUSSIONS_ENABLED", "")
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in _TRUE
