"""Dead-flag audit, batch 2: flags 11-20 of the backend *_ENABLED settings in backend/config/settings/base.py, A-Z.

11. CARD_AI_JUDGE_ENABLED
12. CSP_REPORT_ONLY_ENABLED
13. DECK_GRAMMAR_ENABLED
14. DECK_HANDOUT_ENABLED
15. DOER_KPI_ENABLED
16. EMAIL_AI_TEMPLATE_DRAFTS_ENABLED
17. EMAIL_CAMPAIGNS_ENABLED
18. EMAIL_FAILURE_MONITOR_ENABLED
19. EXPERIENCE_ENGINE_ENABLED
20. EXPERIMENTS_ENABLED

Already proven OFF and ON by existing tests (not duplicated here):
- CSP_REPORT_ONLY_ENABLED: api/core/tests_csp_report.py (header present by default; switch off removes it).
- DECK_GRAMMAR_ENABLED: services/tests/test_deck_grammar.py (deck_grammar_enabled False/True, gate runs only when on).
- DECK_HANDOUT_ENABLED: api/decks/tests_handout.py (ON dict; OFF cases return 404).
- DOER_KPI_ENABLED: services/tests/test_doer_kpi.py (ON dict; gate 12 not_run when off).
- EMAIL_AI_TEMPLATE_DRAFTS_ENABLED: api/notifications/tests_rq044.py (AIDraftTests ON; AIDraftRouteTests flag-off 404).
- EMAIL_CAMPAIGNS_ENABLED: api/notifications/tests_campaign_views.py (ON class decorators; flag-off 404 for staff).
- EMAIL_FAILURE_MONITOR_ENABLED: api/notifications/tests_email_recovery.py (kill switch off; default on alerts).
- EXPERIENCE_ENGINE_ENABLED: api/courses/tests_beat_complete.py and tests_card_experience.py (ON class, OFF cases).
- EXPERIMENTS_ENABLED: api/analytics/tests_experiments.py (ON; OFF cases).

DEAD (finding): CARD_AI_JUDGE_ENABLED. Only services/card_ai_judge.py reads it, and no production
module imports that file (only its own tests and the feature registry). Turning the flag on changes
no endpoint or task. The detector below is expectedFailure; it passes the day a production module
imports card_ai_judge (then remove the decorator).
"""

import os
import re
from pathlib import Path
from unittest import expectedFailure

from django.conf import settings
from django.test import SimpleTestCase

FLAGS = (
    "CARD_AI_JUDGE_ENABLED",
    "CSP_REPORT_ONLY_ENABLED",
    "DECK_GRAMMAR_ENABLED",
    "DECK_HANDOUT_ENABLED",
    "DOER_KPI_ENABLED",
    "EMAIL_AI_TEMPLATE_DRAFTS_ENABLED",
    "EMAIL_CAMPAIGNS_ENABLED",
    "EMAIL_FAILURE_MONITOR_ENABLED",
    "EXPERIENCE_ENGINE_ENABLED",
    "EXPERIMENTS_ENABLED",
)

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
    """The nine flags with existing OFF/ON tests are read by production code."""

    def test_readers_exist(self):
        for flag in FLAGS:
            if flag == "CARD_AI_JUDGE_ENABLED":
                continue
            self.assertTrue(production_readers(flag), flag)


class DeadFlagsTests(SimpleTestCase):
    """FINDING: CARD_AI_JUDGE_ENABLED gates nothing. ON and OFF behave the same."""

    @expectedFailure
    def test_card_ai_judge_is_used_by_production_code(self):
        users = [
            str(p.relative_to(BACKEND))
            for p in production_files()
            if p.name not in NOT_READERS | {"card_ai_judge.py"}
            and re.search(r"\bcard_ai_judge\b", p.read_text(encoding="utf-8", errors="ignore"))
        ]
        self.assertTrue(users)
