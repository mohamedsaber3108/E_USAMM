"""T-12a slice 1: read-only allow-list and kill switch for the admin AI chat.

READ_ONLY_ACTIONS is the only list of chat actions that may run. Any other action
the model or the keyword matcher picks is refused before its handler runs.
Add an action here only after a review (see .usam-ops/plan/reports/T12-tool-review.md).

Kill switch: env ADMIN_AI_OPERATOR_ENABLED.
Fails closed: unset, empty, unreadable or any other value = off.
Only 1/true/yes/on = on.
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

# P26 PR1: read tools of the admin copilot (api.admin_ai.copilot). They are not chat actions,
# so READ_ONLY_ACTIONS stays unchanged. A test pins this set to copilot.COPILOT_RULES.
COPILOT_READ_TOOLS = frozenset({
    "search_users",
    "search_courses",
    "search_orders",
    "search_enrolments",
    "platform_stats",
    "health_report",
    "list_drafts",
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
    # Fail closed: unset, empty, unreadable or unknown = off. Only an explicit true value = on.
    try:
        raw = str(os.environ.get("ADMIN_AI_OPERATOR_ENABLED", "")).strip().lower()
    except Exception:
        return False
    return raw in _ON


def _valid(action):
    # The model may return a list or dict; anything but a string or None is refused.
    return action is None or isinstance(action, str)


def is_allowed(action):
    return _valid(action) and action in READ_ONLY_ACTIONS


def is_no_tool(action):
    return _valid(action) and action in NO_TOOL_ACTIONS


# EDU-SEC-15: the model's tool arguments are untrusted input. Each allowed tool
# takes only these keys, with these types and bounds; anything else is dropped
# or refused before a handler runs.
_TEXT = (str, 200)
PARAM_RULES = {
    "list_courses": {"search": _TEXT, "page": ("int", 1, 1000), "page_size": ("int", 1, 50), "type": _TEXT},
    "show_analytics": {"type": _TEXT},
    "analyze_weak_courses": {},
    "improve_course": {"course_id": ("int", 1, 10**9)},
    "create_course": {
        "title": _TEXT, "title_ar": _TEXT, "description": (str, 2000), "description_ar": (str, 2000),
        "difficulty": ("choice", "beginner", "intermediate", "advanced"),
        "card_count": ("int", 5, 100), "domain": _TEXT,
    },
    "create_bundle": {
        "title": _TEXT, "title_ar": _TEXT, "description": (str, 2000), "description_ar": (str, 2000),
        "difficulty": ("choice", "beginner", "intermediate", "advanced"),
        "course_count": ("int", 1, 20), "topic": _TEXT, "domain": _TEXT,
    },
    "create_roadmap": {"topic": _TEXT, "title": _TEXT},
    "help": {},
}


class ToolArgumentError(ValueError):
    """A tool argument broke its rule; the message names the key, never echoes the value."""


def validate_params(action, params, rules=None):
    """Return a clean copy of params for an allowed action, or raise ToolArgumentError.

    rules: optional rule table (the copilot passes its own); default is PARAM_RULES.
    """
    rules = PARAM_RULES.get(action, {}) if rules is None else rules
    if params is None:
        return {}
    if not isinstance(params, dict):
        raise ToolArgumentError("parameters must be an object")
    clean = {}
    for key, value in params.items():
        rule = rules.get(key)
        if rule is None or value is None:
            continue  # unknown keys are dropped, never passed on
        kind = rule[0]
        if kind is str:
            if not isinstance(value, str):
                raise ToolArgumentError(f"{key} must be text")
            value = value.strip()
            if len(value) > rule[1]:
                raise ToolArgumentError(f"{key} is too long")
        elif kind == "int":
            if isinstance(value, bool) or not isinstance(value, (int, str)):
                raise ToolArgumentError(f"{key} must be a whole number")
            try:
                value = int(value)
            except ValueError as exc:
                raise ToolArgumentError(f"{key} must be a whole number") from exc
            if not rule[1] <= value <= rule[2]:
                raise ToolArgumentError(f"{key} must be between {rule[1]} and {rule[2]}")
        elif kind == "choice":
            if value not in rule[1:]:
                raise ToolArgumentError(f"{key} must be one of: {', '.join(rule[1:])}")
        clean[key] = value
    return clean
