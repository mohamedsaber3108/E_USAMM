"""Feature flag for programs (ADR-P10-006). Off unless turned on.

Reads settings.PROGRAMS_ENABLED when set, else the PROGRAMS_ENABLED env var.
Rollback: unset the variable.
"""
import os

from django.conf import settings

_TRUE = ("1", "true", "yes", "on")


def cohorts_enabled() -> bool:
    """P19: cohorts. Off unless PROGRAMS_COHORTS_ENABLED is set. Needs programs on as well."""
    value = getattr(settings, "PROGRAMS_COHORTS_ENABLED", None)
    if value is None:
        value = os.getenv("PROGRAMS_COHORTS_ENABLED", "")
    if not isinstance(value, bool):
        value = str(value).strip().lower() in _TRUE
    return value and programs_enabled()


def versions_enabled() -> bool:
    """P19-A3: versions and price band. Off unless PROGRAMS_VERSIONS_ENABLED is set. Needs programs on."""
    value = getattr(settings, "PROGRAMS_VERSIONS_ENABLED", None)
    if value is None:
        value = os.getenv("PROGRAMS_VERSIONS_ENABLED", "")
    if not isinstance(value, bool):
        value = str(value).strip().lower() in _TRUE
    return value and programs_enabled()


def materials_enabled() -> bool:
    """P19-A2: cohort materials. Off unless PROGRAMS_MATERIALS_ENABLED is set. Needs cohorts on as well."""
    value = getattr(settings, "PROGRAMS_MATERIALS_ENABLED", None)
    if value is None:
        value = os.getenv("PROGRAMS_MATERIALS_ENABLED", "")
    if not isinstance(value, bool):
        value = str(value).strip().lower() in _TRUE
    return value and cohorts_enabled()


def learner_path_enabled() -> bool:
    """P19-A2-T3/T4: learner path, instructor /teach page and deck materials. Off unless PROGRAMS_LEARNER_PATH_ENABLED is set. Needs materials on."""
    value = getattr(settings, "PROGRAMS_LEARNER_PATH_ENABLED", None)
    if value is None:
        value = os.getenv("PROGRAMS_LEARNER_PATH_ENABLED", "")
    if not isinstance(value, bool):
        value = str(value).strip().lower() in _TRUE
    return value and materials_enabled()


def automations_enabled() -> bool:
    """P19-A5-T3: cohort mail automations. Off unless PROGRAMS_AUTOMATIONS_ENABLED is set. Needs cohorts on."""
    value = getattr(settings, "PROGRAMS_AUTOMATIONS_ENABLED", None)
    if value is None:
        value = os.getenv("PROGRAMS_AUTOMATIONS_ENABLED", "")
    if not isinstance(value, bool):
        value = str(value).strip().lower() in _TRUE
    return value and cohorts_enabled()


def learner_state_enabled() -> bool:
    """P19-A6: learner states, join clicks, at-risk tasks. Off unless PROGRAMS_LEARNER_STATE_ENABLED is set. Needs cohorts on."""
    value = getattr(settings, "PROGRAMS_LEARNER_STATE_ENABLED", None)
    if value is None:
        value = os.getenv("PROGRAMS_LEARNER_STATE_ENABLED", "")
    if not isinstance(value, bool):
        value = str(value).strip().lower() in _TRUE
    return value and cohorts_enabled()


def dashboard_enabled() -> bool:
    """P19-A6-T4: cohort dashboard and instructor view. Off unless PROGRAMS_DASHBOARD_ENABLED is set. Needs cohorts on."""
    value = getattr(settings, "PROGRAMS_DASHBOARD_ENABLED", None)
    if value is None:
        value = os.getenv("PROGRAMS_DASHBOARD_ENABLED", "")
    if not isinstance(value, bool):
        value = str(value).strip().lower() in _TRUE
    return value and cohorts_enabled()


def assignments_enabled() -> bool:
    """P19-A7: assignments, submissions, grader queue. Off unless PROGRAMS_ASSIGNMENTS_ENABLED is set. Needs cohorts on."""
    value = getattr(settings, "PROGRAMS_ASSIGNMENTS_ENABLED", None)
    if value is None:
        value = os.getenv("PROGRAMS_ASSIGNMENTS_ENABLED", "")
    if not isinstance(value, bool):
        value = str(value).strip().lower() in _TRUE
    return value and cohorts_enabled()


def masar_context_enabled() -> bool:
    """P22-A1: Masar reads the learner's own program context. Off unless PROGRAMS_MASAR_CONTEXT_ENABLED is set. Needs cohorts on."""
    value = getattr(settings, "PROGRAMS_MASAR_CONTEXT_ENABLED", None)
    if value is None:
        value = os.getenv("PROGRAMS_MASAR_CONTEXT_ENABLED", "")
    if not isinstance(value, bool):
        value = str(value).strip().lower() in _TRUE
    return value and cohorts_enabled()


def sponsors_enabled() -> bool:
    """P19-A9-T2 / A4-T6: sponsors and seat pools (staff API). Off unless PROGRAMS_SPONSORS_ENABLED is set. Needs cohorts on."""
    value = getattr(settings, "PROGRAMS_SPONSORS_ENABLED", None)
    if value is None:
        value = os.getenv("PROGRAMS_SPONSORS_ENABLED", "")
    if not isinstance(value, bool):
        value = str(value).strip().lower() in _TRUE
    return value and cohorts_enabled()


def programs_enabled() -> bool:
    value = getattr(settings, "PROGRAMS_ENABLED", None)
    if value is None:
        value = os.getenv("PROGRAMS_ENABLED", "")
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in _TRUE
