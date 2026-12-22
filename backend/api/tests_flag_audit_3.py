"""Dead-flag audit, batch 3: flags 21-30 of the backend *_ENABLED settings in backend/config/settings/base.py, A-Z.

21. H5P_EMBED_ENABLED
22. HINT_LADDERS_ENABLED
23. INBOX_AI_DRAFT_ENABLED
24. INBOX_FETCH_ENABLED
25. INBOX_GMAIL_READ_ENABLED
26. INK_STORY_ENABLED
27. JOURNEY_V2_ENABLED
28. KB_ASSETS_ENABLED
29. KB_ASSET_QUOTA_ENABLED
30. KB_CHUNK_TEXT_PREVIEW_ENABLED

Already proven OFF and ON by existing tests (not duplicated here):
- H5P_EMBED_ENABLED: api/courses/tests_h5p.py (ON dict; flag-off 404 on every route).
- HINT_LADDERS_ENABLED: api/learning/tests_hints.py (ON dict; flag-off hint is 404).
- INBOX_AI_DRAFT_ENABLED: api/notifications/tests_inbox_draft.py (ON dict; flag-off does nothing).
- INBOX_FETCH_ENABLED: api/notifications/tests_inbox.py (ViewTests ON; flag-off 404 for staff).
- INBOX_GMAIL_READ_ENABLED: api/notifications/tests_inbox.py (off by default; ON with fake service).
- JOURNEY_V2_ENABLED: api/courses/tests_journey_api.py (ON class; flag-off 404).
- KB_ASSETS_ENABLED: api/knowledge/tests_p16_assets.py (EndpointOnTests, EndpointOffTests).
- KB_ASSET_QUOTA_ENABLED: services/tests/test_p16_s2_batch1.py (gate 5 ignores quota off, fails short quota on).
- KB_CHUNK_TEXT_PREVIEW_ENABLED: api/knowledge/tests_kb_manager_audit.py (switch on shows text, off withholds).

DEAD (finding): INK_STORY_ENABLED. Only base.py, p27_flags.py, feature_registry.py and the billing
package registry name it. No view, task or service reads it. ON and OFF behave the same. The detector
below is expectedFailure; it passes the day production code reads the flag (then remove the decorator).
"""

import os
import re
from pathlib import Path
from unittest import expectedFailure

from django.conf import settings
from django.test import SimpleTestCase

FLAGS = (
    "H5P_EMBED_ENABLED",
    "HINT_LADDERS_ENABLED",
    "INBOX_AI_DRAFT_ENABLED",
    "INBOX_FETCH_ENABLED",
    "INBOX_GMAIL_READ_ENABLED",
    "INK_STORY_ENABLED",
    "JOURNEY_V2_ENABLED",
    "KB_ASSETS_ENABLED",
    "KB_ASSET_QUOTA_ENABLED",
    "KB_CHUNK_TEXT_PREVIEW_ENABLED",
)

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
    """The nine flags with existing OFF/ON tests are read by production code."""

    def test_readers_exist(self):
        for flag in FLAGS:
            if flag == "INK_STORY_ENABLED":
                continue
            self.assertTrue(production_readers(flag), flag)


class DeadFlagsTests(SimpleTestCase):
    """FINDING: INK_STORY_ENABLED gates nothing. ON and OFF behave the same."""

    @expectedFailure
    def test_ink_story_flag_is_read_by_production_code(self):
        self.assertTrue(production_readers("INK_STORY_ENABLED"))
