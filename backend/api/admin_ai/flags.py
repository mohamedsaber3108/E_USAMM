"""T-11c module registry and feature flags.

MODULES is the one list of switchable modules. A key not listed here cannot be set.
A module with no FeatureFlag row uses its default. The list is written by hand;
add a row when a module gets a switch.

Not enforced yet: no feature reads is_enabled() in this PR, so a switch is only
recorded. Wiring each module to its switch is a follow-up.
"""

from .models import FeatureFlag

# (key, group, default_enabled)
MODULES = (
    ("courses", "learn", True),
    ("learning_paths", "learn", True),
    ("bundles", "learn", True),
    ("practice", "practice", True),
    ("simulations", "practice", True),
    ("ai_coach", "guidance", True),
    ("roadmaps", "guidance", True),
    ("gamification", "progress", True),
    ("certificates", "progress", True),
    ("analytics", "progress", True),
    ("knowledge_library", "discover", True),
)

DEFAULTS = {key: default for key, _group, default in MODULES}


def is_enabled(key):
    """True if the module is on.

    Unknown key: False (fail closed). Known key with no row: its default.
    A database error is raised, not swallowed. Callers that wire a feature to
    this switch must decide what to do then; the follow-up PR that enforces
    switches settles it (default proposal: treat the module as on, log it).
    """
    if key not in DEFAULTS:
        return False
    row = FeatureFlag.objects.filter(key=key).first()
    return row.enabled if row else DEFAULTS[key]


def build_status():
    """List of {key, group, enabled, default, reason, updated_at, enforced}."""
    rows = {r.key: r for r in FeatureFlag.objects.all()}
    out = []
    for key, group, default in MODULES:
        row = rows.get(key)
        out.append({
            "key": key,
            "group": group,
            "enabled": row.enabled if row else default,
            "default": default,
            "reason": row.reason if row else "",
            "updated_at": row.updated_at.isoformat() if row else None,
            "enforced": False,
        })
    return out
