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


def _on_with_assignments(name: str) -> bool:
    value = getattr(settings, name, None)
    if value is None:
        value = os.getenv(name, "")
    if not isinstance(value, bool):
        value = str(value).strip().lower() in _TRUE
    return value and assignments_enabled()


def ai_grading_enabled() -> bool:
    """P19-A7-T4: AI grading suggestion (draft for the grader). Off unless PROGRAMS_AI_GRADING_ENABLED is set. Needs assignments on."""
    return _on_with_assignments("PROGRAMS_AI_GRADING_ENABLED")


def assessment_gate_enabled() -> bool:
    """P19-A7-T5: pre/post and exam gate. Off unless PROGRAMS_ASSESSMENT_GATE_ENABLED is set. Needs assignments on."""
    return _on_with_assignments("PROGRAMS_ASSESSMENT_GATE_ENABLED")


def disputes_enabled() -> bool:
    """P19-A7-T6: grade disputes. Off unless PROGRAMS_DISPUTES_ENABLED is set. Needs assignments on."""
    return _on_with_assignments("PROGRAMS_DISPUTES_ENABLED")


def integrity_enabled() -> bool:
    """P19-A7-T7: integrity flags (staff only, advisory). Off unless PROGRAMS_INTEGRITY_ENABLED is set. Needs assignments on."""
    return _on_with_assignments("PROGRAMS_INTEGRITY_ENABLED")


def feedback_mail_enabled() -> bool:
    """C9 (A6-T4): mail the learner their released grade feedback, through the outbox. Off unless PROGRAMS_FEEDBACK_MAIL_ENABLED is set. Needs assignments on."""
    return _on_with_assignments("PROGRAMS_FEEDBACK_MAIL_ENABLED")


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


def cert_rules_enabled() -> bool:
    """P19-A9-T3: certificate issue rules, batch approval, revoke and overview (staff API). Off unless PROGRAMS_CERT_RULES_ENABLED is set. Needs cohorts on."""
    value = getattr(settings, "PROGRAMS_CERT_RULES_ENABLED", None)
    if value is None:
        value = os.getenv("PROGRAMS_CERT_RULES_ENABLED", "")
    if not isinstance(value, bool):
        value = str(value).strip().lower() in _TRUE
    return value and cohorts_enabled()


def builder_enabled() -> bool:
    """B1a: AI program builder (staff API). Off unless PROGRAM_BUILDER_ENABLED is set. Needs programs on."""
    value = getattr(settings, "PROGRAM_BUILDER_ENABLED", None)
    if value is None:
        value = os.getenv("PROGRAM_BUILDER_ENABLED", "")
    if not isinstance(value, bool):
        value = str(value).strip().lower() in _TRUE
    return value and programs_enabled()


def programs_enabled() -> bool:
    value = getattr(settings, "PROGRAMS_ENABLED", None)
    if value is None:
        value = os.getenv("PROGRAMS_ENABLED", "")
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in _TRUE
