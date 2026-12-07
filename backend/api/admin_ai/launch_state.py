"""P18-S2-T28: read-only launch state. Flag names and PASS or FAIL only, never values.

Each row says what the flag must be for the full launch (`target`) and what it is now.
`ok` is true when the current state matches the target. Rows with `kind` "key" only
say whether a secret is present (yes or no). Nothing here writes or reads a secret value.
"""

import os

from django.conf import settings

# (name, kind, target)  kind: "bool" setting, "mode" setting, "key" env var presence.
LAUNCH_FLAGS = (
    ("AI_CREDENTIALS_MASTER_KEY", "key", True),
    ("ADMIN_MFA_REQUIRED", "bool", True),
    ("AI_VAULT_ENABLED", "bool", True),
    ("AI_VAULT_STRICT", "bool", True),
    ("ORIGIN_CHECK_MODE", "mode", "enforce"),
    ("ENTITLEMENTS_ENFORCE", "bool", True),
    ("JOURNEY_V2_ENABLED", "bool", True),
    ("SIM_ENGINE_V2_ENABLED", "bool", True),
    ("KB_GROUNDING_ENABLED", "bool", True),
    ("PUBLISH_FLOOR_MODE", "mode", "block"),
    # Payments stay off until the owner decides (hard stop). Off is the expected state.
    ("PAYMENTS_ENABLED", "bool", False),
)


def build_launch_state():
    rows = []
    for name, kind, target in LAUNCH_FLAGS:
        if kind == "key":
            current = bool(os.environ.get(name, "").strip())
        elif kind == "bool":
            current = bool(getattr(settings, name, False))
        else:
            current = str(getattr(settings, name, ""))
        if isinstance(current, bool):
            shown, want = ("on" if current else "off"), ("on" if target else "off")
            if kind == "key":
                shown, want = ("set" if current else "missing"), "set"
        else:
            shown, want = current, target
        rows.append({"name": name, "state": shown, "target": want, "ok": current == target})
    return {"flags": rows, "passed": sum(r["ok"] for r in rows), "total": len(rows)}
