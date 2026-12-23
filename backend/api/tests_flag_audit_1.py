"""Dead-flag audit, batch 1: the first 10 backend *_ENABLED settings in backend/config/settings/base.py, A-Z.

 1. ADMIN_ACCESS_ENABLED
 2. ADMIN_COPILOT_ENABLED
 3. ADMIN_COPILOT_WRITE_ENABLED
 4. ADMIN_LANGUAGE_ENABLED
 5. AI_VAULT_ENABLED
 6. ASSESS_V2_ENABLED
 7. BKT_GATING_ENABLED
 8. BKT_SHADOW_ENABLED
 9. CAMPAIGNS_ENABLED
10. CAMPAIGN_SEND_ENABLED
(ASCII order puts CAMPAIGNS_ENABLED before CAMPAIGN_SEND_ENABLED; both are in the first 10 either way.)

Already proven OFF and ON by existing tests (not duplicated here):
- ADMIN_ACCESS_ENABLED: api/access/tests_builder.py (class-level ON, OFF at the override_settings(False) cases).
- ADMIN_COPILOT_ENABLED: api/admin_ai/tests_copilot.py (FlagOffTests and FlagOnTests).
- ADMIN_COPILOT_WRITE_ENABLED: api/admin_ai/tests_agent_lifecycle.py (ON class, OFF case near the end).
- AI_VAULT_ENABLED: api/admin_ai/tests_ai_credentials_resolver.py, tests_check_ai_vault.py, tests_model_discovery_security.py.
- ASSESS_V2_ENABLED: api/practice/tests_assess_v2.py (staff item API, 404 when off).

DEAD (no production code reads them; only settings, the feature registry and the helper functions
flag_on / bkt_gating_effective / campaign_send_effective, which no view or task calls):
- ADMIN_LANGUAGE_ENABLED, BKT_GATING_ENABLED, BKT_SHADOW_ENABLED, CAMPAIGNS_ENABLED, CAMPAIGN_SEND_ENABLED.
Their helper-level ON/OFF logic is tested in api/core/tests_p27_flags.py and tests_pack_w1_registry.py,
but turning them on changes no endpoint. The tests below are expectedFailure: they pass the day
a production module starts reading the flag (then remove the decorator).
"""

import os
import re
from pathlib import Path
from unittest import expectedFailure

from django.conf import settings
from django.test import SimpleTestCase

FLAGS = (
    "ADMIN_ACCESS_ENABLED",
    "ADMIN_COPILOT_ENABLED",
    "ADMIN_COPILOT_WRITE_ENABLED",
    "ADMIN_LANGUAGE_ENABLED",
    "AI_VAULT_ENABLED",
    "ASSESS_V2_ENABLED",
    "BKT_GATING_ENABLED",
    "BKT_SHADOW_ENABLED",
    "CAMPAIGNS_ENABLED",
    "CAMPAIGN_SEND_ENABLED",
)

BACKEND = Path(__file__).resolve().parents[1]
# Files that only define or list flags. A flag named here alone is not "read".
NOT_READERS = {"base.py", "pack_flags.py", "p27_flags.py", "feature_registry.py"}
SKIP_DIRS = {"node_modules", "migrations", "__pycache__", ".venv", "venv"}


def production_readers(flag):
    """Names of non-test backend modules that mention the flag, minus the definition files."""
    found = []
    for root, dirs, files in os.walk(BACKEND):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS and d != "tests"]
        for name in files:
            if not name.endswith(".py") or name.startswith("tests") or name in NOT_READERS:
                continue
            path = Path(root) / name
            if re.search(r"\b" + flag + r"\b", path.read_text(encoding="utf-8", errors="ignore")):
                found.append(str(path.relative_to(BACKEND)))
    return found


class FlagDefaultsTests(SimpleTestCase):
    def test_every_flag_exists_and_is_a_bool(self):
        for flag in FLAGS:
            self.assertIsInstance(getattr(settings, flag), bool, flag)


class LiveFlagsHaveReadersTests(SimpleTestCase):
    """The five flags with existing OFF/ON tests are read by production code."""

    def test_readers_exist(self):
        for flag in (
            "ADMIN_ACCESS_ENABLED",
            "ADMIN_COPILOT_ENABLED",
            "ADMIN_COPILOT_WRITE_ENABLED",
            "AI_VAULT_ENABLED",
            "ASSESS_V2_ENABLED",
        ):
            self.assertTrue(production_readers(flag), flag)


class DeadFlagsTests(SimpleTestCase):
    """FINDING: these flags gate nothing. ON and OFF behave the same."""

    def test_admin_language_is_read(self):
        # Wired: the user serializer reads the flag (admin_language_enabled field).
        self.assertIn("api/users/serializers.py", production_readers("ADMIN_LANGUAGE_ENABLED"))

    @expectedFailure
    def test_bkt_gating_is_read(self):
        self.assertTrue(production_readers("BKT_GATING_ENABLED"))

    @expectedFailure
    def test_bkt_shadow_is_read(self):
        self.assertTrue(production_readers("BKT_SHADOW_ENABLED"))

    @expectedFailure
    def test_campaigns_is_read(self):
        self.assertTrue(production_readers("CAMPAIGNS_ENABLED"))

    @expectedFailure
    def test_campaign_send_is_read(self):
        self.assertTrue(production_readers("CAMPAIGN_SEND_ENABLED"))
