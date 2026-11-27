"""T-12a slice 1: read-only allow-list and kill switch for the admin AI chat.

READ_ONLY_ACTIONS is the only list of chat actions that may run. Any other action
the model or the keyword matcher picks is refused before its handler runs.
Add an action here only after a review (see .usam-ops/plan/reports/T12-tool-review.md).

Kill switch: env ADMIN_AI_OPERATOR_ENABLED.
Unset or empty = on (the chat is live today; the allow-list already blocks every write).
1/true/yes/on = on. 0/false/no/off = off. Any other value = off (fail closed).
"""

import os

READ_ONLY_ACTIONS = frozenset({
    "list_courses",
    "show_analytics",
    "analyze_weak_courses",
    "improve_course",
    "create_course",  # preview only: plan stored in cache, confirm stays blocked
    "create_bundle",  # preview only
    "create_roadmap",
    "help",
})

# Not tools: the matcher or model found nothing to run. The caller shows its text answer.
NO_TOOL_ACTIONS = frozenset({None, "", "unknown", "none"})

_ON = {"1", "true", "yes", "on"}
_OFF = {"0", "false", "no", "off"}

DISABLED_MESSAGE = (
    "The admin AI assistant is switched off right now. "
    "Ask the server owner to turn it back on."
)
REFUSED_MESSAGE = (
    "I can only read data in this version, so I cannot run '{action}'. "
    "Allowed: list courses, show analytics, analyze weak courses, "
    "improve course (quality report), create roadmap, preview a course plan, preview a bundle plan, help."
)


def operator_enabled():
    raw = os.environ.get("ADMIN_AI_OPERATOR_ENABLED", "").strip().lower()
    # empty = on; "off" values and anything unreadable = off
    return raw == "" or raw in _ON


def _valid(action):
    # The model may return a list or dict; anything but a string or None is refused.
    return action is None or isinstance(action, str)


def is_allowed(action):
    return _valid(action) and action in READ_ONLY_ACTIONS


def is_no_tool(action):
    return _valid(action) and action in NO_TOOL_ACTIONS
