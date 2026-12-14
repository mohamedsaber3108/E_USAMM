"""Feature flag for lecture decks (ADR-P21-001). Off unless turned on.

Reads settings.DECKS_ENABLED when set, else the DECKS_ENABLED env var.
Rollback: unset the variable.
"""
import os

from django.conf import settings

_TRUE = ("1", "true", "yes", "on")


def _flag(name: str) -> bool:
    value = getattr(settings, name, None)
    if value is None:
        value = os.getenv(name, "")
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in _TRUE


def decks_enabled() -> bool:
    return _flag("DECKS_ENABLED")


def live_sessions_enabled() -> bool:
    """Live session HTTP routes and poll fallback (RQ-065): decks on AND the live flag on. Needs no websocket package."""
    return decks_enabled() and live_realtime_enabled()


def live_realtime_enabled() -> bool:
    """Live classroom websocket route (ADR-P21-002). Off unless turned on."""
    return _flag("LIVE_REALTIME_ENABLED")
