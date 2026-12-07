"""P06 S2 T08: AdminModule registry. One list says which sidebar items depend on a
feature switch (flags.MODULES key) and/or a health check. The sidebar hides an item
when its switch is off or its health check fails. Hiding is a menu hint only: the
route and its server permission are unchanged.

An item that is not listed here is always shown (dashboard, flags, audit log, ...), so
staff cannot hide the page they need to turn a module back on.
"""

import logging
from dataclasses import dataclass
from typing import Callable, Optional

from .flags import is_enabled

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class AdminModule:
    key: str  # equals navConfig labelKey
    flag: Optional[str] = None  # flags.MODULES key
    health: Optional[Callable[[], bool]] = None  # returns True when healthy


# shortcut: no module has a health check yet. Add `health=` when a module has a cheap, real probe.
REGISTRY = (
    AdminModule("courses", flag="courses"),
    AdminModule("learningPaths", flag="learning_paths"),
    AdminModule("roadmaps", flag="roadmaps"),
    AdminModule("knowledge", flag="knowledge_library"),
    AdminModule("bundles", flag="bundles"),
    AdminModule("certificates", flag="certificates"),
    AdminModule("challenges", flag="gamification"),
    AdminModule("xpRules", flag="gamification"),
    AdminModule("leaderboardAnalytics", flag="analytics"),
    AdminModule("simulationGenerator", flag="simulations"),
    AdminModule("simulationScenarios", flag="simulations"),
)


def module_status(user=None):
    """[{key, visible, reason}] for every registered module. reason: '' | 'disabled' | 'unhealthy'."""
    out = []
    for m in REGISTRY:
        reason = ""
        if m.flag is not None and not is_enabled(m.flag, user):
            reason = "disabled"
        elif m.health is not None:
            try:
                healthy = bool(m.health())
            except Exception:  # a failing probe hides the item; it must not break the menu
                logger.warning("admin module health check failed: %s", m.key, exc_info=True)
                healthy = False
            if not healthy:
                reason = "unhealthy"
        out.append({"key": m.key, "visible": reason == "", "reason": reason})
    return out
