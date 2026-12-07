"""P18 T13: AI kill switches. One global switch and one per task, kept on PlatformSettings.

Everything is on by default. A switch read that fails (database down) leaves the AI on and
logs it: the switch is a staff tool, and a broken read must not take the site's AI down.
"""

import logging

logger = logging.getLogger(__name__)

# Shown to the learner in place of an answer. English first, then Arabic.
SWITCHED_OFF_TEXT = (
    "The AI assistant is switched off for now. Please try again later. "
    "المساعد الذكي متوقف مؤقتا الآن. يرجى المحاولة مرة أخرى لاحقا."
)


def _settings():
    from api.core.models import PlatformSettings

    return PlatformSettings.objects.filter(pk=1).first()


def is_off(task=None):
    """True when the global switch is off, or `task` (a TaskType value) is switched off."""
    try:
        ps = _settings()
        if ps is None:
            return False
        if not ps.ai_enabled:
            return True
        return bool(task) and task in (ps.ai_disabled_tasks or [])
    except Exception:
        logger.exception("AI switch read failed; leaving AI on")
        return False


def snapshot():
    """{'enabled': bool, 'disabled_tasks': [str]} for the admin page."""
    ps = _settings()
    if ps is None:
        return {"enabled": True, "disabled_tasks": []}
    return {"enabled": bool(ps.ai_enabled), "disabled_tasks": sorted(ps.ai_disabled_tasks or [])}
