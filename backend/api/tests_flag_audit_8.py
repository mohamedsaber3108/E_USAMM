"""Dead-flag audit, batch 8: the 10 backend *_ENABLED settings in backend/config/settings/base.py that come
after SIM_V3_KINDS_ENABLED, A-Z.

71. STRATEGY_STUDIO_ENABLED
72. TIMELINE_ENABLED
73. USERS_BULK_ENABLED
74. WT_AUTH_FLOW_ENABLED
75. WT_BUTTON_CURSOR_ENABLED
76. WT_ERROR_BOUNDARY_ENABLED
77. WT_FAST_TRANSITIONS_ENABLED
78. WT_FONT_PRELOAD_ENABLED
79. WT_LAZY_WIDGETS_ENABLED
80. WT_LIVE_REGIONS_ENABLED

Already proven OFF and ON by existing tests (not duplicated here):
- STRATEGY_STUDIO_ENABLED: api/strategy_studio/tests.py (ON class; OFF gives 404).
- TIMELINE_ENABLED: api/notifications/tests_timeline.py (ON classes; OFF cases write nothing and give 404).
- USERS_BULK_ENABLED: api/users/tests_bulk.py, tests_export_gate.py, tests_list_filters.py (ON; OFF cases).

DEAD on the backend (finding): the seven WT_* flags. Only base.py, pack_flags.py and feature_registry.py
name them. No view, service or task reads them, so turning one on in the server settings changes nothing.
The real switch is a frontend build variable (VITE_WT_AUTH_FLOW, VITE_WT_BUTTON_CURSOR, VITE_WT_ERROR_BOUNDARY,
VITE_WT_FAST_TRANSITIONS, VITE_WT_FONT_PRELOAD, VITE_WT_LAZY_WIDGETS, VITE_WT_LIVE_REGIONS), so the server
flag is a registry label only. Each detector below is expectedFailure; it passes the day production code
reads the flag (then remove the decorator).
"""

import os
import re
from pathlib import Path
from unittest import expectedFailure

from django.conf import settings
from django.test import SimpleTestCase

LIVE_FLAGS = (
    "STRATEGY_STUDIO_ENABLED",
    "TIMELINE_ENABLED",
    "USERS_BULK_ENABLED",
)
DEAD_FLAGS = (
    "WT_AUTH_FLOW_ENABLED",
    "WT_BUTTON_CURSOR_ENABLED",
    "WT_ERROR_BOUNDARY_ENABLED",
    "WT_FAST_TRANSITIONS_ENABLED",
    "WT_FONT_PRELOAD_ENABLED",
    "WT_LAZY_WIDGETS_ENABLED",
    "WT_LIVE_REGIONS_ENABLED",
)
FLAGS = LIVE_FLAGS + DEAD_FLAGS

BACKEND = Path(__file__).resolve().parents[1]
# Files that only define or list flags. A flag named here alone is not "read".
NOT_READERS = {"base.py", "pack_flags.py", "p27_flags.py", "feature_registry.py"}
SKIP_DIRS = {"node_modules", "migrations", "__pycache__", ".venv", "venv", "tests"}


def production_files():
    for root, dirs, files in os.walk(BACKEND):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for name in files:
            if name.endswith(".py") and not name.startswith("tests") and not name.startswith("test_"):
                yield Path(root) / name


def production_readers(flag):
    found = []
    for path in production_files():
        if path.name in NOT_READERS:
            continue
        if re.search(r"\b" + flag + r"\b", path.read_text(encoding="utf-8", errors="ignore")):
            found.append(str(path.relative_to(BACKEND)))
    return found


class FlagDefaultsTests(SimpleTestCase):
    def test_every_flag_exists_and_is_a_bool(self):
        for flag in FLAGS:
            self.assertIsInstance(getattr(settings, flag), bool, flag)


class LiveFlagsHaveReadersTests(SimpleTestCase):
    """The three flags with existing OFF/ON tests are read by production code."""

    def test_readers_exist(self):
        for flag in LIVE_FLAGS:
            self.assertTrue(production_readers(flag), flag)


class DeadFlagsTests(SimpleTestCase):
    """FINDING: each WT_* flag below gates nothing on the backend. ON and OFF behave the same."""

    @expectedFailure
    def test_wt_auth_flow_is_read(self):
        self.assertTrue(production_readers("WT_AUTH_FLOW_ENABLED"))

    @expectedFailure
    def test_wt_button_cursor_is_read(self):
        self.assertTrue(production_readers("WT_BUTTON_CURSOR_ENABLED"))

    @expectedFailure
    def test_wt_error_boundary_is_read(self):
        self.assertTrue(production_readers("WT_ERROR_BOUNDARY_ENABLED"))

    @expectedFailure
    def test_wt_fast_transitions_is_read(self):
        self.assertTrue(production_readers("WT_FAST_TRANSITIONS_ENABLED"))

    @expectedFailure
    def test_wt_font_preload_is_read(self):
        self.assertTrue(production_readers("WT_FONT_PRELOAD_ENABLED"))

    @expectedFailure
    def test_wt_lazy_widgets_is_read(self):
        self.assertTrue(production_readers("WT_LAZY_WIDGETS_ENABLED"))

    @expectedFailure
    def test_wt_live_regions_is_read(self):
        self.assertTrue(production_readers("WT_LIVE_REGIONS_ENABLED"))
