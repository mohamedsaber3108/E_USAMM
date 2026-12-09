"""P18-S2-T28: read-only launch state. Flag names and PASS or FAIL only, never values.

Each row says what the flag must be for the full launch (`target`) and what it is now.
`ok` is true when the current state matches the target. Rows with `kind` "key" only
say whether a secret is present (yes or no). Nothing here writes or reads a secret value.

Kinds, each read from the same source the code uses:
  bool / mode: a Django setting defined in config/settings/base.py.
  flag: a FeatureFlag key from api/admin_ai/flags.py, read with is_enabled (DB row or default).
  key: an env var, present or not.
A name that cannot be found shows state "unset" and never passes. Unknown is not "off".
"""

import os

from django.conf import settings

# (name, kind, target)
LAUNCH_FLAGS = (
    ("AI_CREDENTIALS_MASTER_KEY", "key", True),
    ("ADMIN_MFA_REQUIRED", "bool", True),
    ("AI_VAULT_ENABLED", "bool", True),
    ("AI_VAULT_STRICT", "bool", True),
    ("ORIGIN_CHECK_MODE", "mode", "enforce"),
    # services/entitlements.py enforcing() reads this DB flag, not a setting.
    ("entitlements.enforce", "flag", True),
    ("JOURNEY_V2_ENABLED", "bool", True),
    ("SIM_ENGINE_V2_ENABLED", "bool", True),
    ("KB_GROUNDING_ENABLED", "bool", True),
    ("PUBLISH_FLOOR_MODE", "mode", "block"),
    # Payments stay off until the owner decides (hard stop). Off is the expected state.
    ("PAYMENTS_ENABLED", "bool", False),
)

# Owner action id (docs/OWNER_ACTIONS.md) that blocks a row. Rows not listed need none.
BLOCKED_BY = {
    "AI_CREDENTIALS_MASTER_KEY": "OA-07",
    "AI_VAULT_ENABLED": "OA-07",
    "AI_VAULT_STRICT": "OA-07",
    "ADMIN_MFA_REQUIRED": "OA-08",
    "PAYMENTS_ENABLED": "OA-15",
}

_MISSING = object()


def _last_change(name, kind):
    """ISO time of the last DB change, only for DB flags. Settings and env have no history."""
    if kind != "flag":
        return None
    try:
        from api.admin_ai.models import FeatureFlag

        row = FeatureFlag.objects.filter(key=name).first()
        return row.updated_at.isoformat() if row else None
    except Exception:
        return None


def _read(name, kind):
    """Current value, or _MISSING when the name cannot be resolved."""
    if kind == "key":
        return bool(os.environ.get(name, "").strip())
    if kind == "flag":
        from api.admin_ai.flags import DEFAULTS, is_enabled

        if name not in DEFAULTS:
            return _MISSING
        try:
            return bool(is_enabled(name))
        except Exception:
            return _MISSING
    value = getattr(settings, name, _MISSING)
    if value is _MISSING:
        return _MISSING
    return bool(value) if kind == "bool" else str(value)


def build_launch_state():
    rows = []
    for name, kind, target in LAUNCH_FLAGS:
        current = _read(name, kind)
        extra = {"owner_action": BLOCKED_BY.get(name), "last_change": _last_change(name, kind)}
        if current is _MISSING:
            rows.append({"name": name, "state": "unset", "target": _label(kind, target), "ok": False, **extra})
            continue
        rows.append(
            {"name": name, "state": _label(kind, current), "target": _label(kind, target), "ok": current == target, **extra}
        )
    return {"flags": rows, "passed": sum(r["ok"] for r in rows), "total": len(rows)}


def _label(kind, value):
    if kind == "key":
        return "set" if value else "missing"
    if isinstance(value, bool):
        return "on" if value else "off"
    return value
