"""P05 slice 2 kill switches. All default off and fail closed: only an exact True turns one on.

Each is a Django setting read from an env var in config/settings/base.py:
  SIM_REWIND_ENABLED       rewind and branch (P05 T10)
  SIM_DEBRIEF_CHAT_ENABLED grounded debrief chat (P05 T13)
  SIM_DAILY_ENABLED        run ranking, Daily Challenge, leaderboard (P05 T14)
They sit under SIM_ENGINE_V2_ENABLED: with that off every v2 route is 404 anyway.
"""
from django.conf import settings


def _on(name):
    return getattr(settings, name, False) is True


def rewind_enabled():
    return _on('SIM_REWIND_ENABLED')


def debrief_chat_enabled():
    return _on('SIM_DEBRIEF_CHAT_ENABLED')


def daily_enabled():
    return _on('SIM_DAILY_ENABLED')


def db_specs_enabled():
    """P25-A0: load_spec reads published ScenarioSpec rows first (ADR-P25-001)."""
    return _on('SIM_DB_SPECS_ENABLED')


def v3_kinds_enabled():
    """P25-A1 model kinds (queue_ops, stakeholder_roleplay, investigation)."""
    return _on('SIM_V3_KINDS_ENABLED')
