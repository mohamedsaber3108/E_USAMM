"""Item 4: dead flags removed. Proves each removed flag is gone from settings and that no backend code names it.

Removed (the audit found no reader; see docs/LAUNCH_STATE.md):
BKT_SHADOW, BKT_GATING, CAMPAIGNS, CAMPAIGN_SEND, LEARNING_GAIN, LIVE_DECKS, PROGRAMS_BUILDER, RECEIPT_PDF,
and the backend mirrors WT_AUTH_FLOW, WT_BUTTON_CURSOR, WT_ERROR_BOUNDARY, WT_FAST_TRANSITIONS, WT_FONT_PRELOAD,
WT_LAZY_WIDGETS, WT_LIVE_REGIONS, WT_NESTING_FIX, WT_SW, WT_TARGET_SIZE (the real switch is the VITE_WT_* build variable).
Replacements: campaigns are gated by EMAIL_CAMPAIGNS_ENABLED, the builder by PROGRAM_BUILDER_ENABLED,
deck settings by DECKS_ENABLED.
"""
import os
import re
from pathlib import Path

from django.conf import settings
from django.test import SimpleTestCase

BACKEND = Path(__file__).resolve().parents[1]
SKIP_DIRS = {"node_modules", "__pycache__", ".venv", "venv", "migrations"}

REMOVED = tuple(
    name + "_ENABLED"
    for name in (
        "BKT_SHADOW", "BKT_GATING", "CAMPAIGNS", "CAMPAIGN_SEND", "LEARNING_GAIN", "LIVE_DECKS",
        "PROGRAMS_BUILDER", "RECEIPT_PDF", "WT_AUTH_FLOW", "WT_BUTTON_CURSOR", "WT_ERROR_BOUNDARY",
        "WT_FAST_TRANSITIONS", "WT_FONT_PRELOAD", "WT_LAZY_WIDGETS", "WT_LIVE_REGIONS", "WT_NESTING_FIX",
        "WT_SW", "WT_TARGET_SIZE",
    )
)


def _mentions(flag):
    """Non-test backend modules that name the flag, definition files included."""
    pat = re.compile(r"\b" + flag + r"\b")
    found = []
    for root, dirs, files in os.walk(BACKEND):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for name in files:
            if not name.endswith(".py") or name.startswith("tests") or name.startswith("test_"):
                continue
            path = Path(root) / name
            if pat.search(path.read_text(encoding="utf-8", errors="ignore")):
                found.append(str(path.relative_to(BACKEND)))
    return found


class RemovedFlagsTests(SimpleTestCase):
    def test_removed_flags_are_not_settings(self):
        for flag in REMOVED:
            with self.subTest(flag=flag):
                self.assertFalse(hasattr(settings, flag))

    def test_no_backend_code_names_a_removed_flag(self):
        for flag in REMOVED:
            with self.subTest(flag=flag):
                self.assertEqual(_mentions(flag), [])

    def test_removed_helpers_are_gone(self):
        from services import p27_flags, pack_flags

        self.assertFalse(hasattr(pack_flags, "campaign_send_effective"))
        self.assertFalse(hasattr(p27_flags, "bkt_gating_effective"))

    def test_replacement_gates_exist_and_are_off(self):
        for flag in ("EMAIL_CAMPAIGNS_ENABLED", "PROGRAM_BUILDER_ENABLED"):
            with self.subTest(flag=flag):
                self.assertIs(getattr(settings, flag), False)
