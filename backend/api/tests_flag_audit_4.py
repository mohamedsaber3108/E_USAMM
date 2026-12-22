"""Dead-flag audit, batch 4: flags 31-40 of the backend *_ENABLED settings in backend/config/settings/base.py, A-Z.

31. KB_GROUNDING_ENABLED
32. KB_PUBLIC_LIBRARY_ENABLED
33. KB_SOURCES_PANEL_ENABLED
34. LEADERBOARD_NEARBY_ENABLED
35. LEARNER_360_ENABLED
36. LEARNING_GAIN_ENABLED
37. LEARN_MASTERY_UX_ENABLED
38. LIA_IMPORT_ENABLED
39. LIVE_DECKS_ENABLED
40. MAILBOX_ADMIN_API_ENABLED

Already proven OFF and ON by existing tests (not duplicated here):
- KB_GROUNDING_ENABLED: api/knowledge/tests_grounded_generation.py (ON classes; OFF test, no chunks used).
- KB_PUBLIC_LIBRARY_ENABLED: api/knowledge/tests_public_library.py (OFF staff only, ON learners see it).
- KB_SOURCES_PANEL_ENABLED: api/knowledge/tests_sources_panel.py (default ON shows citations; OFF empties panel).
- LEADERBOARD_NEARBY_ENABLED: api/gamification/tests_leaderboard_nearby.py (ON class; OFF inside).
- LEARNER_360_ENABLED: api/admin_ai/tests_learner360.py (default OFF; ON tests).
- LEARN_MASTERY_UX_ENABLED: api/courses/tests_learn_mastery_ux.py (ON and OFF tests).
- LIA_IMPORT_ENABLED: api/knowledge/tests_lia_import.py (ON class; OFF blocks import).
- MAILBOX_ADMIN_API_ENABLED: api/core/tests_mailbox_secrets.py and tests_mailbox_send_test.py (ON class; OFF tests).

DEAD (finding): LEARNING_GAIN_ENABLED and LIVE_DECKS_ENABLED. Only base.py, feature_registry.py and the
p27_flags.py / pack_flags.py helper lists name them. No view, task or service reads them. ON and OFF
behave the same. The detectors below are expectedFailure; each passes the day production code reads
the flag (then remove the decorator).
"""

import os
import re
from pathlib import Path
from unittest import expectedFailure

from django.conf import settings
from django.test import SimpleTestCase

FLAGS = (
    "KB_GROUNDING_ENABLED",
    "KB_PUBLIC_LIBRARY_ENABLED",
    "KB_SOURCES_PANEL_ENABLED",
    "LEADERBOARD_NEARBY_ENABLED",
    "LEARNER_360_ENABLED",
    "LEARNING_GAIN_ENABLED",
    "LEARN_MASTERY_UX_ENABLED",
    "LIA_IMPORT_ENABLED",
    "LIVE_DECKS_ENABLED",
    "MAILBOX_ADMIN_API_ENABLED",
)
DEAD = ("LEARNING_GAIN_ENABLED", "LIVE_DECKS_ENABLED")

BACKEND = Path(__file__).resolve().parents[1]
# Files that only define or list flags. A flag named here alone is not "read".
NOT_READERS = {"base.py", "pack_flags.py", "p27_flags.py", "feature_registry.py", "seed_registry.py"}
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
    """The eight flags with existing OFF/ON tests are read by production code."""

    def test_readers_exist(self):
        for flag in FLAGS:
            if flag in DEAD:
                continue
            self.assertTrue(production_readers(flag), flag)


class DeadFlagsTests(SimpleTestCase):
    """FINDING: these two flags gate nothing. ON and OFF behave the same."""

    @expectedFailure
    def test_learning_gain_flag_is_read_by_production_code(self):
        self.assertTrue(production_readers("LEARNING_GAIN_ENABLED"))

    @expectedFailure
    def test_live_decks_flag_is_read_by_production_code(self):
        self.assertTrue(production_readers("LIVE_DECKS_ENABLED"))
